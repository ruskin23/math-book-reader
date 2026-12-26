import { useSyncExternalStore } from "react";
import { cn } from "@/lib/cn";
import {
  getThemePreference,
  setThemePreference,
  subscribeThemePreference,
  type ThemePreference,
} from "@/lib/theme";

const OPTIONS: { value: ThemePreference; label: string }[] = [
  { value: "light", label: "Light" },
  { value: "system", label: "Auto" },
  { value: "dark", label: "Dark" },
];

export function ThemeToggle() {
  const current = useSyncExternalStore(subscribeThemePreference, getThemePreference);
  return (
    <div role="radiogroup" aria-label="Theme" className="flex rounded-md bg-sunken p-0.5">
      {OPTIONS.map(({ value, label }) => (
        <button
          key={value}
          type="button"
          role="radio"
          aria-checked={current === value}
          onClick={() => setThemePreference(value)}
          className={cn(
            "flex-1 rounded-sm px-2 py-1 text-xs font-medium transition-colors",
            current === value ? "bg-surface text-ink shadow-sm" : "text-muted hover:text-ink",
          )}
        >
          {label}
        </button>
      ))}
    </div>
  );
}
