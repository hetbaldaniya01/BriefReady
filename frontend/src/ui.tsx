import { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode, SelectHTMLAttributes, TextareaHTMLAttributes } from "react";
import { Loader2 } from "lucide-react";

type Variant = "primary" | "outline" | "ghost" | "danger";

const VARIANTS: Record<Variant, string> = {
  primary: "bg-forest text-ivory hover:bg-forest/90",
  outline: "border border-gold text-forest hover:bg-gold/10",
  ghost: "text-forest hover:bg-forest/5",
  danger: "bg-red-800 text-white hover:bg-red-900",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: Variant }) {
  return (
    <button
      className={`inline-flex items-center justify-center gap-2 rounded-xl px-4 py-2 text-sm font-medium transition disabled:cursor-not-allowed disabled:opacity-50 ${VARIANTS[variant]} ${className}`}
      {...props}
    />
  );
}

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return <div className={`rounded-2xl border border-gold/30 bg-white/80 p-5 shadow-sm ${className}`}>{children}</div>;
}

export function PageHeader({ title, subtitle, actions }: { title: string; subtitle?: string; actions?: ReactNode }) {
  return (
    <div className="mb-6 flex flex-wrap items-end justify-between gap-4">
      <div>
        <h1 className="text-3xl text-forest">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-charcoal/70">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap gap-2">{actions}</div>}
    </div>
  );
}

export const CLASS_META = {
  confirmed: { label: "Confirmed", cls: "bg-forest/10 text-forest border-forest/30" },
  unclear: { label: "Unclear", cls: "bg-gold/15 text-[#7a6236] border-gold/50" },
  missing: { label: "Missing", cls: "bg-charcoal/10 text-charcoal border-charcoal/30" },
  conflict: { label: "Conflict", cls: "bg-red-50 text-red-800 border-red-300" },
} as const;

export function ClassBadge({ value }: { value: string }) {
  const meta = CLASS_META[value as keyof typeof CLASS_META] ?? CLASS_META.missing;
  return <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.cls}`}>{meta.label}</span>;
}

const PRIORITY_CLASS: Record<string, string> = {
  high: "bg-red-50 text-red-800 border-red-300",
  medium: "bg-gold/15 text-[#7a6236] border-gold/50",
  low: "bg-charcoal/5 text-charcoal border-charcoal/20",
};

export function PriorityBadge({ value }: { value: string }) {
  return (
    <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize ${PRIORITY_CLASS[value] ?? PRIORITY_CLASS.low}`}>
      {value} priority
    </span>
  );
}

const STATUS_META: Record<string, { label: string; cls: string }> = {
  draft: { label: "Draft", cls: "bg-charcoal/5 text-charcoal border-charcoal/20" },
  analysed: { label: "Analysed", cls: "bg-forest/10 text-forest border-forest/30" },
  pending_review: { label: "Pending review", cls: "bg-gold/15 text-[#7a6236] border-gold/50" },
  changes_requested: { label: "Changes requested", cls: "bg-red-50 text-red-800 border-red-300" },
  approved: { label: "Approved", cls: "bg-forest text-ivory border-forest" },
};

export function StatusBadge({ value }: { value: string }) {
  const meta = STATUS_META[value] ?? STATUS_META.draft;
  return <span className={`inline-block rounded-full border px-2.5 py-0.5 text-xs font-medium ${meta.cls}`}>{meta.label}</span>;
}

export function Field({ label, hint, error, children }: { label: string; hint?: string; error?: string; children: ReactNode }) {
  return (
    <label className="block space-y-1.5">
      <span className="text-sm font-medium text-charcoal">{label}</span>
      {children}
      {error ? (
        <span className="block text-xs text-red-700">{error}</span>
      ) : (
        hint && <span className="block text-xs text-charcoal/60">{hint}</span>
      )}
    </label>
  );
}

const INPUT =
  "w-full rounded-xl border border-gold/40 bg-white px-3 py-2 text-sm text-charcoal placeholder:text-charcoal/40 focus:border-forest focus:outline-none focus:ring-2 focus:ring-forest/20";

export function Input({ className = "", ...props }: InputHTMLAttributes<HTMLInputElement>) {
  return <input className={`${INPUT} ${className}`} {...props} />;
}

export function Textarea({ className = "", ...props }: TextareaHTMLAttributes<HTMLTextAreaElement>) {
  return <textarea className={`${INPUT} ${className}`} {...props} />;
}

export function Select({ className = "", ...props }: SelectHTMLAttributes<HTMLSelectElement>) {
  return <select className={`${INPUT} ${className}`} {...props} />;
}

export function Alert({ tone = "error", children }: { tone?: "error" | "success" | "info"; children: ReactNode }) {
  const styles = {
    error: "border-red-300 bg-red-50 text-red-800",
    success: "border-forest/30 bg-forest/5 text-forest",
    info: "border-gold/50 bg-gold/10 text-charcoal",
  };
  return <div className={`rounded-xl border px-4 py-3 text-sm ${styles[tone]}`}>{children}</div>;
}

export function Empty({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-2xl border border-dashed border-gold/50 p-8 text-center">
      <p className="font-serif text-lg text-forest">{title}</p>
      {children && <div className="mt-2 text-sm text-charcoal/70">{children}</div>}
    </div>
  );
}

export function Spinner() {
  return <Loader2 className="h-6 w-6 animate-spin text-gold" aria-label="Loading" />;
}
