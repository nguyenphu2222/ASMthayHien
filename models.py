from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from database import Base


class Order(Base):
    __tablename__ = "orders"
    order_id = Column(Integer, primary_key=True)
    customer_name = Column(String, nullable=False)
    product_description = Column(Text, nullable=False)
    priority = Column(String)
    status = Column(String, default="Pending")
    # 1 đơn hàng có nhiều log; xóa đơn thì xóa luôn log
    logs = relationship("OrderLog", back_populates="order", cascade="all, delete-orphan", passive_deletes=True)
    confirmed_priority = Column(String, nullable=True)
    confirmed_at = Column(DateTime(timezone=True), nullable=True)

class OrderLog(Base):
    __tablename__ = "order_logs"
    id = Column(Integer, primary_key=True)
    order_id = Column(Integer, ForeignKey("orders.order_id", ondelete="CASCADE"), nullable=False)
    email_content = Column(Text)
    order = relationship("Order", back_populates="logs")
