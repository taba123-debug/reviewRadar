import type { Quote, Report } from "@/lib/types";

function site(url: string) {
  try {
    return new URL(url).hostname.replace(/^www\./, "");
  } catch {
    return "source";
  }
}

function QuoteLine({ q }: { q: Quote }) {
  return (
    <blockquote className="border-l-2 border-slate-200 pl-3 text-sm text-slate-700">
      “{q.text}”{" "}
      {q.source_url.startsWith("http") && (
        <a href={q.source_url} target="_blank" rel="noopener noreferrer" className="whitespace-nowrap text-xs text-brand underline">
          {site(q.source_url)} ↗
        </a>
      )}
    </blockquote>
  );
}

function ScoreDial({ score, label }: { score: number; label: string }) {
  const tone = score >= 70 ? "text-green-600 ring-green-200" : score >= 45 ? "text-amber-600 ring-amber-200" : "text-red-600 ring-red-200";
  return (
    <div className={`flex h-24 w-24 shrink-0 flex-col items-center justify-center rounded-full bg-white ring-8 ${tone}`}>
      <span className="text-3xl font-bold">{score}</span>
      <span className="text-xs uppercase tracking-wide">{label}</span>
    </div>
  );
}

const sevColor: Record<string, string> = {
  high: "bg-red-100 text-red-700",
  medium: "bg-amber-100 text-amber-700",
  low: "bg-slate-100 text-slate-600",
};

export default function ReportView({ report }: { report: Report }) {
  const r = report;
  return (
    <div className="space-y-6">
      {r.is_sample && (
        <p className="rounded-xl bg-amber-50 p-3 text-sm text-amber-800 ring-1 ring-amber-200">
          This is a <b>sample report</b> for a fictional restaurant, to show what ReviewRadar produces. Run a live analysis for real data.
        </p>
      )}

      <section className="flex items-center gap-5 rounded-xl bg-white p-5 shadow-sm ring-1 ring-slate-200">
        <ScoreDial score={r.sentiment_score} label={r.sentiment_label} />
        <div>
          <h2 className="text-lg font-semibold">
            {r.restaurant}
            {r.area ? `, ${r.area}` : ""}
          </h2>
          <p className="mt-1 text-sm text-slate-700">{r.summary}</p>
          <p className="mt-2 text-xs text-muted">
            {r.reviews_analyzed} reviews analyzed · data quality: {r.data_quality.level}
            {r.data_quality.level !== "good" && r.data_quality.note ? ` (${r.data_quality.note})` : ""}
          </p>
        </div>
      </section>

      <section>
        <h3 className="mb-3 font-semibold">🔥 Top issues to fix</h3>
        <div className="space-y-3">
          {r.top_issues.length === 0 && <p className="text-sm text-muted">No repeated complaints found.</p>}
          {r.top_issues.slice(0, 3).map((i) => (
            <div key={i.theme} className="space-y-2 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{i.theme}</span>
                <span className={`rounded-full px-2 py-0.5 text-xs ${sevColor[i.severity] ?? sevColor.low}`}>{i.severity}</span>
                <span className="text-xs text-muted">{i.mentions} mention{i.mentions === 1 ? "" : "s"}</span>
              </div>
              {i.quotes.slice(0, 2).map((q, k) => <QuoteLine key={k} q={q} />)}
            </div>
          ))}
        </div>
      </section>

      <section>
        <h3 className="mb-3 font-semibold">💚 What customers love</h3>
        <div className="grid gap-3 sm:grid-cols-2">
          {r.what_customers_love.slice(0, 4).map((l) => (
            <div key={l.theme} className="space-y-2 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
              <p className="font-medium">
                {l.theme} <span className="text-xs font-normal text-muted">· {l.mentions}</span>
              </p>
              {l.quotes.slice(0, 1).map((q, k) => <QuoteLine key={k} q={q} />)}
            </div>
          ))}
        </div>
      </section>

      <section>
        <h3 className="mb-3 font-semibold">✅ Do this week</h3>
        <ol className="space-y-2 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200">
          {r.suggested_actions.map((a, k) => (
            <li key={k} className="text-sm">
              <span className="font-medium">{k + 1}. {a.action}</span>
              <span className="text-muted"> because {a.why.charAt(0).toLowerCase() + a.why.slice(1)}</span>
            </li>
          ))}
        </ol>
      </section>

      {r.sources.length > 0 && (
        <section>
          <h3 className="mb-2 font-semibold">🔗 Live sources (via Olostep)</h3>
          <ul className="space-y-1 text-sm">
            {r.sources.map((s) => (
              <li key={s.url} className="truncate">
                <a href={s.url} target="_blank" rel="noopener noreferrer" className="text-brand underline">{s.site}</a>
                <span className="text-muted"> · {s.title}</span>
              </li>
            ))}
          </ul>
        </section>
      )}
    </div>
  );
}
