import { cn } from "@/lib/cn";

type SpinnerProps = {
  size?: "sm" | "md";
  /** Announced to screen readers. */
  label?: string;
};

export function Spinner({ size = "md", label = "Loading" }: SpinnerProps) {
  return (
    <span role="status" className="inline-flex items-center">
      <span
        aria-hidden="true"
        className={cn(
          "inline-block animate-spin rounded-full border-2 border-current border-t-transparent",
          size === "sm" ? "h-4 w-4" : "h-6 w-6",
        )}
      />
      <span className="sr-only">{label}</span>
    </span>
  );
}
