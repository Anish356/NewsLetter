from typing import List
from pydantic import BaseModel


#Classification 
class NewsItem(BaseModel):
    title: str
    summary: str
    published_date: str
    source: str
    source_url: str


class NewsletterAnalysisModel(BaseModel):
    global_ai_news: List[NewsItem]
    opentext_news: List[NewsItem]
    tss_relevant_news: List[NewsItem]