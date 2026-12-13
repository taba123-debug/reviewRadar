export type StepStatus = "running" | "done" | "failed";
export type Step = { id: string; label: string; status: StepStatus; detail?: string };

export type Quote = { text: string; source_url: string };
export type Issue = { theme: string; mentions: number; severity: string; quotes: Quote[] };
export type Love = { theme: string; mentions: number; quotes: Quote[] };
export type Action = { action: string; why: string; related_issue: string };
export type Source = { url: string; site: string; title: string; reviews_found: number };

export type Report = {
  restaurant: string;
  area: string;
  sentiment_score: number;
  sentiment_label: string;
  summary: string;
  reviews_analyzed: number;
  top_issues: Issue[];
  what_customers_love: Love[];
  suggested_actions: Action[];
  data_quality: { level: string; note: string };
  sources: Source[];
  is_sample?: boolean;
};

export type AgentEvent =
  | ({ type: "step" } & Step)
  | { type: "report"; report: Report }
  | { type: "error"; message: string };
