// Small seasonal enhancement; no tracking, external scripts or animation timer.
(() => {
  "use strict";
  const now = new Date();
  const month = now.getMonth();
  if (!(month === 11 || (month === 0 && now.getDate() <= 15))) return;
  const header = document.querySelector("header");
  const hero = document.querySelector(".hero");
  if (!header || !hero) return;
  const decoration = (className, count) => {
    const wrapper = document.createElement("div");
    wrapper.className = className;
    wrapper.setAttribute("aria-hidden", "true");
    for (let i = 0; i < count; i++) wrapper.append(document.createElement("i"));
    return wrapper;
  };
  header.append(decoration("winter-garland", 28));
  if (hero.hidden) return;
  const snow = decoration("winter-snow", 16);
  const motion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const contrast = window.matchMedia("(forced-colors: active)");
  const labels = {
    kk: ["Қар", "Қар жаууы"],
    ru: ["Снег", "Падающий снег"],
    en: ["Snow", "Falling snow"]
  };
  const [label, accessible] = labels[document.documentElement.lang] || labels.kk;
  const toggle = document.createElement("button");
  toggle.className = "winter-toggle";
  toggle.type = "button";
  toggle.setAttribute("aria-label", accessible);
  const icon = document.createElement("span");
  icon.setAttribute("aria-hidden", "true");
  icon.textContent = "❄";
  toggle.append(icon, document.createTextNode(label));
  let enabled = true;
  try { enabled = localStorage.getItem("cd-winter-snow") !== "off"; } catch {}
  const render = () => {
    const suppress = motion.matches || contrast.matches;
    snow.hidden = !enabled || suppress;
    toggle.hidden = suppress;
    toggle.setAttribute("aria-pressed", String(enabled && !suppress));
  };
  toggle.addEventListener("click", () => {
    enabled = !enabled;
    try { localStorage.setItem("cd-winter-snow", enabled ? "on" : "off"); } catch {}
    render();
  });
  motion.addEventListener("change", render);
  contrast.addEventListener("change", render);
  hero.append(snow, toggle);
  render();
})();
