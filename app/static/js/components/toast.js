import { esc } from "../utils.js";

export function showToast(message, { error = false } = {}) {
  const stack = document.getElementById("toastStack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = `toast-item${error ? " is-error" : ""}`;
  el.innerHTML = esc(message);
  stack.appendChild(el);
  setTimeout(() => {
    el.remove();
  }, 3000);
}
