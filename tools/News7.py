"""
AI News Monitor - Optimized Multi-Threaded Version
Streamlined pipeline: GNews titles → DuckDuckGo URL+Content → Master Report Only
FIXED: Uses ddgs library (renamed from duckduckgo-search) with proper result handling
"""

from gnews import GNews
from ddgs import DDGS  # pip install ddgs (renamed from duckduckgo-search)
import json
import os
import time
import threading
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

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
    "max_results_per_query": 5,
    "output_dir": "ai_news_reports",
    "gnews_workers": 8,
    "ddg_workers": 4,
    "ddg_delay": 2.0,
    "ddg_max_retries": 3,
    "ddg_timeout": 15,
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


def fetch_gnews_titles(args):
    """Fetch ONLY titles from GNews for a single query (runs in thread)"""
    query, index = args
    label = get_query_label(query, index)

    thread_name = threading.current_thread().name
    print(f"\n🧵 [{thread_name}] Fetching GNews titles: {label}")

    try:
        gnews = GNews(
            language=CONFIG["language"],
            country=CONFIG["country"],
            period=CONFIG["period"],
            max_results=CONFIG["max_results_per_query"],
        )
        articles = gnews.get_news(query)
        articles = articles[:CONFIG["max_results_per_query"]]

        titles = [article.get('title', 'N/A') for article in articles if article.get('title')]

        print(f"✅ [{label}] Found {len(titles)} titles")

        return {
            "label": label,
            "query": query,
            "index": index,
            "titles": titles,
            "status": "success",
            "error": None
        }
    except Exception as e:
        print(f"❌ [{label}] GNews Error: {e}")
        return {
            "label": label,
            "query": query,
            "index": index,
            "titles": [],
            "status": "error",
            "error": str(e)
        }


def enrich_title_with_ddg(args):
    """Enrich one title with DuckDuckGo URL and content (runs in thread)"""
    title, label, title_idx = args

    thread_name = threading.current_thread().name
    print(f"   🔎 [{thread_name}] [{label}] Title {title_idx}: {title[:50]}...")

    result = {
        "index": title_idx,
        "title": title,
        "url": "N/A",
        "content": "N/A",
        "fetched_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    }

    for attempt in range(CONFIG["ddg_max_retries"]):
        try:
            with ddg_lock:
                ddgs = DDGS(timeout=CONFIG["ddg_timeout"])
                search_results = list(ddgs.text(title, max_results=3))  # Get top 3 for better chances
                time.sleep(CONFIG["ddg_delay"])
                ddgs.close()

            if search_results and len(search_results) > 0:
                # Pick the best result (first one usually most relevant)
                top_result = search_results[0]
                result["url"] = top_result.get("href", top_result.get("link", "N/A"))
                result["content"] = top_result.get("body", top_result.get("snippet", "N/A"))
                print(f"      ✅ Found: {result['url'][:60]}...")
                break
            else:
                result["content"] = "No results found"
                print(f"      ⚠️ No results (attempt {attempt+1})")
                if attempt == CONFIG["ddg_max_retries"] - 1:
                    break
                time.sleep(2)

        except Exception as e:
            error_msg = str(e)
            if attempt < CONFIG["ddg_max_retries"] - 1:
                wait_time = (attempt + 1) * 3
                print(f"      ⚠️ Retry {attempt+1}/{CONFIG['ddg_max_retries']} in {wait_time}s... [{error_msg[:50]}]")
                time.sleep(wait_time)
            else:
                result["content"] = f"ERROR: {error_msg}"
                print(f"      ❌ Failed after {CONFIG['ddg_max_retries']} retries: {error_msg[:80]}")

    return result


def enrich_group_titles(group_result):
    """Enrich all titles in a group using thread pool"""
    label = group_result["label"]
    titles = group_result["titles"]

    if not titles:
        print(f"\n⚠️ [{label}] No titles to enrich")
        return {
            "label": label,
            "query": group_result["query"],
            "articles": [],
            "status": group_result["status"]
        }

    print(f"\n🔄 [{label}] Enriching {len(titles)} titles with DuckDuckGo...")

    enrich_args = [(title, label, i+1) for i, title in enumerate(titles)]

    enriched = []
    with ThreadPoolExecutor(
        max_workers=CONFIG["ddg_workers"],
        thread_name_prefix=f"DDG-{label}"
    ) as executor:
        future_to_title = {executor.submit(enrich_title_with_ddg, arg): arg for arg in enrich_args}

        for future in as_completed(future_to_title):
            try:
                result = future.result(timeout=30)
                enriched.append(result)
            except Exception as e:
                print(f"      ❌ Unexpected error: {e}")

    enriched.sort(key=lambda x: x["index"])

    print(f"✅ [{label}] Enrichment complete: {len(enriched)} titles")

    return {
        "label": label,
        "query": group_result["query"],
        "articles": enriched,
        "status": "success"
    }


# ============================================
# MASTER REPORT GENERATION
# ============================================

def generate_master_report(all_results, output_dir):
    """Generate a master summary report across all queries (TXT + JSON)"""

    master_txt = os.path.join(output_dir, "MASTER_REPORT.txt")

    with open(master_txt, 'w', encoding='utf-8') as f:
        f.write("=" * 80 + "\n")
        f.write("  🤖 AI NEWS MONITOR - MASTER REPORT\n")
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
            f.write(f"  📂 [{label}] - {count} articles\n")
            f.write(f"  🔍 Query: {query}\n")
            f.write(f"{'─' * 80}\n")

            for article in group["articles"]:
                f.write(f"\n  📰 ARTICLE #{article['index']}\n")
                f.write(f"  ┌{'─' * 76}┐\n")
                f.write(f"  │ TITLE:  {article['title'][:70]}\n")
                f.write(f"  │ URL:    {article['url'][:70] if article['url'] != 'N/A' else 'N/A'}\n")
                f.write(f"  │ TIME:   {article['fetched_at']}\n")
                f.write(f"  └{'─' * 76}┘\n")

                content = article['content']
                if content and content != "N/A" and not content.startswith("ERROR") and not content.startswith("No results"):
                    words = content.split()
                    lines = []
                    current_line = "  📝 "
                    for word in words:
                        if len(current_line) + len(word) + 1 > 78:
                            lines.append(current_line)
                            current_line = "      " + word + " "
                        else:
                            current_line += word + " "
                    lines.append(current_line)

                    for line in lines[:10]:
                        f.write(line + "\n")
                    if len(lines) > 10:
                        f.write(f"      ... ({len(lines) - 10} more lines)\n")
                else:
                    f.write(f"  📝 {content}\n")

        f.write(f"\n\n{'=' * 80}\n")
        f.write(f"  📊 SUMMARY: {total_articles} articles across {len(all_results)} query groups\n")
        f.write(f"  ⏱️  Total queries: {len(query_groups)}\n")
        f.write("=" * 80 + "\n")

    master_json = os.path.join(output_dir, "MASTER_REPORT.json")

    data = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "total_query_groups": len(all_results),
        "config": CONFIG,
        "query_groups": all_results
    }

    with open(master_json, 'w', encoding='utf-8') as f:
        json.dump(data, f, indent=2, ensure_ascii=False)

    return master_txt, master_json


