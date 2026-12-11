import logging
from pathlib import Path

from fastapi import BackgroundTasks, Depends, FastAPI, Form, HTTPException, Request
from fastapi.responses import RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from pydantic import ValidationError
from sqlalchemy import func, or_
from sqlalchemy.orm import Session
from datetime import datetime, timezone
from fastapi import Form

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

from database import Base, engine, get_db
from models import Order, OrderLog
from schemas import OrderCreate, OrderResponse, OrderUpdate, PredictRequest
from services.email_service import draft_email_task
from services.ml_service import predict_priority, predict_proba

logger = logging.getLogger("app")
BASE_DIR = Path(__file__).resolve().parent
Base.metadata.create_all(engine)  # tạo bảng nếu chưa có

app = FastAPI(title="Order Intelligence System")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")
templates = Jinja2Templates(directory=BASE_DIR / "templates")


# ---------- Xử lý chung cho Web và API ----------
def find_order(db: Session, order_id: int) -> Order:
    order = db.get(Order, order_id)
    if not order:
        raise HTTPException(404, "Không tìm thấy đơn hàng")
    return order


def create_order(db: Session, data: OrderCreate, tasks: BackgroundTasks) -> Order:
    order = Order(**data.model_dump(), priority=predict_priority(data.product_description))
    db.add(order)
    db.commit()
    db.refresh(order)
    logger.info("Tạo đơn #%s, priority=%s", order.order_id, order.priority)
    if order.priority == "High":
        tasks.add_task(draft_email_task, order.order_id, order.customer_name, order.product_description)
    return order


def update_order(db: Session, order: Order, data: OrderUpdate) -> Order:
    changes = data.model_dump(exclude_none=True)
    # Đổi mô tả thì phân loại lại, không gửi thêm email
    if changes.get("product_description", order.product_description) != order.product_description:
        order.priority = predict_priority(changes["product_description"])
    for key, value in changes.items():
        setattr(order, key, value)
    db.commit()
    db.refresh(order)
    logger.info("Cập nhật đơn #%s", order.order_id)
    return order


def delete_order(db: Session, order: Order):
    order_id = order.order_id
    db.delete(order)
    db.commit()
    logger.info("Xóa đơn #%s", order_id)


def page(request: Request, name: str, status_code: int = 200, **context):
    return templates.TemplateResponse(request, name, context, status_code=status_code)


def back_to_list(message: str):
    # 303: trình duyệt chuyển sang GET, nhấn F5 không gửi lại form
    return RedirectResponse(f"/html/orders?msg={message}", status_code=303)


# ---------- Web HTML ----------
@app.get("/", include_in_schema=False)
def home():
    return RedirectResponse("/html/orders")


@app.get("/html/orders")
def orders_list(request: Request, q: str = "", priority: str = "", status: str = "",
                msg: str = "", db: Session = Depends(get_db)):
    query = db.query(Order)
    keyword = q.strip()
    if keyword:
        conditions = [Order.customer_name.ilike(f"%{keyword}%")]
        number = keyword.lstrip("#")
        if number.isdecimal():
            conditions.append(Order.order_id == int(number))
        query = query.filter(or_(*conditions))
    if priority:
        query = query.filter(Order.priority == priority)
    if status:
        query = query.filter(Order.status == status)

    counts = dict(db.query(Order.priority, func.count()).group_by(Order.priority).all())
    status_counts = dict(db.query(Order.status, func.count()).group_by(Order.status).all())
    return page(request, "orders_list.html",
                orders=query.order_by(Order.order_id.desc()).limit(200).all(),
                logs=db.query(OrderLog).order_by(OrderLog.id.desc()).limit(20).all(),
                counts=counts, status_counts=status_counts, total=sum(counts.values()),
                q=q, priority=priority, status=status, msg=msg)


@app.get("/html/orders/create")
def create_form(request: Request):
    return page(request, "order_create.html", form={}, errors=[])


@app.post("/html/orders/create")
def create_submit(request: Request, tasks: BackgroundTasks, customer_name: str = Form(""),
                  product_description: str = Form(""), db: Session = Depends(get_db)):
    form = {"customer_name": customer_name, "product_description": product_description}
    try:
        data = OrderCreate(**form)
    except ValidationError as error:
        return page(request, "order_create.html", 422, form=form, errors=[e["loc"][0] for e in error.errors()])
    order = create_order(db, data, tasks)
    return back_to_list(f"Đã tạo đơn %23{order.order_id}, mức ưu tiên {order.priority}")


@app.get("/html/orders/{order_id}")
def detail(order_id: int, request: Request, db: Session = Depends(get_db)):
    return page(request, "order_detail.html", order=find_order(db, order_id))


@app.get("/html/orders/{order_id}/edit")
def edit_form(order_id: int, request: Request, db: Session = Depends(get_db)):
    order = find_order(db, order_id)
    form = OrderResponse.model_validate(order).model_dump()
    return page(request, "order_edit.html", order=order, form=form, errors=[])


@app.post("/html/orders/{order_id}/edit")
def edit_submit(order_id: int, request: Request, customer_name: str = Form(""),
                product_description: str = Form(""), status: str = Form(""),
                db: Session = Depends(get_db)):
    order = find_order(db, order_id)
    form = {"customer_name": customer_name, "product_description": product_description, "status": status}
    try:
        data = OrderUpdate(**form)
    except ValidationError as error:
        return page(request, "order_edit.html", 422, order=order, form=form,
                    errors=[e["loc"][0] for e in error.errors()])
    update_order(db, order, data)
    return back_to_list(f"Đã lưu đơn %23{order_id}")


@app.post("/html/orders/{order_id}/delete")
def delete_submit(order_id: int, db: Session = Depends(get_db)):
    delete_order(db, find_order(db, order_id))
    return back_to_list(f"Đã xóa đơn %23{order_id}")


# ---------- REST API ----------
@app.post("/api/predict")
def api_predict(data: PredictRequest):
    """Dự đoán thử khi đang nhập, không lưu database."""
    return {"priority": predict_priority(data.product_description),
            "scores": predict_proba(data.product_description)}

@app.get("/api/orders", response_model=list[OrderResponse])
def api_list(db: Session = Depends(get_db)):
    return db.query(Order).order_by(Order.order_id).all()


@app.post("/api/orders", response_model=OrderResponse, status_code=201)
def api_create(data: OrderCreate, tasks: BackgroundTasks, db: Session = Depends(get_db)):
    return create_order(db, data, tasks)


@app.put("/api/orders/{order_id}", response_model=OrderResponse)
def api_update(order_id: int, data: OrderUpdate, db: Session = Depends(get_db)):
    return update_order(db, find_order(db, order_id), data)


@app.delete("/api/orders/{order_id}")
def api_delete(order_id: int, db: Session = Depends(get_db)):
    delete_order(db, find_order(db, order_id))
    return {"message": f"Đã xóa đơn #{order_id}"}

@app.post("/html/orders/{order_id}/confirm-priority")
def confirm_priority(
    order_id: int,
    confirmed_priority: str = Form(...),
    db: Session = Depends(get_db),
):
    if confirmed_priority not in {"High", "Medium", "Low"}:
        raise HTTPException(422, "Nhãn ưu tiên không hợp lệ")

    order = find_order(db, order_id)
    order.confirmed_priority = confirmed_priority
    order.confirmed_at = datetime.now(timezone.utc)
    db.commit()

    return RedirectResponse(
    f"/html/orders/{order.order_id}",
    status_code=303,
)
