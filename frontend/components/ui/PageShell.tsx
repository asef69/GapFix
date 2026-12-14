import type { ReactNode } from "react";

type PageShellProps = {
  title: string;
  description?: string;
  children?: ReactNode;
};

/** Standard page container + heading used by every screen. */
export function PageShell({ title, description, children }: PageShellProps) {
  return (
    <div className="mx-auto w-full max-w-3xl px-4 py-10">
      <h1 className="text-3xl font-bold tracking-tight">{title}</h1>
      {description && <p className="mt-2 text-lg text-muted">{description}</p>}
      {children && <div className="mt-8 space-y-6">{children}</div>}
    </div>
  );
}
