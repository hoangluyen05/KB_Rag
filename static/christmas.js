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

  const parade = decorate(document.body, "parade");
  const team = document.querySelector("#winter-sleigh").content.firstElementChild;
  parade.append(team);
  const part = name => team.querySelector("." + name);
  const sled = part("sled"), buck = part("buck"), head = part("head");
  const reins = part("reins"), wave = part("wave"), tail = part("tail");
  const legs = Array.from(team.querySelectorAll(".leg"), leg => ({
    leg, shin: leg.querySelector(".shin"),
    front: Number(leg.dataset.front), far: Number(leg.dataset.far)
  }));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)");
  const turn = 2 * Math.PI;
  let nextRun, frame;

  // All rotations share a time base, independent of the display refresh rate.
  function pose(seconds) {
    const beat = seconds * turn / .68;
    const rise = -5 * Math.sin(beat);
    const bounce = 3 * Math.sin(beat - .8);
    const angle = 2.6 * Math.cos(beat);
    buck.setAttribute("transform", `translate(0 ${rise}) rotate(${angle} 368 104)`);
    sled.setAttribute("transform", `translate(0 ${bounce}) rotate(${-angle * .6} 208 90)`);
    head.setAttribute("transform", `rotate(${4 * Math.sin(beat - .9)} 403 72)`);
    tail.setAttribute("transform", `rotate(${13 * Math.cos(beat)} 314 94)`);
    wave.setAttribute("transform", `rotate(${18 * Math.sin(seconds * 7)} 140 88)`);
    for (const {leg, shin, front, far} of legs) {
      const phase = beat + far * 1.35 + front * Math.PI;
      const swing = (front ? -28 : 26) + 41 * Math.cos(phase);
      const bend = (front ? 1 : -1) * (8 + 54 * (.5 + .5 * Math.sin(phase)));
      leg.setAttribute("transform", `rotate(${swing})`);
      shin.setAttribute("transform", `rotate(${bend} 0 26)`);
    }
    // The pivots above are the two anchor points, even when the team pitches.
    const slack = 6 * Math.cos(beat - .5);
    reins.setAttribute("d", `M208 ${90 + bounce} Q279 ${130 + slack} 368 ${104 + rise}
      M208 ${90 + bounce} Q282 ${111 + slack} 368 ${104 + rise}`);
    return bounce;
  }

  function dropGift(x, y, count) {
    const gift = decorate(parade, "parcel");
    gift.style.left = x + "px";
    gift.style.top = y + "px";
    gift.style.setProperty("--hue", [0, 158, 32, 203][count % 4] + "deg");
    gift.style.setProperty("--drift", (Math.random() - .5) * 70 + "px");
    gift.style.setProperty("--fall", 32 + Math.random() * 46 + "vh");
    gift.onanimationend = () => gift.remove();
  }

  function stopRun() {
    cancelAnimationFrame(frame);
    clearTimeout(nextRun);
    team.style.transform = "";
    parade.querySelectorAll(".winter-parcel").forEach(el => el.remove());
  }
  function run() {
    stopRun();
    if (document.hidden || reduced.matches || !parade.offsetWidth) return;
    const width = parade.clientWidth, size = team.clientWidth;
    const top = team.getBoundingClientRect().top - parade.getBoundingClientRect().top;
    const scale = size / 480;
    const duration = width <= 740 ? 6800 : 10500;
    let start, nextDrop = 0, count = 0;

    function tick(now) {
      start ??= now;
      const elapsed = now - start;
      const progress = elapsed / duration;
      if (progress >= 1) {
        team.style.transform = "";
        nextRun = setTimeout(run, 12000);
        return;
      }
      const x = (width + size) * progress - size;
      const y = scale * 9 * Math.sin(progress * turn * 2);
      const bounce = pose(elapsed / 1000);
      team.style.transform = `translate3d(${x}px,${y}px,0)`;
      const giftX = x + 92 * scale;
      if (elapsed >= nextDrop && giftX > 24 && giftX < width - 24) {
        dropGift(giftX, top + y + (130 + bounce) * scale, count++);
        nextDrop = elapsed + (width <= 740 ? 1250 : 1080);
      }
      frame = requestAnimationFrame(tick);
    }
    frame = requestAnimationFrame(tick);
  }

  new ResizeObserver(run).observe(parade);
  reduced.addEventListener("change", run);
  document.addEventListener("visibilitychange", run);
  window.addEventListener("hashchange", () => requestAnimationFrame(run));
  function apply(enabled) {
    root.classList.toggle("winter", enabled);
    for (const button of buttons) {
      button.setAttribute("aria-pressed", String(enabled));
      button.title = (enabled ? "Tắt" : "Bật") + " giao diện Giáng sinh";
    }
    run();
  }
  const saved = read("localStorage", key);
  apply(saved === null ? seasonal : saved === "true");
  window.addEventListener("storage", e => {
    if (e.key === key) apply(e.newValue === null ? seasonal : e.newValue === "true");
  });
})();
