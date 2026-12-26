export type ThemePreference = "system" | "light" | "dark";

const STORAGE_KEY = "math-book-reader-theme";
const query = window.matchMedia("(prefers-color-scheme: dark)");
const listeners = new Set<() => void>();

function read(): ThemePreference {
  try {
    const value = localStorage.getItem(STORAGE_KEY);
    return value === "light" || value === "dark" ? value : "system";
  } catch {
    return "system";
  }
}

let preference = read();

function apply() {
  const dark = preference === "dark" || (preference === "system" && query.matches);
  document.documentElement.dataset.theme = dark ? "dark" : "light";
}

query.addEventListener("change", apply);

export function getThemePreference(): ThemePreference {
  return preference;
}

export function setThemePreference(next: ThemePreference) {
  preference = next;
  try {
    localStorage.setItem(STORAGE_KEY, next);
  } catch {
    // Storage can be unavailable (private windows); the choice then lasts for this session only.
  }
  apply();
  listeners.forEach((notify) => notify());
}

export function subscribeThemePreference(notify: () => void): () => void {
  listeners.add(notify);
  return () => listeners.delete(notify);
}
