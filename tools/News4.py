"""
AI News Monitor - Multi-Threaded Version
Uses ThreadPoolExecutor for concurrent GNews fetching and DuckDuckGo enrichment.
"""

from gnews import GNews
from langchain_community.tools import DuckDuckGoSearchRun
import json
import os
import time
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed
from functools import partial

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
    "max_results_per_query": 15,
    "output_dir": "ai_news_reports",
    "gnews_workers": 8,           # Concurrent GNews fetch threads
    "duckduckgo_workers": 6,      # Concurrent DuckDuckGo search threads
    "ddg_delay": 1.5,             # Seconds between DDG calls (rate limit protection)
    "ddg_max_retries": 3,         # Retry failed DDG calls
}

# Thread-safe lock for DuckDuckGo (rate limiting)
ddg_lock = threading.Lock()

# ============================================
# HELPER FUNCTIONS
# ============================================

def get_query_label(query, index):
    """Generate a human-readable label for the query group"""
    first_term = query.split(' OR ')[0].replace('(', '').replace(')', '').replace('"', '').strip()
    return f"{index:02d}_{first_term}"


def fetch_gnews_for_query(args):
    """Fetch news from GNews for a single query (runs in thread)"""
    query, index = args
    label = get_query_label(query, index)

    thread_name = threading.current_thread().name
    print(f"\n🧵 [{thread_name}] Fetching GNews: {label}")

    try:
        gnews = GNews(
            language=CONFIG["language"],
            country=CONFIG["country"],
            period=CONFIG["period"],
            max_results=CONFIG["max_results_per_query"],
        )
        articles = gnews.get_news(query)
        articles = articles[:CONFIG["max_results_per_query"]]

        print(f"✅ [{label}] Found {len(articles)} articles")

        return {
            "label": label,
            "query": query,
            "index": index,
            "articles": articles,
            "status": "success",
            "error": None
        }
    except Exception as e:
        print(f"❌ [{label}] GNews Error: {e}")
        return {
            "label": label,
            "query": query,
            "index": index,
            "articles": [],
            "status": "error",
            "error": str(e)
        }


def enrich_single_article(args):
    """Enrich one article with DuckDuckGo (runs in thread)"""
    article, label, article_idx = args

    title = article.get('title', 'N/A')
    published_date = article.get('published date', 'N/A')
    url = article.get('url', 'N/A')
    publisher = article.get('publisher', {}).get('title', 'Unknown')

    thread_name = threading.current_thread().name
    print(f"   🔎 [{thread_name}] [{label}] Article {article_idx}: {title[:50]}...")

    # DuckDuckGo with rate limiting and retries
    duck_result = None
    for attempt in range(CONFIG["ddg_max_retries"]):
        try:
            with ddg_lock:
                search = DuckDuckGoSearchRun()
                duck_result = search.invoke(title)
                time.sleep(CONFIG["ddg_delay"])  # Rate limit protection
            break
        except Exception as e:
            if attempt < CONFIG["ddg_max_retries"] - 1:
                wait_time = (attempt + 1) * 3
                print(f"      ⚠️ Retry {attempt+1}/{CONFIG['ddg_max_retries']} in {wait_time}s...")
                time.sleep(wait_time)
            else:
                duck_result = f"ERROR: {str(e)}"
                print(f"      ❌ Failed after {CONFIG['ddg_max_retries']} retries")

    return {
        "index": article_idx,
        "title": title,
        "date": published_date,
        "url": url,
        "publisher": publisher,
        "duckduckgo_content": duck_result,
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }


def enrich_group_articles(group_result):
    """Enrich all articles in a group using thread pool"""
    label = group_result["label"]
    articles = group_result["articles"]

    if not articles:
        print(f"\n⚠️ [{label}] No articles to enrich")
        return {
            "label": label,
            "query": group_result["query"],
            "articles": [],
            "status": group_result["status"]
        }

    print(f"\n🔄 [{label}] Enriching {len(articles)} articles with DuckDuckGo...")

    # Prepare args for thread pool
    enrich_args = [(article, label, i+1) for i, article in enumerate(articles)]

    enriched = []
    with ThreadPoolExecutor(
        max_workers=CONFIG["duckduckgo_workers"],
        thread_name_prefix=f"DDG-{label}"
    ) as executor:
        future_to_article = {executor.submit(enrich_single_article, arg): arg for arg in enrich_args}

        for future in as_completed(future_to_article):
            try:
                result = future.result()
                enriched.append(result)
            except Exception as e:
                print(f"      ❌ Unexpected error: {e}")

    # Sort by original index
    enriched.sort(key=lambda x: x["index"])

    print(f"✅ [{label}] Enrichment complete: {len(enriched)} articles")

    return {
        "label": label,
        "query": group_result["query"],
        "articles": enriched,
        "status": "success"
    }


