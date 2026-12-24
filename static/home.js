const homeNav = document.getElementById("home-nav");
const menuToggle = document.getElementById("menu-toggle");
const toolsToggle = document.getElementById("tools-toggle");
const toolLinks = document.getElementById("tool-links");
function setTools(open) {
  toolsToggle.setAttribute("aria-expanded", String(open));
  toolLinks.hidden = !open;
}
function setMenu(open) {
  menuToggle.setAttribute("aria-expanded", String(open));
  homeNav.classList.toggle("open", open);
  if (!open) setTools(false);
}
function updateHomeNav() {
  setMenu(false);
  for (const a of homeNav.querySelectorAll("a")) {
    if (a.hash === (location.hash || "#home"))
      a.setAttribute("aria-current", "page");
    else a.removeAttribute("aria-current");
  }
}
toolsToggle.onclick = () => setTools(toolLinks.hidden);
menuToggle.onclick = () => setMenu(!homeNav.classList.contains("open"));
document.addEventListener("keydown", (e) => {
  if (e.key !== "Escape") return;
  if (!toolLinks.hidden) {
    setTools(false);
    toolsToggle.focus();
  } else if (homeNav.classList.contains("open")) {
    setMenu(false);
    menuToggle.focus();
  }
});
for (const type of ["click", "focusin"])
  document.addEventListener(type, (e) => {
    if (!e.target.closest(".tool-menu")) setTools(false);
    if (
      !e.target.closest(".home-bar") ||
      (type === "click" && e.target.closest("a"))
    )
      setMenu(false);
  });
matchMedia("(max-width:1120px)").addEventListener("change", () =>
  setMenu(false),
);

function showHomeSources(sources) {
  const names = {
    WHO: "World Health Organization",
    CDC: "Centers for Disease Control and Prevention",
    NHS: "National Health Service",
    NHLBI: "National Heart, Lung, and Blood Institute",
    NIDDK: "National Institute of Diabetes and Digestive and Kidney Diseases",
  };
  const holder = document.getElementById("home-sources");
  holder.replaceChildren();
  for (const [code, name] of Object.entries(names)) {
    const source = sources.find(
      (s) =>
        s.organization.split(/[^A-Z]+/).includes(code) &&
        s.url.startsWith("https://"),
    );
    if (!source) continue;
    const link = document.createElement("a");
    link.href = source.url;
    link.target = "_blank";
    link.rel = "noopener noreferrer";
    const title = document.createElement("strong");
    title.textContent = code;
    link.append(title, name);
    holder.append(link);
  }
  if (!holder.childElementCount)
    holder.textContent = "Chưa có nguồn tham khảo.";
}
const homeSearch = document.querySelector("#home-search input");
function askHome(question) {
  if (!question.trim()) {
    homeSearch.focus();
    return;
  }
  if (chat.querySelector("button").disabled) {
    homeSearch.value = question;
    homeSearch.setCustomValidity("Vui lòng đợi câu trả lời trước khi gửi câu hỏi mới.");
    homeSearch.reportValidity();
    homeSearch.setCustomValidity("");
    return;
  }
  const draft = input.value;
  const send = () => {
    if (location.hash !== "#chat") return;
    $("#chat-domain").value = "";
    input.value = question.trim();
    chat.requestSubmit();
    input.value = draft;
    homeSearch.value = "";
    input.focus();
  };
  window.addEventListener("hashchange", send, { once: true });
  location.hash = "chat";
}
document.getElementById("home-search").onsubmit = (e) => {
  e.preventDefault();
  askHome(homeSearch.value);
};
document.querySelectorAll("#suggestions button").forEach((button) => {
  button.onclick = () => askHome(button.textContent);
});
