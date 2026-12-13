"use client";

import { useEffect, useRef, useState } from "react";
import ReportView from "@/components/ReportView";
import StepsTimeline from "@/components/StepsTimeline";
import { analyze, wakeBackend } from "@/lib/api";
import { SAMPLE_REPORT } from "@/lib/sample";
import type { Report, Step } from "@/lib/types";

const EXAMPLES = [
  { restaurant: "Cafe Aylanto", area: "Gulberg" },
  { restaurant: "Butt Karahi", area: "Lakshmi Chowk" },
  { restaurant: "Howdy", area: "DHA" },
];

export default function Home() {
  const [restaurant, setRestaurant] = useState("");
  const [area, setArea] = useState("");
  const [steps, setSteps] = useState<Step[]>([]);
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");
  const [running, setRunning] = useState(false);
  const abortRef = useRef<AbortController | null>(null);

  // Wake the free backend as soon as someone opens the page.
  useEffect(() => {
    wakeBackend();
  }, []);

  function upsertStep(s: Step) {
    setSteps((prev) => {
      const i = prev.findIndex((p) => p.id === s.id);
      if (i === -1) return [...prev, s];
      const next = [...prev];
      next[i] = s;
      return next;
    });
  }

  async function run(name = restaurant, where = area) {
    if (name.trim().length < 2 || running) return;
    setRestaurant(name);
    setArea(where);
    setSteps([]);
    setReport(null);
    setError("");
    setRunning(true);
    abortRef.current = new AbortController();
    try {
      upsertStep({ id: "wake", label: "Connecting to the ReviewRadar agent", status: "running" });
      const awake = await wakeBackend();
      upsertStep({ id: "wake", label: "Connected to the ReviewRadar agent", status: awake ? "done" : "failed",
        detail: awake ? "" : "Server is waking up, this can take up to a minute" });
      await analyze(name.trim(), where.trim(), (e) => {
        if (e.type === "step") upsertStep(e);
        else if (e.type === "report") setReport(e.report);
        else if (e.type === "error") setError(e.message);
      }, abortRef.current.signal);
    } catch (err) {
      console.error(err);
      setError("Couldn't reach the ReviewRadar agent right now. Try again in a minute.");
    } finally {
      setRunning(false);
    }
  }

  return (
    <main className="mx-auto max-w-3xl space-y-6 px-4 py-10">
      <header className="space-y-2">
        <h1 className="text-3xl font-bold tracking-tight">
          Review<span className="text-brand">Radar</span>
        </h1>
        <p className="text-muted">
          What Lahore is saying about your restaurant, read from live reviews across the web in about a minute.
        </p>
      </header>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          run();
        }}
        className="space-y-3 rounded-xl bg-white p-4 shadow-sm ring-1 ring-slate-200"
      >
        <div className="grid gap-3 sm:grid-cols-[2fr_1fr_auto]">
          <input
            value={restaurant}
            onChange={(e) => setRestaurant(e.target.value)}
            placeholder="Restaurant name, e.g. Cafe Aylanto"
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-brand"
            required
            minLength={2}
          />
          <input
            value={area}
            onChange={(e) => setArea(e.target.value)}
            placeholder="Area, e.g. Gulberg"
            className="rounded-lg border border-slate-300 px-3 py-2 outline-none focus:border-brand"
          />
          <button
            type="submit"
            disabled={running}
            className="rounded-lg bg-brand px-5 py-2 font-medium text-white disabled:opacity-60"
          >
            {running ? "Analyzing…" : "Analyze"}
          </button>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-sm">
          <span className="text-muted">Try:</span>
          {EXAMPLES.map((ex) => (
            <button
              key={ex.restaurant}
              type="button"
              disabled={running}
              onClick={() => run(ex.restaurant, ex.area)}
              className="rounded-full bg-slate-100 px-3 py-1 hover:bg-slate-200 disabled:opacity-60"
            >
              {ex.restaurant}, {ex.area}
            </button>
          ))}
          <button
            type="button"
            disabled={running}
            onClick={() => { setSteps([]); setError(""); setReport(SAMPLE_REPORT); }}
            className="ml-auto text-xs text-muted underline"
          >
            See a sample report
          </button>
        </div>
      </form>

      {running && !steps.some((s) => s.id === "analyze" && s.status === "done") && (
        <p className="text-sm text-muted">Reading your reviews across the web…</p>
      )}
      <StepsTimeline steps={steps} />

      {error && (
        <div className="flex items-center justify-between gap-3 rounded-xl bg-red-50 p-4 text-sm text-red-700 ring-1 ring-red-200">
          <span>{error}</span>
          <button onClick={() => run()} className="rounded-lg bg-white px-3 py-1 font-medium ring-1 ring-red-200">
            Try again
          </button>
        </div>
      )}

      {report && <ReportView report={report} />}

      <footer className="pt-6 text-center text-xs text-muted">
        Live web data by Olostep · Analysis by Gemini · Built for the Olostep × Dev Weekends hackathon
      </footer>
    </main>
  );
}
