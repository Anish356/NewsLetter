"""
Multi-Query AI News Monitor: GNews + DuckDuckGo Enrichment
Fetches news for multiple query groups, enriches with DuckDuckGo,
and saves results to organized text files.
"""

from gnews import GNews
from langchain_community.tools import DuckDuckGoSearchRun
import json
import os
from datetime import datetime

# ============================================
# QUERY GROUPS - AI News Monitoring Categories
# ============================================
query_groups = [
    '(OpenText AI OR Aviator OR Documentum OR "Enterprise Content Management" OR "Information Management")',
    '(OpenAI OR ChatGPT OR GPT-5 OR Anthropic OR Claude OR Gemini OR Mistral AI OR DeepSeek OR Grok OR xAI)',
    '("Agentic AI" OR "AI Agent" OR LangChain OR LangGraph OR LlamaIndex OR MCP OR CrewAI OR AutoGen OR Semantic Kernel)',
    '(RAG OR GraphRAG OR Qdrant OR Pinecone OR Milvus OR Chroma OR Weaviate OR pgvector OR "vector database")',
    '(vLLM OR Ollama OR Hugging Face OR Transformers OR MLflow OR Kubeflow OR TensorRT OR Triton OR Ray OR BentoML)',
    '("Enterprise AI" OR "AI Security" OR "AI Governance" OR "AI Compliance" OR "Customer Support AI" OR "Knowledge Management" OR "Intelligent Automation")',
    '("Azure OpenAI" OR "Amazon Bedrock" OR "Vertex AI" OR "Microsoft AI" OR "Google AI" OR "AWS AI" OR "IBM watsonx")',
    '("AI regulation" OR "AI Act" OR "AI policy" OR "AI ethics" OR "AI bias" OR "AI transparency" OR "AI accountability" OR "algorithmic accountability")',
    '("AI safety" OR "AI alignment" OR "AI risk" OR "existential risk" OR "AI red teaming" OR "AI evaluation" OR "frontier AI" OR "AI pause")',
    '("AI jobs" OR "AI workforce" OR "AI unemployment" OR "AI reskilling" OR "AI labor" OR "automation jobs" OR "AI hiring" OR "AI skills gap")',
    '("AI healthcare" OR "AI medicine" OR "AI drug discovery" OR "AI finance" OR "AI fraud detection" OR "AI climate" OR "AI sustainability" OR "AI energy")',
    '("AI cyberattack" OR deepfake OR "AI phishing" OR "AI malware" OR "AI defense" OR "adversarial AI" OR "AI security threat" OR "synthetic media")',
    '(NVIDIA OR "AI chip" OR "AI hardware" OR TPU OR "GPU shortage" OR "AI compute" OR "quantum computing" OR "edge AI" OR "AI data center")',
    '("AI copyright" OR "AI patent" OR "AI lawsuit" OR "training data legal" OR "AI intellectual property" OR "generative AI legal" OR "AI liability")',
    '("AI accessibility" OR "assistive technology" OR "AI disability" OR "inclusive AI" OR "AI for good" OR "AI humanitarian")',
    '("AI government" OR "AI defense" OR "AI military" OR "AI surveillance" OR "AI public sector" OR "AI election" OR "AI voting")',
]

# ============================================
# CONFIGURATION
# ============================================
CONFIG = {
    "language": "en",
    "country": "US",
    "period": "30d",
    "max_results_per_query": 5,  # Articles per query group
    "output_dir": "ai_news_reports",
    "delay_between_searches": 2,  # Seconds between DuckDuckGo calls (rate limit)
}

# ============================================
# HELPER FUNCTIONS
# ============================================

def sanitize_filename(query):
    """Create a safe filename from query string"""
    # Extract first keyword or use generic name
    clean = query.replace('(', '').replace(')', '').replace('"', '').replace(' OR ', '_')
    clean = clean.replace(' ', '_').replace('/', '_')
    # Take first 50 chars
    return clean[:50]

def get_query_label(query, index):
    """Generate a human-readable label for the query group"""
    # Extract first keyword as label
    first_term = query.split(' OR ')[0].replace('(', '').replace(')', '').replace('"', '').strip()
    return f"{index:02d}_{first_term}"

def fetch_news_for_query(query, gnews_client):
    """Fetch news articles for a single query"""
    print(f"\n{'='*70}")
    print(f"📰 QUERY: {query[:80]}...")
    print(f"{'='*70}")

    try:
        articles = gnews_client.get_news(query)
        print(f"✅ Found {len(articles)} articles")
        return articles[:CONFIG["max_results_per_query"]]
    except Exception as e:
        print(f"❌ GNews Error: {e}")
        return []