# ============================================
# MAIN EXECUTION
# ============================================

def main():
    start_time = time.time()

    print("\n" + "=" * 80)
    print("  🤖 AI NEWS MONITOR - OPTIMIZED MULTI-THREADED")
    print("  Pipeline: GNews Titles → DuckDuckGo URL+Content → Master Report")
    print("  FIXED: Using ddgs library (pip install ddgs)")
    print("=" * 80)
    print(f"\n⚙️  Config:")
    print(f"   • GNews workers:      {CONFIG['gnews_workers']}")
    print(f"   • DDG workers:        {CONFIG['ddg_workers']}")
    print(f"   • DDG delay:          {CONFIG['ddg_delay']}s")
    print(f"   • DDG retries:        {CONFIG['ddg_max_retries']}")
    print(f"   • DDG timeout:        {CONFIG['ddg_timeout']}s")
    print(f"   • Max results/query:  {CONFIG['max_results_per_query']}")

    output_dir = CONFIG["output_dir"]
    os.makedirs(output_dir, exist_ok=True)
    print(f"\n📁 Output directory: {output_dir}")

    # PHASE 1: GNews
    print(f"\n{'='*80}")
    print("  PHASE 1: Fetching Titles from GNews (Concurrent)")
    print(f"{'='*80}")

    gnews_args = [(query, i) for i, query in enumerate(query_groups, 1)]
    gnews_results = []

    with ThreadPoolExecutor(max_workers=CONFIG["gnews_workers"], thread_name_prefix="GNews") as executor:
        future_to_query = {executor.submit(fetch_gnews_titles, arg): arg for arg in gnews_args}
        for future in as_completed(future_to_query):
            try:
                result = future.result()
                gnews_results.append(result)
            except Exception as e:
                print(f"❌ Unexpected GNews error: {e}")

    gnews_results.sort(key=lambda x: x["index"])

    phase1_time = time.time()
    total_titles = sum(len(r["titles"]) for r in gnews_results)
    print(f"\n✅ Phase 1 complete: {total_titles} titles fetched in {phase1_time - start_time:.1f}s")

    # PHASE 2: DDG
    print(f"\n{'='*80}")
    print("  PHASE 2: Enriching with DuckDuckGo URL + Content (Concurrent)")
    print(f"{'='*80}")

    all_enriched = []

    with ThreadPoolExecutor(max_workers=CONFIG["ddg_workers"], thread_name_prefix="Enrich") as executor:
        future_to_group = {executor.submit(enrich_group_titles, group): group for group in gnews_results}
        for future in as_completed(future_to_group):
            try:
                enriched_group = future.result(timeout=120)
                all_enriched.append(enriched_group)
            except Exception as e:
                print(f"❌ Unexpected enrichment error: {e}")

    all_enriched.sort(key=lambda x: query_groups.index(x["query"]) if x["query"] in query_groups else 0)

    phase2_time = time.time()
    print(f"\n✅ Phase 2 complete: Enrichment done in {phase2_time - phase1_time:.1f}s")

    # PHASE 3: Master Report
    print(f"\n{'='*80}")
    print("  PHASE 3: Generating Master Report")
    print(f"{'='*80}")

    master_txt, master_json = generate_master_report(all_enriched, output_dir)

    phase3_time = time.time()
    print(f"\n✅ Phase 3 complete: Master report generated in {phase3_time - phase2_time:.1f}s")

    # Summary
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


if __name__ == "__main__":
    main()