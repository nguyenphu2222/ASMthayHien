"""Sinh câu mẫu bổ sung theo quy tắc: <=1 ngày High, 2-4 ngày Medium, >=5 ngày Low."""
import csv
import random
from pathlib import Path

random.seed(42)
ITEMS = ["laptop", "máy in", "ghế văn phòng", "thùng giấy A4", "màn hình", "chuột", "tủ hồ sơ", "quạt đứng",
         "bình nước", "máy khoan", "áo đồng phục", "hộp khẩu trang", "bàn làm việc", "đèn bàn", "nồi cơm điện"]
FORMS = ["giao {q} {i} {t}", "{t} giao {q} {i}", "{t} gửi cho anh {q} {i}", "cần {q} {i} {t}",
         "giao cho chị một cái {i} {t}", "khách đặt {q} {i}, giao {t}", "{t} giao cho thầy {q} {i}"]


def times(days):
    return [f"{p} {d} ngày" for d in days for p in ("trong", "sau")] + [f"{d} ngày nữa" for d in days]


TIMES = {
    "High": [
    "hôm nay", "trong hôm nay", "ngày mai", "vào ngày mai",
    "sáng mai", "chiều mai", "trong 1 ngày", "trong một ngày",
    "trong 24 giờ", "trong 2 giờ", "trong 5 giờ", "ngay bây giờ",
    "gấp", "ngay lập tức",

    # Sắp giao / thời gian rất ngắn
    "lát nữa", "một lát nữa", "chốc nữa", "một chốc nữa",
    "một lúc nữa", "chút nữa", "một chút nữa", "tí nữa",
    "một tí nữa", "vài phút nữa", "ít phút nữa",
    "trong vài phút", "trong ít phút", "trong chốc lát",
    "trong giây lát", "ngay sau đây", "ngay sau đó",
    "sớm nhất có thể", "càng sớm càng tốt",

    # Mốc tính bằng phút
    "trong 1 phút", "trong 2 phút", "trong 5 phút",
    "trong 10 phút", "trong 15 phút", "trong 20 phút",
    "trong 30 phút", "trong 45 phút",
    "sau 1 phút", "sau 2 phút", "sau 5 phút",
    "sau 10 phút", "sau 15 phút", "sau 30 phút",
    "1 phút nữa", "2 phút nữa", "5 phút nữa",
    "10 phút nữa", "15 phút nữa", "30 phút nữa",

    # Mốc tính bằng giờ
    "trong 1 giờ", "trong 2 giờ", "trong 3 giờ",
    "trong 4 giờ", "trong 6 giờ", "trong 8 giờ",
    "trong 12 giờ", "sau 1 giờ", "sau 2 giờ",
    "sau 3 giờ", "sau 6 giờ", "sau 12 giờ",
    "1 giờ nữa", "2 giờ nữa", "3 giờ nữa",
    "6 giờ nữa", "12 giờ nữa",
],
    "Medium": times([2, 3, 4, "hai", "ba", "bốn"]) + ["ngày kia", "vào ngày mốt"],
    "Low": times(list(range(5, 31)) + ["năm", "bảy", "mười"]) + [
        "tuần sau", "vào tuần sau", "tuần tới", "tháng sau", "vào tháng sau", "tháng tới",
        "trong 1 tuần", "trong 2 tuần", "2 tuần nữa", "1 tháng nữa", "cuối tháng sau"] * 5,
}

rows = {}
for label, phrases in TIMES.items():
    count = 0
    while count < 500:
        text = random.choice(FORMS).format(q=random.randint(1, 20), i=random.choice(ITEMS), t=random.choice(phrases))
        if text not in rows:
            rows[text] = label
            count += 1

path = Path(__file__).parent / "data" / "delivery_time_samples.csv"
with open(path, "w", newline="", encoding="utf-8") as file:
    writer = csv.writer(file)
    writer.writerow(["order_id", "customer_name", "product_description", "priority", "status"])
    for number, (text, label) in enumerate(rows.items(), start=901):
        writer.writerow([number, "Mẫu bổ sung", text, label, "Pending"])
print(f"Đã ghi {len(rows)} dòng vào {path.name}")



