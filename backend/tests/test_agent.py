"""Offline test: fake Olostep + fake Gemini, no keys or credits needed.  Run:  pytest -q"""
import json

import pytest
from fastapi.testclient import TestClient

from app import config, gemini, olostep
from app.main import app

PAGE_A = "Great place. Review by Ali: The smash burger was juicy and fresh but delivery took 70 minutes and fries were cold."
PAGE_B = "Blog comment: Staff were rude when I asked for the bill. Another: Loved the brownie shake, will come again."


@pytest.fixture(autouse=True)
def fakes(monkeypatch):
    monkeypatch.setattr(config, "RR_CACHE", False)
    monkeypatch.setattr(config, "GEMINI_API_KEY", "test")

    async def search(q, limit=5):
        return [
            {"url": "https://foodpanda.pk/a", "title": "Test Grill Lahore reviews", "description": "reviews"},
            {"url": "https://lahorefoodblog.pk/b", "title": "Test Grill thread", "description": "opinions"},
            {"url": "https://other.com/x", "title": "Unrelated", "description": "nothing"},
        ]

    async def scrape(url):
        return {"url": url, "title": url, "content": (PAGE_A if "foodpanda" in url else PAGE_B) * 5}

    monkeypatch.setattr(olostep, "search", search)
    monkeypatch.setattr(olostep, "scrape", scrape)

    class Resp:
        def __init__(self, text):
            self.text, self.candidates = text, []

    class Models:
        async def generate_content(self, model, contents, config):
            if "Choose up to" in contents:
                return Resp(json.dumps({"urls": ["https://foodpanda.pk/a", "https://lahorefoodblog.pk/b"]}))
            q = lambda t, u: {"text": t, "source_url": u}
            return Resp(json.dumps({
                "restaurant": "Test Grill", "area": "Gulberg", "sentiment_score": 55, "sentiment_label": "mixed",
                "summary": "Food is liked, delivery and staff need work.", "reviews_analyzed": 4,
                "top_issues": [
                    {"theme": "Slow delivery", "mentions": 1, "severity": "high",
                     "quotes": [q("delivery took 70 minutes and fries were cold", "https://foodpanda.pk/a"),
                                q("this quote was invented by the model", "https://foodpanda.pk/a")]},
                    {"theme": "Rude staff", "mentions": 1, "severity": "medium",
                     "quotes": [q("Staff were rude when I asked for the bill", "https://lahorefoodblog.pk/b")]},
                ],
                "what_customers_love": [{"theme": "Burgers", "mentions": 1,
                                         "quotes": [q("The smash burger was juicy and fresh", "https://foodpanda.pk/a")]}],
                "suggested_actions": [{"action": "Use insulated bags", "why": "cold fries", "related_issue": "Slow delivery"}],
                "reviews": [{"text": "Loved the brownie shake, will come again.", "source_url": "https://lahorefoodblog.pk/b",
                             "rating": "", "review_date": "", "theme": "Desserts", "sentiment": "positive"}],
                "data_quality": {"level": "limited", "note": "Few reviews"},
            }))

    class Client:
        class aio:
            models = Models()

    monkeypatch.setattr(gemini, "_client", Client())


def run(body):
    with TestClient(app) as c:
        with c.stream("POST", "/api/analyze", json=body) as r:
            assert r.status_code == 200
            return [json.loads(line[6:]) for line in r.iter_lines() if line.startswith("data: ")]


def test_full_run_streams_steps_and_verified_report():
    events = run({"restaurant": "Test Grill", "area": "Gulberg"})
    steps = [e for e in events if e["type"] == "step"]
    assert {s["id"] for s in steps} >= {"search", "pick", "read-0", "read-1", "analyze", "verify"}
    report = events[-1]
    assert report["type"] == "report"
    r = report["report"]
    issue_quotes = [q["text"] for i in r["top_issues"] for q in i["quotes"]]
    assert "this quote was invented by the model" not in issue_quotes  # hallucination removed
    assert "delivery took 70 minutes and fries were cold" in issue_quotes
    assert {s["site"] for s in r["sources"]} == {"foodpanda.pk", "lahorefoodblog.pk"}


def test_search_failure_gives_friendly_error(monkeypatch):
    async def broken(q, limit=5):
        raise olostep.OlostepError("HTTP 401")
    monkeypatch.setattr(olostep, "search", broken)
    events = run({"restaurant": "Test Grill", "area": ""})
    assert events[-1]["type"] == "error"


def test_health():
    with TestClient(app) as c:
        assert c.get("/health").json()["ok"] is True
