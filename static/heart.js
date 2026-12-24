const heartForm = $("#heart-form"),
  heartResult = $("#heart-result");
const runHeart = heartForm.querySelector('[type="submit"]');
let revision = 0;
function fieldError(field, message) {
  const hint = document.getElementById("error-" + field.name);
  if (!hint) return;
  hint.textContent = message;
  field.setAttribute("aria-invalid", String(Boolean(message)));
  field.setAttribute("aria-describedby", hint.id);
}
function clearHeart() {
  revision++;
  heartResult.hidden = true;
  heartResult.replaceChildren();
}
heartForm.oninput = (e) => {
  clearHeart();
  fieldError(e.target, "");
};
heartForm.onreset = () => {
  clearHeart();
  for (const field of heartForm.elements) fieldError(field, "");
};
heartForm.addEventListener(
  "invalid",
  (e) => {
    const field = e.target;
    fieldError(
      field,
      field.validity.valueMissing
        ? "Vui lòng điền trường này."
        : "Nhập giá trị hợp lệ từ " + field.min + " đến " + field.max + ".",
    );
  },
  true,
);

heartForm.onsubmit = async (e) => {
  e.preventDefault();
  if (runHeart.disabled) return;
  const current = revision;
  runHeart.disabled = true;
  heartResult.hidden = false;
  heartResult.className = "screening-result";
  heartResult.textContent = "Đang tính điểm…";
  try {
    const response = await fetch("/api/predict/heart", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(Object.fromEntries(new FormData(heartForm))),
    });
    const data = await response.json();
    if (current !== revision) return;
    if (!response.ok) {
      for (const [key, message] of Object.entries(data.errors || {})) {
        const field = heartForm.elements.namedItem(key);
        if (field) fieldError(field, message);
      }
      throw new Error(data.error);
    }
    const { metrics: m } = data;
    heartResult.innerHTML = `<h2>Kết quả phân loại · HeartDisease = ${data.predicted_class}</h2>
      <p class="risk-percent">Điểm lớp 1 · ${data.score_class_1.toFixed(4)} / 1</p>
      <p>${escapeHtml(data.notice)}</p>
      <details><summary>Chi tiết mô hình</summary>
      <p>${escapeHtml(data.model)} · Ngưỡng ${data.threshold} · Bộ dữ liệu ${data.dataset_rows} dòng</p>
      <p>Kiểm thử nội bộ · ROC-AUC ${m.roc_auc.toFixed(3)} · Độ nhạy ${m.recall.toFixed(3)} · Độ đặc hiệu ${m.specificity.toFixed(3)}</p></details>
      <h3>Kiến thức tham khảo</h3>
      ${data.context?.map((text, i) => "<p>" + escapeHtml(text) + " " + sourceLink(data.sources[i], data.sources[i].organization) + "</p>").join("") || "<p>Chưa có tài liệu phù hợp.</p>"}
      <button type="button" id="ask-heart">Hỏi về chỉ số này</button>`;
    $("#ask-heart").onclick = () => {
      $("#chat-domain").value = "heart";
      if (!input.value)
        input.value =
          "Điểm mô hình HeartDisease trong heart.csv có ý nghĩa gì?";
      location.hash = "chat";
      setTimeout(() => input.focus(), 100);
    };
  } catch (error) {
    if (current !== revision) return;
    heartResult.classList.add("result-urgent");
    heartResult.textContent =
      error.message || "Chưa chạy được mô hình. Hãy thử lại.";
  } finally {
    runHeart.disabled = false;
    if (current === revision) heartResult.focus();
  }
};
$("header a").addEventListener("click", () => {
  if (location.hash === "#heart-prediction") $("#chat-domain").value = "heart";
  else if (["", "#screening", "#dl-prediction"].includes(location.hash))
    $("#chat-domain").value = "diabetes";
});
