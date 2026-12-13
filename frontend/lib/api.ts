import type { AgentEvent } from "./types";

// The backend URL. Set NEXT_PUBLIC_API_URL in .env.local (local) and in Vercel (production).
export const API_URL = (process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000").replace(/\/$/, "");

/** Wake the backend (Render free tier sleeps when idle). */
export async function wakeBackend(): Promise<boolean> {
  try {
    const r = await fetch(`${API_URL}/health`, { cache: "no-store" });
    return r.ok;
  } catch {
    return false;
  }
}

/** Run the Live Analysis Agent and call onEvent for every streamed step / report / error. */
export async function analyze(
  restaurant: string,
  area: string,
  onEvent: (e: AgentEvent) => void,
  signal?: AbortSignal,
): Promise<void> {
  const res = await fetch(`${API_URL}/api/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ restaurant, area }),
    signal,
  });
  if (!res.ok || !res.body) throw new Error(`Backend error ${res.status}`);

  // Server-Sent Events: lines like `data: {...}` separated by blank lines.
  const reader = res.body.getReader();
  const decoder = new TextDecoder();
  let buffer = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buffer += decoder.decode(value, { stream: true });
    const chunks = buffer.split("\n\n");
    buffer = chunks.pop() ?? "";
    for (const chunk of chunks) {
      const line = chunk.trim();
      if (!line.startsWith("data:")) continue;
      try {
        onEvent(JSON.parse(line.slice(5).trim()) as AgentEvent);
      } catch (err) {
        console.error("Bad event", line, err);
      }
    }
  }
}
