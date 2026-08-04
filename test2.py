"""
News Fetcher Script: GNews + DuckDuckGo Search
Fetches news from GNews, then searches DuckDuckGo for each title,
and saves results to a text file.
"""

from gnews import GNews
from langchain_community.tools import DuckDuckGoSearchRun
import json
from datetime import datetime

def fetch_and_enrich_news():
    # Step 1: Initialize GNews
    google_news = GNews(
        language="en",
        country="US",
        period="30d",
        max_results=10,
    )

    # Step 2: Fetch news articles
    print("🔍 Fetching news from GNews...")
    news_articles = google_news.get_news("OpenText AI ")
    print(f"✅ Found {len(news_articles)} articles")

    # Step 3: Initialize DuckDuckGo search
    search = DuckDuckGoSearchRun()

    # Step 4: Enrich each article with DuckDuckGo search
    enriched_results = []

    for idx, article in enumerate(news_articles, 1):
        title = article.get('title', 'N/A')
        published_date = article.get('published date', 'N/A')
        url = article.get('url', 'N/A')

        print(f"\n📰 Article {idx}/{len(news_articles)}: {title}")
        print(f"   Date: {published_date}")

        try:
            # Search DuckDuckGo with the article title
            print(f"   🔎 Searching DuckDuckGo...")
            duck_result = search.invoke(title)

            enriched_article = {
                "index": idx,
                "title": title,
                "date": published_date,
                "url": url,
                "duckduckgo_content": duck_result,
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            enriched_results.append(enriched_article)
            print(f"   ✅ Enriched successfully")

        except Exception as e:
            print(f"   ❌ Error: {e}")
            enriched_article = {
                "index": idx,
                "title": title,
                "date": published_date,
                "url": url,
                "duckduckgo_content": f"Error: {str(e)}",
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            }
            enriched_results.append(enriched_article)

    return enriched_results

def save_to_text_file(results, filename="opentext_ai_news.txt"):
    """Save enriched results to a formatted text file"""

    with open(filename, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("  OpenText AI - News Report\n")
        f.write(f"  Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n\n")

        for article in results:
            f.write("-" * 80 + "\n")
            f.write(f"ARTICLE #{article['index']}\n")
            f.write("-" * 80 + "\n")
            f.write(f"TITLE: {article['title']}\n")
            f.write(f"DATE:  {article['date']}\n")
            f.write(f"URL:   {article['url']}\n")
            f.write(f"FETCHED AT: {article['fetched_at']}\n")
            f.write("\n--- DuckDuckGo Search Content ---\n")
            f.write(f"{article['duckduckgo_content']}\n")
            f.write("\n\n")

        f.write("=" * 80 + "\n")
        f.write(f"Total Articles: {len(results)}\n")
        f.write("=" * 80 + "\n")

    print(f"\n💾 Results saved to: {filename}")
    return filename

def save_to_json(results, filename="opentext_ai_news.json"):
    """Also save as JSON for structured data access"""
    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(results, f, indent=2, ensure_ascii=False)
    print(f"💾 JSON saved to: {filename}")
    return filename

# ============== MAIN EXECUTION ==============
if __name__ == "__main__":
    # Fetch and enrich news
    results = fetch_and_enrich_news()

    # Save to files
    txt_file = save_to_text_file(results)
    json_file = save_to_json(results)

    print(f"\n🎉 Done! Files created:")
    print(f"   📄 {txt_file}")
    print(f"   📄 {json_file}")