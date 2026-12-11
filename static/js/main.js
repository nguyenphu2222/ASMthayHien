// Xác nhận trước khi xóa, và khóa nút khi đang gửi để tránh bấm hai lần
document.addEventListener("submit", (event) => {
  const form = event.target;
  if (form.dataset.confirm && !confirm(form.dataset.confirm)) return event.preventDefault();
  if (form.method === "post" && event.submitter) {
    event.submitter.disabled = true;
    event.submitter.innerHTML = '<span class="spinner-border spinner-border-sm"></span>';
  }
});

// Đổi trạng thái ngay trên bảng bằng REST API
document.querySelectorAll(".status-select").forEach((select) => {
  const previous = select.value;
  select.addEventListener("change", async () => {
    select.disabled = true;
    try {
      const response = await fetch(`/api/orders/${select.dataset.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ status: select.value }),
      });
      if (!response.ok) throw new Error();
      location.reload(); // cập nhật lại số liệu
    } catch {
      alert("Không đổi được trạng thái, hãy thử lại.");
      select.value = previous;
      select.disabled = false;
    }
  });
});

// Thanh dự đoán: chờ người dùng ngừng gõ 400ms rồi mới gọi model
const desc = document.getElementById("desc");
if (desc) {
  const label = document.getElementById("meter-text");
  let timer;
  let latest = 0;
  const show = (text, scores = {}) => {
    label.textContent = text;
    ["High", "Medium", "Low"].forEach((p) => {
      document.querySelector(`[data-bar="${p}"]`).style.width = `${scores[p] || 0}%`;
      document.querySelector(`[data-value="${p}"]`).textContent = `${scores[p] || 0}%`;
    });
  };
  const predict = async () => {
    const request = ++latest; // bỏ qua kết quả cũ trả về muộn
    const text = desc.value.trim();
    if (!text) return show("Nhập mô tả để xem mức ưu tiên dự đoán.");
    try {
      const response = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ product_description: text }),
      });
      if (!response.ok) throw new Error();
      const data = await response.json();
      if (request === latest) show(`Dự đoán: ${data.priority}`, data.scores);
    } catch {
      if (request === latest) show("Chưa dự đoán được, bạn vẫn có thể lưu đơn.");
    }
  };
  desc.addEventListener("input", () => {
    clearTimeout(timer);
    timer = setTimeout(predict, 400);
  });
  predict();
}
