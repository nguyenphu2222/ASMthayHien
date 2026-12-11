"""Chạy 1 lần sau khi train lại: phân loại lại các đơn đã có trong database."""
from database import SessionLocal
from models import Order
from services.ml_service import predict_priority

with SessionLocal() as db:
    for order in db.query(Order).order_by(Order.order_id):
        new = predict_priority(order.product_description)
        print(f"#{order.order_id}: {order.priority} -> {new}")
        order.priority = new
    db.commit()
