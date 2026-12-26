import type { InputHTMLAttributes } from "react";
import { cn } from "@/lib/cn";

export function Input({ className, ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      className={cn(
        "h-8 rounded-md border border-line bg-surface px-2.5 text-sm text-ink",
        "placeholder:text-muted focus-visible:border-accent",
        className,
      )}
      {...props}
    />
  );
}