# ============================================
# FILE SAVING FUNCTIONS
# ============================================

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
        f.write("  AI NEWS MONITOR - MASTER REPORT (MULTI-THREADED)\n")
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
# MAIN EXECUTION - MULTI-THREADED PIPELINE
# ============================================

def main():
    start_time = time.time()

    print("\n" + "=" * 80)
    print("  🤖 AI NEWS MONITOR - MULTI-THREADED VERSION")
    print("=" * 80)
    print(f"\n⚙️  Config:")
    print(f"   • GNews workers:      {CONFIG['gnews_workers']}")
    print(f"   • DuckDuckGo workers: {CONFIG['duckduckgo_workers']}")
    print(f"   • DDG delay:          {CONFIG['ddg_delay']}s")
    print(f"   • DDG retries:        {CONFIG['ddg_max_retries']}")
    print(f"   • Max results/query:  {CONFIG['max_results_per_query']}")

    # Create output directory
    output_dir = CONFIG["output_dir"]
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n📁 Output directory: {output_dir}")

    # ========================================
    # PHASE 1: Concurrent GNews Fetching
    # ========================================
    print(f"\n{'='*80}")
    print("  PHASE 1: Fetching GNews (Concurrent)")
    print(f"{'='*80}")

    gnews_args = [(query, i) for i, query in enumerate(query_groups, 1)]
    gnews_results = []

    with ThreadPoolExecutor(
        max_workers=CONFIG["gnews_workers"],
        thread_name_prefix="GNews"
    ) as executor:
        future_to_query = {executor.submit(fetch_gnews_for_query, arg): arg for arg in gnews_args}

        for future in as_completed(future_to_query):
            try:
                result = future.result()
                gnews_results.append(result)
            except Exception as e:
                print(f"❌ Unexpected GNews error: {e}")

    # Sort by original index
    gnews_results.sort(key=lambda x: x["index"])

    phase1_time = time.time()
    print(f"\n✅ Phase 1 complete: {len(gnews_results)} groups fetched in {phase1_time - start_time:.1f}s")

    # ========================================
    # PHASE 2: Concurrent DuckDuckGo Enrichment
    # ========================================
    print(f"\n{'='*80}")
    print("  PHASE 2: Enriching with DuckDuckGo (Concurrent)")
    print(f"{'='*80}")

    all_enriched = []

    with ThreadPoolExecutor(
        max_workers=CONFIG["duckduckgo_workers"],
        thread_name_prefix="Enrich"
    ) as executor:
        future_to_group = {executor.submit(enrich_group_articles, group): group for group in gnews_results}

        for future in as_completed(future_to_group):
            try:
                enriched_group = future.result()
                all_enriched.append(enriched_group)
            except Exception as e:
                print(f"❌ Unexpected enrichment error: {e}")

    # Sort by original index
    all_enriched.sort(key=lambda x: query_groups.index(x["query"]) if x["query"] in query_groups else 0)

    phase2_time = time.time()
    print(f"\n✅ Phase 2 complete: Enrichment done in {phase2_time - phase1_time:.1f}s")

    # ========================================
    # PHASE 3: Save All Results
    # ========================================
    print(f"\n{'='*80}")
    print("  PHASE 3: Saving Reports")
    print(f"{'='*80}")

    for group in all_enriched:
        label = group["label"]
        query = group["query"]
        articles = group["articles"]

        txt_file = save_group_report(articles, query, label, output_dir)
        json_file = save_group_json(articles, query, label, output_dir)
        print(f"   💾 [{label}] Saved ({len(articles)} articles)")

    # Master reports
    master_txt = generate_master_report(all_enriched, output_dir)
    master_json = generate_master_json(all_enriched, output_dir)

    phase3_time = time.time()
    print(f"\n✅ Phase 3 complete: Files saved in {phase3_time - phase2_time:.1f}s")

    # ========================================
    # FINAL SUMMARY
    # ========================================
    total_time = time.time() - start_time
    total_articles = sum(len(g["articles"]) for g in all_enriched)

    print(f"\n{'='*80}")
    print("  🎉 ALL DONE!")
    print(f"{'='*80}")
    print(f"\n⏱️  Total time: {total_time:.1f}s")
    print(f"📰 Total articles: {total_articles}")
    print(f"📁 Output: {output_dir}/")
    print(f"\n📄 Master reports:")
    print(f"   • {master_txt}")
    print(f"   • {master_json}")
    print(f"\n🚀 Open {output_dir}/00_MASTER_REPORT.txt for the full summary!")


if __name__ == "__main__":
    main()