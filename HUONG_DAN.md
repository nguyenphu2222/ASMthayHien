# Chạy local và deploy

## A. Chạy trên máy (Windows)
1. Tạo database `order_db` trong pgAdmin.
2. Chép `.env.example` thành `.env`, điền mật khẩu PostgreSQL và GEMINI_API_KEY (lấy tại https://aistudio.google.com/apikey).
3. Trong thư mục ASM:
       py -3.13 -m venv .venv
       .venv\Scripts\activate
       pip install -r requirements.txt
       uvicorn main:app --reload
4. Mở http://127.0.0.1:8000/html/orders. Muốn train lại: `pip install -r requirements-train.txt` rồi `python make_time_samples.py` rồi `python train_model.py`.

## B. GitHub
1. https://github.com/new, đặt tên repo, chọn Private, không tick tạo README.
2. Chạy: `git init`, `git add .`, `git status` (KHÔNG được thấy `.env`, phải thấy `model/priority_model.pkl`),
   `git commit -m "ASM"`, `git branch -M main`, `git remote add origin <URL repo>`, `git push -u origin main`.

## C. Supabase
1. https://supabase.com/dashboard > New project. Đặt Database password (nên chỉ gồm chữ và số), chọn region Singapore.
2. Bấm **Connect** (hoặc Project Settings > Database) > Connection string > **Transaction pooler**.
3. Chép chuỗi có cổng **6543**, thay [YOUR-PASSWORD], thêm `?sslmode=require` vào cuối.
   Ký tự đặc biệt trong mật khẩu phải mã hóa (`@` thành `%40`, `#` thành `%23`).

## D. Vercel
1. https://vercel.com > đăng nhập bằng GitHub > Add New > Project > Import repo.
2. Environment Variables: `DATABASE_URL`, `GEMINI_API_KEY`, `GEMINI_MODEL` = `gemini-3.6-flash`.
3. Bấm Deploy. Kết quả mong đợi: trạng thái Ready, mở `https://<ten>.vercel.app/html/orders` thấy danh sách.
4. Sau lần chạy đầu (bảng đã được tạo), vào Supabase > SQL Editor và chạy:
       alter table orders enable row level security;
       alter table order_logs enable row level security;
5. Đổi biến môi trường thì phải Redeploy.

## E. Kiểm thử online
1. Tạo đơn "Giao hỏa tốc 10 laptop cho khách VIP khai trương ngày mai": chuyển trang ngay, ưu tiên High.
2. Đợi 5-15 giây, F5: có email đúng tên và mã đơn.
3. Tạo đơn Medium, Low: không có email mới.
4. Thử sửa, xóa, tìm kiếm, và `/docs`.

## F. Lỗi thường gặp (xem Vercel > project > Logs, hoặc Build Logs)
| Thấy gì | Kiểm tra |
|---|---|
| Build báo vượt dung lượng, hoặc sai bản Python | Gửi mình nguyên văn Build Log |
| 500, "Thiếu DATABASE_URL" | Biến môi trường, rồi Redeploy |
| "password authentication failed" / "Tenant or user not found" | Chép lại chuỗi pooler, user có dạng postgres.xxxx |
| Gemini 400/403 | API key |
| Gemini 404 | GEMINI_MODEL |
| Gemini 429 | Hết quota, đợi rồi thử lại |
| Không có email, cũng không có log lỗi | Tác vụ nền có thể bị Vercel dừng, gửi mình log |

BackgroundTasks không phải hàng đợi bền vững: tác vụ lỗi hoặc bị dừng sẽ không tự chạy lại.

## G. Nộp bài
Nén thư mục ASM thành `MSSV_HoTen_ASM.zip`, KHÔNG gồm `.env`, `.venv/`, `__pycache__/`, `.git/`.
Thêm `LINK_DEPLOY.txt` ghi link Vercel và GitHub. Gói Free của Supabase có thể tạm dừng, hãy mở web trước ngày chấm.
