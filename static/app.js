const $ = (selector) => document.querySelector(selector);
const links = [...document.querySelectorAll("#workspace-tabs a")];
function navigate() {
  const active = links.find((link) => link.hash === location.hash) || links[0];
  const home = active.hash === "#home";
  $("aside").hidden = $("#overview").hidden = home;
  for (const link of links) {
    $(link.hash).hidden = link !== active;
    if (link === active) link.setAttribute("aria-current", "page");
    else link.removeAttribute("aria-current");
  }
  $("#current").textContent = active.textContent;
  document.title = active.textContent + " · Đường Sáng";
  const section =
    home &&
    ["#tools", "#lookup", "#references", "#about"].includes(location.hash)
      ? $(location.hash)
      : null;
  if (section) {
    section.scrollIntoView();
    (section.id === "lookup" ? $("#home-search input") : section).focus({
      preventScroll: true,
    });
  } else {
    window.scrollTo(0, 0);
  }
  updateHomeNav();
}
window.addEventListener("hashchange", navigate);
navigate();
links.forEach(
  (link, i) =>
    (link.onkeydown = (e) => {
      const j = {
        ArrowRight: i + 1,
        ArrowDown: i + 1,
        ArrowUp: i - 1,
        ArrowLeft: i - 1,
        Home: 0,
        End: links.length - 1,
      }[e.key];
      if (j === undefined) return;
      e.preventDefault();
      const next = links[(j + links.length) % links.length];
      next.focus();
      next.click();
    }),
);
$("#collapse").onclick = (e) => {
  const compact = document.body.classList.toggle("compact");
  e.currentTarget.setAttribute("aria-expanded", String(!compact));
  e.currentTarget.title = compact ? "Mở rộng menu" : "Thu gọn menu";
  e.currentTarget.setAttribute("aria-label", e.currentTarget.title);
};
function escapeHtml(s) {
  return String(s).replace(
    /[&<>"']/g,
    (c) =>
      ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[
        c
      ],
  );
}

function sourceLink(s, label) {
  const url = new URL(s.url, location.href);
  if (!["http:", "https:"].includes(url.protocol)) return escapeHtml(label);
  return (
    '<a target="_blank" rel="noopener noreferrer" href="' +
    escapeHtml(url.href) +
    '">' +
    escapeHtml(label) +
    " ↗</a>"
  );
}
async function load(key, render) {
  const container = $(
    { sources: "#sources", status: "#stats", graph: "#edges" }[key],
  );
  container.classList.add("loading");
  container.textContent = "Đang tải dữ liệu…";
  try {
    const response = await fetch("/api/" + key);
    if (!response.ok) throw Error();
    render(await response.json());
  } catch {
    if (key === "sources")
      $("#home-sources").textContent =
        "Chưa tải được nguồn. Hãy mở thư viện để thử lại.";
    container.innerHTML = "Không thể tải dữ liệu. <button>Thử lại</button>";
    container.querySelector("button").onclick = () => load(key, render);
  } finally {
    container.classList.remove("loading");
  }
}
load("status", (s) => {
  const online = s.neo4j.connected;
  $("#stats").innerHTML = [
    ["Nguồn dữ liệu", s.sources],
    ["Đoạn trong KB", s.chunks],
    ["Neo4j", online ? "Đã kết nối" : "Chưa kết nối"],
    ["Mô hình cấu hình", s.llm.model || "Chưa chọn"],
  ]
    .map(
      ([k, v]) =>
        '<div class="stat">' +
        k +
        '<b class="' +
        (k === "Neo4j" && online ? "online" : "") +
        '">' +
        escapeHtml(v) +
        "</b></div>",
    )
    .join("");
  $("#agent-list").innerHTML = s.agents
    .map(
      (a, i) =>
        '<div class="agent"><small>Agent ' +
        (i + 1) +
        "</small><b>" +
        escapeHtml(a) +
        "</b>" +
        (a === "HeartPredictionAgent"
          ? s.heart_prediction?.ready
            ? "Sẵn sàng"
            : "Chưa nạp được mô hình"
          : "") +
        "</div>",
    )
    .join("");
});
const normalize = (s) =>
  s.toLowerCase().normalize("NFD").replace(/\p{M}/gu, "").replaceAll("đ", "d");
load("sources", (sources) => {
  showHomeSources(sources);
  const search = $("#search");
  search.oninput = () => {
    const domain = $("#filter-domain").value;
    const list = sources.filter(
      (s) =>
        (!domain || s.disease === domain) &&
        normalize([s.organization, s.title, ...s.topics].join(" ")).includes(
          normalize(search.value.trim()),
        ),
    );
    $("#count").textContent = list.length
      ? list.length + " tài liệu"
      : "Không tìm thấy tài liệu phù hợp.";
    $("#sources").innerHTML = list
      .map(
        (s) =>
          "<article><small>" +
          escapeHtml(s.organization) +
          "</small><h2>" +
          escapeHtml(s.title) +
          "</h2><p>" +
          escapeHtml(s.topics.join(" · ")) +
          "</p>" +
          sourceLink(s, "Mở tài liệu gốc") +
          "</article>",
      )
      .join("");
  };
  $("#filter-domain").onchange = search.oninput;
  search.oninput();
});
const screeningForm = document.querySelector("#screening-form");
const bmiPreview = document.querySelector("#bmi-preview");
function updateBmi() {
  const weight = Number(screeningForm.elements.weight_kg.value),
    height = Number(screeningForm.elements.height_cm.value) / 100;
  bmiPreview.textContent =
    weight > 0 && height > 0
      ? "BMI ước tính: " + (weight / (height * height)).toFixed(1) + " kg/m²"
      : "BMI sẽ được tính tự động từ chiều cao và cân nặng.";
}
screeningForm.elements.weight_kg.addEventListener("input", updateBmi);
screeningForm.elements.height_cm.addEventListener("input", updateBmi);
screeningForm.addEventListener("submit", async (e) => {
  e.preventDefault();
  const form = e.currentTarget,
    result = document.querySelector("#screening-result"),
    data = Object.fromEntries(new FormData(form));
  for (const name of ["activity", "vegetables", "bp_meds", "high_glucose"])
    data[name] = form.elements[name].checked;
  form.querySelector("button").disabled = true;
  result.hidden = false;
  result.className = "screening-result";
  result.textContent = "Đang tính điểm…";
  try {
    const response = await fetch("/api/screening/assess", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
    });
    const payload = await response.json();
    if (!response.ok)
      throw new Error(payload.error || "Không thể tính mức nguy cơ.");
    if (payload.level === "high" || payload.level === "very_high")
      result.classList.add("result-attention");
    result.innerHTML =
      "<h3>" +
      escapeHtml(payload.risk_label) +
      '</h3><p class="risk-percent">' +
      escapeHtml(payload.estimated_risk) +
      "</p><p>" +
      escapeHtml(payload.summary) +
      "</p><p>Điểm ModAsian FINDRISC: <b>" +
      payload.score +
      "/26</b> · BMI: <b>" +
      payload.bmi +
      "</b> kg/m²</p><p>" +
      escapeHtml(payload.next_step) +
      '</p><small>Thang điểm tham khảo: <a href="' +
      escapeHtml(payload.source_url) +
      '" target="_blank" rel="noopener">nghiên cứu ModAsian FINDRISC tại Việt Nam ↗</a></small>';
  } catch (error) {
    result.classList.add("result-urgent");
    result.textContent = error.message;
  }
  form.querySelector("button").disabled = false;
  result.scrollIntoView({ block: "nearest" });
});
document
  .querySelector("#dl-prediction-form")
  .addEventListener("submit", async (e) => {
    e.preventDefault();
    const form = e.currentTarget,
      result = document.querySelector("#dl-prediction-result");
    const data = Object.fromEntries(new FormData(form));
    form.querySelector("button").disabled = true;
    result.hidden = false;
    result.className = "screening-result";
    result.textContent = "PredictionAgent đang chạy…";
    try {
      const response = await fetch("/api/predict", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(data),
      });
      const payload = await response.json();
      if (!response.ok)
        throw new Error(payload.error || "Không thể chạy mô hình.");
      if (payload.outcome_probability >= 50)
        result.classList.add("result-attention");
      result.innerHTML =
        "<h3>" +
        escapeHtml(payload.label) +
        '</h3><p class="risk-percent">' +
        payload.outcome_probability +
        "% điểm đầu ra cho Outcome=1</p><p>" +
        escapeHtml(payload.notice) +
        "</p><details><summary>Chi tiết mô hình</summary><p>Mô hình: " +
        escapeHtml(payload.model) +
        " · Dataset: " +
        payload.dataset_rows +
        " dòng</p><p>Holdout: AUC " +
        (payload.metrics?.roc_auc ?? "—") +
        " · Balanced accuracy " +
        (payload.metrics?.balanced_accuracy ?? "—") +
        "</p></details>";
    } catch (error) {
      result.classList.add("result-urgent");
      result.textContent = error.message;
    }
    form.querySelector("button").disabled = false;
    result.scrollIntoView({ block: "nearest" });
  });

