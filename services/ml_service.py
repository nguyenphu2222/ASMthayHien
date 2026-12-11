"""Nạp model một lần duy nhất khi ứng dụng khởi động."""
import logging
import pickle
from pathlib import Path

MODEL_PATH = Path(__file__).resolve().parent.parent / "model" / "priority_model.pkl"

try:
    with open(MODEL_PATH, "rb") as file:
        model = pickle.load(file)
    logging.getLogger(__name__).info("Đã nạp model %s", MODEL_PATH.name)
except Exception as error:
    raise RuntimeError(f"Không nạp được model, hãy chạy train_model.py. Chi tiết: {error}") from error


def predict_proba(product_description: str) -> dict:
    """Xác suất của từng mức, dùng cho thanh dự đoán."""
    values = model.predict_proba([product_description])[0]
    return {str(label): round(float(v) * 100) for label, v in zip(model.classes_, values)}


def predict_priority(product_description: str) -> str:
    return str(model.predict([product_description])[0])
