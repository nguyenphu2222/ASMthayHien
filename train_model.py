"""Chặng 1: huấn luyện model phân loại mức ưu tiên đơn hàng (High / Medium / Low)."""
import pickle
import sys
from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split
from sklearn.pipeline import Pipeline
from database import SessionLocal
from models import Order


# Để in được tiếng Việt trên terminal Windows
sys.stdout.reconfigure(encoding="utf-8")

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "data" / "orders_dataset.csv"
EXTRA_PATH = BASE_DIR / "data" / "delivery_time_samples.csv"
MODEL_PATH = BASE_DIR / "model" / "priority_model.pkl"
COLUMNS = ["order_id", "customer_name", "product_description", "priority", "status"]
LABELS = ["High", "Medium", "Low"]
SEED = 42  # cố định để lần chạy nào cũng ra cùng kết quả


def load_data():
    """Đọc CSV, in báo cáo chất lượng và dừng lại nếu dữ liệu không hợp lệ."""
    df = pd.read_csv(DATA_PATH, encoding="utf-8-sig")  # utf-8-sig: bỏ ký tự BOM
    # Ghép thêm mẫu về thời gian giao (CSV gốc giữ nguyên)
    df = pd.concat([df, pd.read_csv(EXTRA_PATH)], ignore_index=True)
    if list(df.columns) != COLUMNS:
        raise ValueError(f"CSV phải có đúng 5 cột {COLUMNS}, đang là {list(df.columns)}")

    missing = int(df.isna().sum().sum())
    duplicated_id = int(df["order_id"].duplicated().sum())
    duplicated_text = int(df["product_description"].duplicated().sum())

    print("=== 1. KIỂM TRA DỮ LIỆU ===")
    print(f"Số dòng: {len(df)}")
    print(f"Kiểu dữ liệu:\n{df.dtypes.to_string()}")
    print(f"Giá trị thiếu: {missing} | Trùng order_id: {duplicated_id} | Trùng mô tả: {duplicated_text}")
    print(f"Phân bố nhãn:\n{df['priority'].value_counts().to_string()}")

    if missing or duplicated_id or set(df["priority"]) != set(LABELS):
        raise ValueError("Dữ liệu không hợp lệ, hãy kiểm tra báo cáo ở trên.")

    confirmed = load_confirmed_orders()
    if not confirmed.empty:
        feedback = confirmed[["product_description", "priority"]].dropna()
        if not feedback.empty:
            df = pd.concat([df, feedback], ignore_index=True)
            print(f"Số nhãn xác nhận lấy từ database: {len(feedback)}")
        else:
            print("Chưa có nhãn xác nhận hợp lệ trong database.")
    else:
        print("Chưa có nhãn xác nhận trong database.")

    return df


def build_pipeline(ngram_range):
    """Gộp TF-IDF và Random Forest để file .pkl nhận thẳng văn bản."""
    return Pipeline([
        # token_pattern giữ lại cả số 1 chữ số ("2 ngày", "5 ngày")
        ("tfidf", TfidfVectorizer(ngram_range=ngram_range, token_pattern=r"(?u)\b\w+\b")),
        ("classifier", RandomForestClassifier(n_estimators=200, random_state=SEED)),
    ])


def main():
    df = load_data()
    X = df["product_description"]
    y = df["priority"]

    # Chia 80/20, stratify giữ nguyên tỷ lệ 3 lớp
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=SEED, stratify=y
    )
    print(f"\nTrain: {len(X_train)} dòng | Test: {len(X_test)} dòng")

    # Chọn cấu hình TF-IDF CHỈ bằng tập train, tập test không tham gia
    print("\n=== 2. SO SÁNH CẤU HÌNH (cross-validation trên tập train) ===")
    folds = StratifiedKFold(n_splits=5, shuffle=True, random_state=SEED)
    scores = {}
    for ngram_range in [(1, 2), (1, 3)]:
        score = cross_val_score(build_pipeline(ngram_range), X_train, y_train, cv=folds).mean()
        scores[ngram_range] = score
        print(f"ngram_range={ngram_range}: {score:.4f}")
    # Nếu bằng điểm, max() lấy cấu hình đầu tiên (đơn giản hơn)
    best = max(scores, key=scores.get)
    print(f"Chọn ngram_range={best}")

    model = build_pipeline(best)
    model.fit(X_train, y_train)

    print("\n=== 3. ĐÁNH GIÁ TRÊN TẬP TEST ===")
    y_pred = model.predict(X_test)
    print(f"Accuracy: {accuracy_score(y_test, y_pred):.4f}")
    print("\nClassification Report:")
    print(classification_report(y_test, y_pred, labels=LABELS, digits=4))
    print("Confusion Matrix (hàng = nhãn thật, cột = dự đoán):")
    matrix = confusion_matrix(y_test, y_pred, labels=LABELS)
    print(pd.DataFrame(matrix, index=LABELS, columns=LABELS).to_string())

    MODEL_PATH.parent.mkdir(exist_ok=True)
    with open(MODEL_PATH, "wb") as file:
        pickle.dump(model, file)
    print(f"\nĐã lưu model: {MODEL_PATH.relative_to(BASE_DIR)}")

    print("\n=== 4. NẠP LẠI FILE .pkl VÀ DỰ ĐOÁN THỬ ===")
    with open(MODEL_PATH, "rb") as file:
        loaded = pickle.load(file)
    samples = [
        ("High", "Giao hỏa tốc 10 laptop cho khách VIP khai trương ngày mai"),
        ("Medium", "Đặt mua 2 màn hình cho văn phòng, giao hàng tiêu chuẩn trong 3 ngày"),
        ("Low", "Mua 1 miếng lót chuột giá rẻ, không gấp"),
    ]
    for expected, text in samples:
        result = loaded.predict([text])[0]
        print(f"Mong đợi {expected:<6} | Dự đoán {result:<6} | {text}")

    # Câu khó, khác khuôn của dataset: dùng để biết giới hạn của model
    print("\n=== 5. CÂU KHÓ (tham khảo, có thể sai) ===")
    hard_samples = [
        ("High", "giao gấp 2 katana mét rưỡi"),
        ("High", "ngày mai giao cho thầy 1 máy thở oxi"),
        ("Low", "tuần sau gửi cho ảnh một vỉ trứng"),
        ("Low", "giao một cái xe lăn vào tháng sau"),
        ("High", "giao 3 bó hoa trong 1 ngày"),
        ("Medium", "giao 2 thùng sữa trong 2 ngày"),
        ("Medium", "4 ngày nữa giao cái tivi"),
        ("Low", "giao tủ lạnh sau 5 ngày"),
        ("Low", "10 ngày nữa gửi bộ sách"),
    ]
    for expected, text in hard_samples:
        result = loaded.predict([text])[0]
        confidence = loaded.predict_proba([text]).max()
        print(f"Mong đợi {expected:<6} | Dự đoán {result:<6} ({confidence:.0%}) | {text}")

def load_confirmed_orders():
    with SessionLocal() as db:
        orders = (
            db.query(Order)
            .filter(Order.confirmed_priority.isnot(None))
            .all()
        )
        return pd.DataFrame([
            {
                "product_description": order.product_description,
                "priority": order.confirmed_priority,
            }
            for order in orders
        ])

if __name__ == "__main__":
    main()
    


