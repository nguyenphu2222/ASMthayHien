import logging

from database import SessionLocal
from models import OrderLog
from services.gemini_service import generate_email

logger = logging.getLogger(__name__)


async def draft_email_task(order_id: int, customer_name: str, product_description: str):
    db = SessionLocal()  # session riêng, vì session của request đã đóng
    try:
        content = await generate_email(order_id, customer_name, product_description)
        db.add(OrderLog(order_id=order_id, email_content=content))
        db.commit()
        logger.info("Đã lưu email cho đơn #%s", order_id)
    except Exception:
        db.rollback()
        logger.exception("Không tạo được email cho đơn #%s", order_id)
    finally:
        db.close()
