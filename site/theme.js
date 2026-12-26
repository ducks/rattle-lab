// Apply a saved choice before CSS paints. Without a choice CSS follows the OS.
const root = document.documentElement;
const key = "rattle-labs-theme";
const systemDark = matchMedia("(prefers-color-scheme: dark)");
try {
  const saved = localStorage.getItem(key);
  if (saved === "dark" || saved === "light") root.dataset.theme = saved;
} catch {
  // Storage can be disabled in private or embedded contexts.
}

document.addEventListener("DOMContentLoaded", () => {
  const button = document.querySelector(".theme");
  function update() {
    const dark = root.dataset.theme
      ? root.dataset.theme === "dark"
      : systemDark.matches;
    button.setAttribute("aria-pressed", String(dark));
    button.title = dark ? "Switch to light mode" : "Switch to dark mode";
  }
  button.onclick = () => {
    const theme =
      button.getAttribute("aria-pressed") === "true" ? "light" : "dark";
    root.dataset.theme = theme;
    try {
      localStorage.setItem(key, theme);
    } catch {
      // The switch still works on this page.
    }
    update();
  };
  systemDark.addEventListener("change", update);
  update();
  button.hidden = false;
});