const input = $("#question"),
  messages = $("#messages"),
  chat = $("#chat-form");
input.onkeydown = (e) => {
  if (e.key === "Enter" && !e.shiftKey && !e.isComposing) {
    e.preventDefault();
    if (!chat.querySelector("button").disabled) chat.requestSubmit();
  }
};
chat.onsubmit = async (e) => {
  e.preventDefault();
  const question = input.value.trim(),
    button = chat.querySelector("button");
  if (!question || button.disabled) return;
  button.disabled = true;
  messages.insertAdjacentHTML(
    "beforeend",
    '<div class="message user">' +
      escapeHtml(question) +
      '</div><div class="message bot loading">Đang tra cứu nguồn kiến thức…</div>',
  );
  input.value = "";
  const reply = messages.lastElementChild;
  reply.scrollIntoView({ block: "nearest" });
  try {
    const r = await fetch("/api/chat", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        question,
        disease: $("#chat-domain").value || null,
      }),
    });
    const data = await r.json();
    if (!r.ok) throw Error(data.error || "Không thể gửi câu hỏi.");
    const answer = data.answer || data.error || "Chưa có câu trả lời.";
    const markdown = DOMPurify.sanitize(
      marked.parse(answer, { breaks: true }),
      {
        ALLOWED_TAGS: [
          "p",
          "br",
          "ul",
          "ol",
          "li",
          "strong",
          "em",
          "pre",
          "code",
          "blockquote",
          "table",
          "thead",
          "tbody",
          "tr",
          "th",
          "td",
          "h1",
          "h2",
          "h3",
          "a",
        ],
        ALLOWED_ATTR: ["href"],
      },
    );
    reply.innerHTML = '<div class="answer">' + markdown + "</div>";
    if (data.sources?.length)
      reply.insertAdjacentHTML(
        "beforeend",
        "<b>Nguồn tham khảo</b>" +
          data.sources
            .map((s) => sourceLink(s, s.organization + " — " + s.title))
            .join(""),
      );
    if (data.disease) $("#chat-domain").value = data.disease;
    if (data.urgent) reply.classList.add("result-urgent");
    if (data.llm_used === false && !data.urgent)
      reply.insertAdjacentHTML(
        "beforeend",
        "<p>Mô hình chưa phản hồi. Nội dung được trích từ kho kiến thức.</p>",
      );
    if (data.agent_trace?.length)
      reply.insertAdjacentHTML(
        "beforeend",
        "<details><summary>Chi tiết xử lý</summary>" +
          data.agent_trace
            .map((a) =>
              escapeHtml(
                a.agent + " · " + a.status + " · " + a.elapsed_ms + " ms",
              ),
            )
            .join("<br>") +
          "</details>",
      );
    const copy = document.createElement("button");
    copy.textContent = "Sao chép";
    copy.onclick = async () => {
      try {
        await navigator.clipboard.writeText(answer);
        copy.textContent = "Đã sao chép";
      } catch {
        copy.textContent = "Không thể sao chép";
      }
      setTimeout(() => (copy.textContent = "Sao chép"), 2000);
    };
    reply.append(copy);
  } catch (error) {
    reply.classList.add("result-urgent");
    reply.textContent = "Gửi không thành công. Vui lòng thử lại.";
    if (!input.value) input.value = question;
  } finally {
    button.disabled = false;
    reply.classList.remove("loading");
    reply.scrollIntoView({ block: "nearest" });
  }
};
$("#relations").addEventListener("toggle", () => {
  if (!$("#relations").open || $("#edges").hasChildNodes()) return;
  load("graph", ({ available, edges }) => {
    const box = $("#edges");
    if (!available || !edges.length) {
      box.textContent = available
        ? "Chưa có quan hệ trong đồ thị."
        : "Chưa kết nối được Neo4j.";
      return;
    }
    const size = 10;
    let page = 0;
    function draw() {
      const rows = edges
        .slice(page * size, (page + 1) * size)
        .map(
          (e) =>
            "<tr><td>" +
            escapeHtml(e.source) +
            "</td><td>" +
            (e.source_url
              ? sourceLink({ url: e.source_url }, e.relation)
              : escapeHtml(e.relation)) +
            "</td><td>" +
            escapeHtml(e.target) +
            "</td></tr>",
        )
        .join("");
      box.innerHTML =
        "<table><thead><tr><th>Nguồn</th><th>Quan hệ</th><th>Đích</th></tr></thead><tbody>" +
        rows +
        "</tbody></table>";
      if (edges.length <= size) return;
      for (const delta of [-1, 1]) {
        const button = document.createElement("button");
        button.textContent = delta < 0 ? "Trang trước" : "Trang sau";
        button.disabled =
          page + delta < 0 || (page + delta) * size >= edges.length;
        button.onclick = () => {
          page += delta;
          draw();
          $("#relations").scrollIntoView({ block: "start" });
        };
        box.append(button);
      }
    }
    draw();
  });
});
