import { cn } from "@/lib/utils";

export function Input(props: React.InputHTMLAttributes<HTMLInputElement>) {
  return (
    <input
      {...props}
      className={cn(
        "flex h-9 w-full rounded-md border border-noc-border bg-noc-bg px-3 py-1 text-sm text-gray-100",
        "placeholder:text-gray-500 focus:outline-none focus:ring-2 focus:ring-blue-500/50",
        props.className
      )}
    />
  );
}

export function Select(props: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <select
      {...props}
      className={cn(
        "flex h-9 rounded-md border border-noc-border bg-noc-bg px-3 py-1 text-sm text-gray-100",
        "focus:outline-none focus:ring-2 focus:ring-blue-500/50",
        props.className
      )}
    />
  );
}
