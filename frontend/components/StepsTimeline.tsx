import type { Step } from "@/lib/types";

const icon = { running: "⏳", done: "✓", failed: "✕" } as const;
const color = { running: "text-brand", done: "text-green-600", failed: "text-red-600" } as const;

export default function StepsTimeline({ steps }: { steps: Step[] }) {
  if (!steps.length) return null;
  return (
    <ol className="space-y-2 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
      {steps.map((s) => (
        <li key={s.id} className="flex items-start gap-3 text-sm">
          <span className={`mt-0.5 w-4 shrink-0 font-bold ${color[s.status]} ${s.status === "running" ? "animate-pulse" : ""}`}>
            {icon[s.status]}
          </span>
          <div className="min-w-0">
            <p className="font-medium">{s.label}</p>
            {s.detail && <p className="truncate text-xs text-muted">{s.detail}</p>}
          </div>
        </li>
      ))}
    </ol>
  );
}
