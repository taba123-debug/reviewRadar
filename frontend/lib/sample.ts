import type { Report } from "./types";

// A clearly-labelled SAMPLE report for a fictional restaurant.
// Shown only when the visitor clicks "See a sample report" (e.g. if the free AI quota is busy).
export const SAMPLE_REPORT: Report = {
  is_sample: true,
  restaurant: "Sample Burger Co. (fictional)",
  area: "Gulberg",
  sentiment_score: 62,
  sentiment_label: "mixed",
  summary:
    "Customers love the burgers and portion sizes, but delivery times and cold fries keep coming up. Fixing delivery packaging is the quickest win.",
  reviews_analyzed: 27,
  top_issues: [
    { theme: "Late delivery", mentions: 9, severity: "high",
      quotes: [{ text: "Ordered at 8, food came at 9:15. Rider kept saying 5 minutes.", source_url: "https://example.com/sample-1" }] },
    { theme: "Cold fries", mentions: 6, severity: "medium",
      quotes: [{ text: "Burger was great but the fries were soggy and cold.", source_url: "https://example.com/sample-2" }] },
    { theme: "Slow service at peak hours", mentions: 4, severity: "low",
      quotes: [{ text: "Friday night we waited 25 minutes just to order.", source_url: "https://example.com/sample-3" }] },
  ],
  what_customers_love: [
    { theme: "Juicy smash burgers", mentions: 14,
      quotes: [{ text: "Best smash burger in Gulberg, hands down.", source_url: "https://example.com/sample-1" }] },
    { theme: "Value for money", mentions: 7, quotes: [] },
  ],
  suggested_actions: [
    { action: "Pack fries in vented boxes and seal delivery bags", why: "6 reviews mention cold or soggy fries", related_issue: "Cold fries" },
    { action: "Show a realistic delivery time on Foodpanda during 8 to 10 PM", why: "9 reviews complain about late delivery", related_issue: "Late delivery" },
    { action: "Add one extra cashier on Friday and Saturday nights", why: "Peak-hour waits are mentioned 4 times", related_issue: "Slow service at peak hours" },
  ],
  data_quality: { level: "good", note: "Sample data for illustration only." },
  sources: [],
};
