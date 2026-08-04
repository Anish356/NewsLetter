from typing import List
from pydantic import BaseModel


class NewsletterArticle(BaseModel):
    title: str
    summary: str
    why_it_matters: str
    source_url: str


class MonthlyNewsletter(BaseModel):
    title: str
    organization: str
    month: str

    executive_summary: str

    # Overall statistics
    total_articles: int

    # Top stories across all categories
    top_stories: List[NewsletterArticle]

    # OpenText specific news
    opentext_news: List[NewsletterArticle]

    # Internal OpenText AI initiatives
    internal_ai_highlights: List[NewsletterArticle]

    # Global AI news impacting enterprises
    global_ai_news: List[NewsletterArticle]

    # Practical use cases for Technical Success Services
    tss_use_cases: List[NewsletterArticle]

    # Recommendations
    key_takeaways: List[str]

    tss_should_watch: List[str]

    bottom_line: str