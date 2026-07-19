import type { ReactNode } from "react";

export function Card({ children, className = "" }: { children: ReactNode; className?: string }) {
  return (
    <div className={`bg-white rounded-lg border border-slate-200 p-5 shadow-sm ${className}`}>
      {children}
    </div>
  );
}

export function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <Card>
      <p className="text-sm text-slate-500">{label}</p>
      <p className="text-3xl font-semibold mt-1">{value}</p>
    </Card>
  );
}

export function Button({
  children,
  onClick,
  type = "button",
  disabled = false,
  variant = "primary",
  className = "",
}: {
  children: ReactNode;
  onClick?: () => void;
  type?: "button" | "submit";
  disabled?: boolean;
  variant?: "primary" | "secondary";
  className?: string;
}) {
  const base = "px-4 py-2 rounded-md text-sm font-medium transition disabled:opacity-50 disabled:cursor-not-allowed";
  const styles =
    variant === "primary"
      ? "bg-slate-900 text-white hover:bg-slate-700"
      : "bg-white text-slate-900 border border-slate-300 hover:bg-slate-50";
  return (
    <button type={type} onClick={onClick} disabled={disabled} className={`${base} ${styles} ${className}`}>
      {children}
    </button>
  );
}

export function Input({
  label,
  ...props
}: { label: string } & React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <label className="block">
      <span className="text-sm font-medium text-slate-700">{label}</span>
      <input
        {...props}
        className="mt-1 block w-full rounded-md border border-slate-300 px-3 py-2 text-sm focus:outline-none focus:ring-2 focus:ring-slate-400"
      />
    </label>
  );
}

export function Spinner({ label }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 text-slate-500 text-sm py-8 justify-center">
      <svg className="animate-spin h-4 w-4" viewBox="0 0 24 24" fill="none">
        <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
        <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v4a4 4 0 00-4 4H4z" />
      </svg>
      {label ?? "Loading…"}
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div className="bg-red-50 border border-red-200 text-red-700 text-sm rounded-md px-4 py-3">
      {message}
    </div>
  );
}

const badgeColors: Record<string, string> = {
  met: "bg-green-100 text-green-800",
  go: "bg-green-100 text-green-800",
  low: "bg-green-100 text-green-800",
  completed: "bg-green-100 text-green-800",
  active: "bg-green-100 text-green-800",
  conditional: "bg-amber-100 text-amber-800",
  conditional_go: "bg-amber-100 text-amber-800",
  medium: "bg-amber-100 text-amber-800",
  review: "bg-amber-100 text-amber-800",
  review_required: "bg-amber-100 text-amber-800",
  pending: "bg-slate-100 text-slate-700",
  running: "bg-blue-100 text-blue-800",
  high: "bg-orange-100 text-orange-800",
  not_met: "bg-red-100 text-red-800",
  no_go: "bg-red-100 text-red-800",
  critical: "bg-red-100 text-red-800",
  failed: "bg-red-100 text-red-800",
};

export function Badge({ value }: { value: string }) {
  const color = badgeColors[value] ?? "bg-slate-100 text-slate-700";
  return (
    <span className={`inline-block px-2 py-0.5 rounded text-xs font-medium uppercase tracking-wide ${color}`}>
      {value.replace(/_/g, " ")}
    </span>
  );
}
