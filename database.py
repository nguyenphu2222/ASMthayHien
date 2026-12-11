"""Kết nối PostgreSQL (máy local hoặc Supabase)."""
import os

from dotenv import load_dotenv
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.pool import NullPool

load_dotenv()
url = os.getenv("DATABASE_URL")
if not url:
    raise RuntimeError("Thiếu DATABASE_URL, hãy tạo file .env theo .env.example")

# Chuẩn hóa tiền tố cho SQLAlchemy + psycopg2
for prefix in ("postgresql://", "postgres://"):
    if url.startswith(prefix):
        url = url.replace(prefix, "postgresql+psycopg2://", 1)

# Serverless / pooler 6543: không giữ sẵn kết nối để tránh cạn kết nối
options = {"poolclass": NullPool} if os.getenv("VERCEL") or ":6543" in url else {"pool_pre_ping": True}
engine = create_engine(url, **options)
SessionLocal = sessionmaker(bind=engine, autoflush=False)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
