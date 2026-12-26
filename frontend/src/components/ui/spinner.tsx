import { cn } from "@/lib/cn";

export function Spinner({ className }: { className?: string }) {
  return (
    <span
      className={cn(
        "inline-block size-3.5 animate-spin rounded-full border-2 border-line border-t-accent",
        className,
      )}
      role="status"
      aria-label="Loading"
    />
  );
}