def enrich_with_duckduckgo(articles, search_tool):
    """Enrich each article title with DuckDuckGo search"""
    enriched = []

    for idx, article in enumerate(articles, 1):
        title = article.get('title', 'N/A')
        published_date = article.get('published date', 'N/A')
        url = article.get('url', 'N/A')
        publisher = article.get('publisher', {}).get('title', 'Unknown')

        print(f"\n   [{idx}/{len(articles)}] {title[:70]}...")
        print(f"      📅 {published_date} | 🏢 {publisher}")

        try:
            # Search DuckDuckGo with article title
            duck_result = search_tool.invoke(title)
            print(f"      ✅ DuckDuckGo enriched")

            enriched.append({
                "index": idx,
                "title": title,
                "date": published_date,
                "url": url,
                "publisher": publisher,
                "duckduckgo_content": duck_result,
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })
        except Exception as e:
            print(f"      ⚠️ DuckDuckGo failed: {e}")
            enriched.append({
                "index": idx,
                "title": title,
                "date": published_date,
                "url": url,
                "publisher": publisher,
                "duckduckgo_content": f"ERROR: {str(e)}",
                "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            })

    return enriched

def save_group_report(results, query, label, output_dir):
    """Save a single query group's results to text file"""
    filename = os.path.join(output_dir, f"{label}.txt")

    with open(filename, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write(f"  AI NEWS REPORT - {label}\n")
        f.write(f"  Query: {query}\n")
        f.write(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write("=" * 80 + "\n\n")

        for article in results:
            f.write("-" * 80 + "\n")
            f.write(f"ARTICLE #{article['index']}\n")
            f.write("-" * 80 + "\n")
            f.write(f"TITLE:      {article['title']}\n")
            f.write(f"DATE:       {article['date']}\n")
            f.write(f"PUBLISHER:  {article['publisher']}\n")
            f.write(f"URL:        {article['url']}\n")
            f.write(f"FETCHED AT: {article['fetched_at']}\n")
            f.write("\n--- DuckDuckGo Content ---\n")
            f.write(f"{article['duckduckgo_content']}\n")
            f.write("\n\n")

        f.write("=" * 80 + "\n")
        f.write(f"Total Articles: {len(results)}\n")
        f.write("=" * 80 + "\n")

    return filename

def save_group_json(results, query, label, output_dir):
    """Save a single query group's results to JSON file"""
    filename = os.path.join(output_dir, f"{label}.json")

    data = {
        "query": query,
        "label": label,
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_articles": len(results),
        "articles": results
    }

    with open(filename, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return filename

def generate_master_report(all_results, output_dir):
    """Generate a master summary report across all queries"""
    master_file = os.path.join(output_dir, "00_MASTER_REPORT.txt")

    with open(master_file, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("  AI NEWS MONITOR - MASTER REPORT\n")
        f.write(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
        f.write(f"  Total Query Groups: {len(all_results)}\n")
        f.write("=" * 80 + "\n\n")

        total_articles = 0
        for group in all_results:
            label = group["label"]
            query = group["query"]
            count = len(group["articles"])
            total_articles += count

            f.write(f"\n{'─' * 80}\n")
            f.write(f"  [{label}] - {count} articles\n")
            f.write(f"  Query: {query}\n")
            f.write(f"{'─' * 80}\n")

            for article in group["articles"]:
                f.write(f"\n  • {article['title']}\n")
                f.write(f"    📅 {article['date']} | 🏢 {article['publisher']}\n")
                f.write(f"    🔗 {article['url']}\n")
                # Truncate DuckDuckGo content for summary
                content = article['duckduckgo_content']
                if len(content) > 200:
                    content = content[:200] + "..."
                f.write(f"    📝 {content}\n")

        f.write(f"\n\n{'=' * 80}\n")
        f.write(f"  SUMMARY: {total_articles} articles across {len(all_results)} query groups\n")
        f.write("=" * 80 + "\n")

    return master_file

def generate_master_json(all_results, output_dir):
    """Generate a master JSON file with all results"""
    master_file = os.path.join(output_dir, "00_MASTER_REPORT.json")

    data = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_query_groups": len(all_results),
        "query_groups": all_results
    }

    with open(master_file, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return master_file

# ============================================
# MAIN EXECUTION
# ============================================

def main():
    print("\n" + "=" * 80)
    print("  🤖 AI NEWS MONITOR - Multi-Query Fetcher")
    print("=" * 80)

    # Create output directory
    output_dir = CONFIG["output_dir"]
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n📁 Output directory: {output_dir}")

    # Initialize GNews client
    gnews = GNews(
        language=CONFIG["language"],
        country=CONFIG["country"],
        period=CONFIG["period"],
        max_results=CONFIG["max_results_per_query"],
    )

    # Initialize DuckDuckGo search
    search = DuckDuckGoSearchRun()

    # Process all query groups
    all_results = []

    for i, query in enumerate(query_groups, 1):
        label = get_query_label(query, i)

        # Step 1: Fetch from GNews
        articles = fetch_news_for_query(query, gnews)

        if not articles:
            print(f"   ⚠️ No articles found for this query")
            all_results.append({
                "label": label,
                "query": query,
                "articles": []
            })
            continue

        # Step 2: Enrich with DuckDuckGo
        enriched = enrich_with_duckduckgo(articles, search)

        # Step 3: Save individual group files
        txt_file = save_group_report(enriched, query, label, output_dir)
        json_file = save_group_json(enriched, query, label, output_dir)

        print(f"\n   💾 Saved: {os.path.basename(txt_file)}")
        print(f"   💾 Saved: {os.path.basename(json_file)}")

        all_results.append({
            "label": label,
            "query": query,
            "articles": enriched
        })

    # Step 4: Generate master reports
    print(f"\n{'=' * 80}")
    print("  📊 Generating Master Reports...")
    print("=" * 80)

    master_txt = generate_master_report(all_results, output_dir)
    master_json = generate_master_json(all_results, output_dir)

    print(f"\n✅ MASTER TXT: {master_txt}")
    print(f"✅ MASTER JSON: {master_json}")

    # Final summary
    print(f"\n{'=' * 80}")
    print("  🎉 ALL DONE!")
    print("=" * 80)
    print(f"\n📁 Files saved in: {output_dir}/")
    print(f"📄 Individual reports: {len(query_groups)} query groups")
    print(f"📄 Master reports: 2 files (txt + json)")
    print(f"\n🚀 Open {output_dir}/00_MASTER_REPORT.txt for the full summary!")

if __name__ == "__main__":
    main()