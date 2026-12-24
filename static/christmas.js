(() => {
  const root = document.documentElement;
  const key = "duongsang.christmas";
  const date = new Date();
  const seasonal = date.getMonth() === 11 || (date.getMonth() === 0 && date.getDate() <= 5);
  function read(store, name) {
    try { return window[store].getItem(name); } catch { return null; }
  }
  function save(store, name, value) {
    try { window[store].setItem(name, value); } catch { /* Private browsing */ }
  }
  const buttons = [".home-bar", "header", "aside"].map(selector => {
    const button = document.createElement("button");
    button.className = "winter-toggle";
    button.type = "button";
    button.setAttribute("aria-label", "Giao diện Giáng sinh");
    button.textContent = "❄︎";
    document.querySelector(selector).append(button);
    button.onclick = () => {
      const enabled = !root.classList.contains("winter");
      save("localStorage", key, String(enabled));
      apply(enabled);
    };
    return button;
  });
  function decorate(parent, name) {
    const el = document.createElement("i");
    el.className = "winter-" + name;
    el.setAttribute("aria-hidden", "true");
    parent.append(el);
    return el;
  }
  const hero = document.querySelector(".home-hero");
  const lights = decorate(document.body, "lights");
  const snow = decorate(document.body, "snow");
  for (let i = 0; i < 36; i++) {
    decorate(lights, "bulb").style.animationDelay = -(i % 5) + "s";
  }
  for (let i = 0; i < 72; i++) {
    const flake = decorate(snow, "flake");
    flake.style.left = ((i * 37 + Math.random()) % 72) / 72 * 100 + "%";
    flake.style.width = 5 + Math.random() * 13 + "px";
    flake.style.animationDuration = 12 + Math.random() * 14 + "s";
    flake.style.animationDelay = -Math.random() * 26 + "s";
  }
  decorate(hero, "pine");
  function addScene(parent, name) {
    const scene = decorate(parent, name);
    decorate(scene, "gifts");
    decorate(scene, "twinkle");
    return scene;
  }
  addScene(hero, "tree");
  addScene(document.querySelector("#tools"), "santa");
  addScene(document.querySelector("#lookup"), "tree");
  addScene(document.querySelector("#lookup"), "santa");
  const rail = addScene(document.querySelector("aside"), "tree");
  document.querySelector("#collapse").before(rail);
  decorate(document.querySelector("#references"), "gifts");
  decorate(hero, "stars");
  for (const parent of document.querySelectorAll(".home-foot, #tools, #about")) {
    const grove = decorate(parent, "grove");
    decorate(grove, "twinkle");
  }

  // Measure the moving saddle so each parcel starts at the reindeer's back.
  const parade = decorate(document.body, "parade");
  const deer = decorate(parade, "deer");
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  let nextRun, drops;
  function stopRun() {
    clearTimeout(nextRun);
    clearInterval(drops);
    deer.getAnimations().forEach(animation => animation.cancel());
    parade.querySelectorAll(".winter-parcel").forEach(el => el.remove());
  }
  function run() {
    stopRun();
    if (document.hidden || reduced.matches || !parade.offsetWidth) return;
    const mobile = innerWidth <= 740;
    const duration = mobile ? 6800 : 10500;
    const crossing = deer.animate([
      { transform: "translateX(-110%)" },
      { transform: "translateX(105vw)" }
    ], { duration });
    let count = 0;
    drops = setInterval(() => {
      const box = deer.getBoundingClientRect();
      const x = box.left + box.width * .28;
      if (x < 22 || x > innerWidth - 22) return;
      const gift = decorate(parade, "parcel");
      gift.style.left = x + "px";
      gift.style.top = box.top + box.height * .36 + "px";
      gift.style.setProperty("--hue", [0, 158, 32, 203][count++ % 4] + "deg");
      gift.style.setProperty("--drift", (Math.random() - .5) * 70 + "px");
      gift.style.setProperty("--fall", 32 + Math.random() * 46 + "vh");
      gift.onanimationend = () => gift.remove();
    }, mobile ? 1020 : 840);
    crossing.onfinish = () => {
      clearInterval(drops);
      nextRun = setTimeout(run, 24000);
    };
  }
  const results = new MutationObserver(run);
  document.querySelectorAll(".screening-result").forEach(el =>
    results.observe(el, {attributes:true, attributeFilter:["hidden"]}));
  reduced.addEventListener("change", run);
  document.addEventListener("visibilitychange", run);
  window.addEventListener("hashchange", run);
  const flight = decorate(hero, "flight");
  function fly() {
    if (!root.classList.contains("winter") || !hero.offsetWidth ||
        matchMedia("(prefers-reduced-motion: reduce)").matches ||
        read("sessionStorage", key + ".flight")) return;
    save("sessionStorage", key + ".flight", "1");
    decorate(flight, "sleigh").onanimationend = e => e.target.remove();
  }
  function apply(enabled) {
    root.classList.toggle("winter", enabled);
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(enabled));
      button.title = (enabled ? "Tắt" : "Bật") + " giao diện Giáng sinh";
    }
    if (!enabled) flight.replaceChildren();
    fly();
    run();
  }
  const saved = read("localStorage", key);
  apply(saved === null ? seasonal : saved === "true");
  window.addEventListener("hashchange", () => requestAnimationFrame(fly));
  window.addEventListener("storage", e => {
    if (e.key === key) apply(e.newValue === null ? seasonal : e.newValue === "true");
  });
})();
