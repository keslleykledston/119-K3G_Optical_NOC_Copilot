import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { cn } from "@/lib/utils";

interface StatCardProps {
  title: string;
  value: number | string;
  accent?: "critical" | "major" | "minor" | "warning" | "default";
  loading?: boolean;
  subtitle?: string;
}

const accents = {
  critical: "border-l-red-500 text-red-400",
  major: "border-l-orange-500 text-orange-400",
  minor: "border-l-yellow-500 text-yellow-300",
  warning: "border-l-blue-500 text-blue-400",
  default: "border-l-gray-600 text-white",
};

export function StatCard({ title, value, accent = "default", loading, subtitle }: StatCardProps) {
  const borderClass = accents[accent].split(" ")[0];
  const valueClass = accents[accent].split(" ").slice(1).join(" ");

  return (
    <Card
      className={cn(
        "flex h-full min-h-[112px] min-w-0 flex-col border-l-4",
        borderClass,
      )}
    >
      <CardHeader className="pb-1">
        <CardTitle className="line-clamp-2 text-xs leading-snug">{title}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-1 flex-col justify-center pt-0">
        {loading ? (
          <Skeleton className="h-8 w-16" />
        ) : (
          <>
            <p
              className={cn(
                "text-2xl font-bold tabular-nums sm:text-3xl",
                valueClass,
              )}
            >
              {value}
            </p>
            {subtitle && (
              <p className="mt-1 line-clamp-2 text-xs text-gray-500">{subtitle}</p>
            )}
          </>
        )}
      </CardContent>
    </Card>
  );
}
