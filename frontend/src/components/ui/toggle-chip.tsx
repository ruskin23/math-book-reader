import type { ReactNode } from "react";
import { cn } from "@/lib/cn";

export function ToggleChip({
  pressed,
  onPressedChange,
  children,
}: {
  pressed: boolean;
  onPressedChange: (pressed: boolean) => void;
  children: ReactNode;
}) {
  return (
    <button
      type="button"
      aria-pressed={pressed}
      onClick={() => onPressedChange(!pressed)}
      className={cn(
        "h-7 rounded-md border px-2.5 text-xs font-medium transition-colors",
        pressed
          ? "border-accent bg-accent text-accent-ink"
          : "border-line bg-surface text-muted hover:text-ink",
      )}
    >
      {children}
    </button>
  );
}
