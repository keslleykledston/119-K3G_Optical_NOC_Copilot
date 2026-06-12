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
  return (
    <Card className={cn("border-l-4", accents[accent].split(" ")[0])}>
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent>
        {loading ? (
          <Skeleton className="h-8 w-16" />
        ) : (
          <>
            <p className={cn("text-3xl font-bold tabular-nums", accents[accent].split(" ").slice(1))}>
              {value}
            </p>
            {subtitle && <p className="mt-1 text-xs text-gray-500">{subtitle}</p>}
          </>
        )}
      </CardContent>
    </Card>
  );
}
