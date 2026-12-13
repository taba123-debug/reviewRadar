"""Data shapes. These pydantic models are also sent to Gemini as the JSON schema it must follow."""
from pydantic import BaseModel, Field


class AnalyzeRequest(BaseModel):
    restaurant: str = Field(min_length=2, max_length=80)
    area: str = Field(default="", max_length=60)


# ---- Gemini call 1: pick pages ----
class PickedPages(BaseModel):
    urls: list[str] = Field(description="Up to 6 URLs, best first, that contain customer reviews or opinions about THIS restaurant in Lahore")


# ---- Gemini call 2: analysis report ----
class Quote(BaseModel):
    text: str = Field(description="Exact words copied from the page, max 200 characters")
    source_url: str = Field(description="URL of the page the quote was copied from")


class Issue(BaseModel):
    theme: str = Field(description="Short complaint theme, e.g. 'Slow delivery'")
    mentions: int = Field(description="How many separate reviews mention it")
    severity: str = Field(description="high, medium or low")
    quotes: list[Quote]


class Love(BaseModel):
    theme: str = Field(description="Short praise theme, e.g. 'Juicy smash burgers'")
    mentions: int
    quotes: list[Quote]


class Action(BaseModel):
    action: str = Field(description="One concrete thing the owner can do this week")
    why: str
    related_issue: str


class Review(BaseModel):
    text: str
    source_url: str
    rating: str = Field(description="Rating as shown on the page (e.g. '4/5'), or empty string")
    review_date: str = Field(description="Date as shown on the page, or empty string")
    theme: str
    sentiment: str = Field(description="positive, neutral or negative")


class DataQuality(BaseModel):
    level: str = Field(description="good, limited or poor")
    note: str


class Report(BaseModel):
    restaurant: str
    area: str
    sentiment_score: int = Field(description="0-100, 50 = mixed")
    sentiment_label: str = Field(description="positive, mixed or negative")
    summary: str = Field(description="2 sentences for a busy owner")
    reviews_analyzed: int
    top_issues: list[Issue] = Field(description="Up to 3, most important first")
    what_customers_love: list[Love] = Field(description="Up to 3")
    suggested_actions: list[Action] = Field(description="Up to 4")
    reviews: list[Review] = Field(description="Every individual review found, max 40")
    data_quality: DataQuality
