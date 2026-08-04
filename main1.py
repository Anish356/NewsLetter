import json
from pathlib import Path

# ==========================================================
# LangGraph Imports
# ==========================================================
from langgraph.graph import StateGraph, END
from langgraph.checkpoint.memory import MemorySaver
from typing import TypedDict, List, Dict, Any, Optional
import time

# ==========================================================
# Agents
# ==========================================================
from agents.NewsAnalysisAgent import news_analysis_agent
from agents.NewsFormatterAgent import news_formatter_agent
from agents.NewsHTMLFormatterAgent import newsletter_formatter_agent

# ==========================================================
# Prompts
# ==========================================================
from prompts.NewsAnalysisPrompt import news_analysis_prompt
from prompts.NewKeySectionFormatePrompt import news_formatter_prompt
#from prompts.HTML_Formate import newsletter_html_prompt
from prompts.HTML_Formate_TemplateB import newsletter_html_prompt

# Optional
# from tools.SendMail import send_mail

MASTER_REPORT = "ai_news_reports/MASTER_REPORT.json"
OUTPUT_HTML = "monthly_ai_newsletter.html"
CHECKPOINT_FILE = "newsletter_checkpoint.json"

# Number of articles analyzed in one LLM call
BATCH_SIZE = 8
MAX_LLM_RETRIES = 3


# ==========================================================
# LangGraph State
# ==========================================================

class NewsletterState(TypedDict):
    """State with checkpoint memory for resume capability"""
    phase: str
    articles: List[Dict[str, Any]]
    current_batch: int
    total_batches: int
    merged: Dict[str, Any]              # Aggregated NewsletterAnalysisModel results
    formatted_newsletter: Optional[Dict[str, Any]]  # MonthlyNewsletter as dict
    html_output: Optional[str]
    errors: List[str]
    status: str
    skipped_batches: List[int]


# ==========================================================
# Utilities
# ==========================================================

def load_articles(json_file: str):
    """Reads MASTER_REPORT.json and flattens all articles into one list."""
    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    articles = []
    for group in data.get("query_groups", []):
        articles.extend(group.get("articles", []))
    return articles


def chunk_data(items, size):
    """Split list into batches."""
    for i in range(0, len(items), size):
        yield items[i:i + size]


def deduplicate(news):
    """Remove duplicate articles based on title.
    Handles both Pydantic model instances and plain dicts."""
    seen = set()
    unique = []
    for article in news:
        if hasattr(article, 'title'):
            title = getattr(article, 'title', '') or ''
        elif isinstance(article, dict):
            title = str(article.get("title", ""))
        else:
            title = str(article)
        
        title = title.strip().lower()
        if not title or title in seen:
            continue
        seen.add(title)
        unique.append(article)
    return unique


def sanitize_content(text: str) -> str:
    """Sanitize potentially unsafe content before sending to LLM."""
    if not text or text == "N/A":
        return ""
    sanitized = text
    if len(sanitized) > 2000:
        sanitized = sanitized[:2000] + "... [truncated]"
    return sanitized


def sanitize_batch(batch: List[Dict]) -> List[Dict]:
    """Sanitize all articles in a batch."""
    sanitized = []
    for article in batch:
        clean_article = {
            "index": article.get("index", 0),
            "title": article.get("title", "N/A"),
            "url": article.get("url", "N/A"),
            "date": article.get("date", "N/A"),
            "publisher": article.get("publisher", "N/A"),
            "content": sanitize_content(article.get("content", "")),
            "fetched_at": article.get("fetched_at", "N/A")
        }
        sanitized.append(clean_article)
    return sanitized


def save_checkpoint(state: NewsletterState):
    """Save state to disk for resumability."""
    try:
        clean_state = clean_for_json(dict(state))
        with open(CHECKPOINT_FILE, 'w', encoding='utf-8') as f:
            json.dump(clean_state, f, indent=2)
        print(f"   💾 Checkpoint saved: phase={state['phase']}, batch={state['current_batch']}")
    except Exception as e:
        print(f"   ⚠️ Failed to save checkpoint: {e}")


def load_checkpoint() -> Optional[NewsletterState]:
    """Load state from disk if exists."""
    if Path(CHECKPOINT_FILE).exists():
        try:
            with open(CHECKPOINT_FILE, 'r', encoding='utf-8') as f:
                state = json.load(f)
            print(f"   📂 Checkpoint loaded: phase={state.get('phase', 'unknown')}, batch={state.get('current_batch', 0)}")
            return state
        except Exception as e:
            print(f"   ⚠️ Failed to load checkpoint: {e}")
    return None


def clean_for_json(obj):
    """Recursively clean object to make it JSON serializable.
    Handles Pydantic v1 (dict) and v2 (model_dump) models."""
    if hasattr(obj, 'model_dump'):      # Pydantic v2
        return clean_for_json(obj.model_dump())
    elif hasattr(obj, 'dict'):          # Pydantic v1
        return clean_for_json(obj.dict())
    elif isinstance(obj, dict):
        return {k: clean_for_json(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [clean_for_json(item) for item in obj]
    elif isinstance(obj, (str, int, float, bool, type(None))):
        return obj
    else:
        return str(obj)


# ==========================================================
# LangGraph Node Functions
# ==========================================================

def node_analyze_news(state: NewsletterState) -> NewsletterState:
    """Phase 1: Analyze news articles in batches with retry + safety handling.
    
    LLM Output Model: NewsletterAnalysisModel
        - global_ai_news: List[NewsItem]
        - opentext_news: List[NewsItem]
        - tss_relevant_news: List[NewsItem]
    """
    print("\n" + "=" * 80)
    print("  [LANGGRAPH NODE] PHASE 1: Analyzing News Articles")
    print("=" * 80)

    # Skip if already done
    if state.get("phase") in ["format", "html", "done"]:
        print("   ⏭️  Skipping analysis (already completed)")
        return state

    articles = state["articles"]
    total_batches = state["total_batches"]
    resume_batch = state.get("current_batch", 0)
    skipped_batches = state.get("skipped_batches", [])

    # Initialize merged structure matching NewsletterAnalysisModel
    if not state.get("merged"):
        state["merged"] = {
            "global_ai_news": [],
            "opentext_news": [],
            "tss_relevant_news": []
        }

    merged = state["merged"]
    analysis_agent = news_analysis_agent()
    batches = list(chunk_data(articles, BATCH_SIZE))

    for batch_number, batch in enumerate(batches[resume_batch:], start=resume_batch + 1):
        print(f"\nProcessing Batch {batch_number}/{total_batches}")

        if batch_number in skipped_batches:
            print(f"   ⏭️  Skipping previously failed batch {batch_number}")
            state["current_batch"] = batch_number
            save_checkpoint(state)
            continue

        clean_batch = sanitize_batch(batch)
        prompt = news_analysis_prompt(json.dumps(clean_batch, indent=2))

        batch_success = False
        for attempt in range(MAX_LLM_RETRIES):
            try:
                # Agent returns NewsletterAnalysisModel
                result = analysis_agent.run_sync(prompt).output

                if hasattr(result, 'global_ai_news') and result.global_ai_news:
                    merged["global_ai_news"].extend(result.global_ai_news)
                if hasattr(result, 'opentext_news') and result.opentext_news:
                    merged["opentext_news"].extend(result.opentext_news)
                if hasattr(result, 'tss_relevant_news') and result.tss_relevant_news:
                    merged["tss_relevant_news"].extend(result.tss_relevant_news)

                print(f"   ✅ Batch {batch_number} analyzed successfully")
                batch_success = True
                break

            except Exception as e:
                error_str = str(e)
                is_safety_error = any(kw in error_str.lower() for kw in [
                    "unsafe", "flagged", "content policy", "moderation",
                    "permissiondenied", "403", "blocked"
                ])

                if is_safety_error:
                    print(f"   🚫 Batch {batch_number} blocked by safety filter (attempt {attempt + 1})")
                    if attempt < MAX_LLM_RETRIES - 1:
                        print(f"   🔄 Retrying with heavier sanitization...")
                        for article in clean_batch:
                            article["content"] = ""
                            article["title"] = article["title"][:50] if article["title"] else "N/A"
                        prompt = news_analysis_prompt(json.dumps(clean_batch, indent=2))
                        time.sleep(2)
                    else:
                        print(f"   ❌ Batch {batch_number} skipped after {MAX_LLM_RETRIES} safety failures.")
                        state["errors"].append(f"Batch {batch_number} skipped (safety filter)")
                        skipped_batches.append(batch_number)
                        break
                else:
                    print(f"   ⚠️ Batch {batch_number} failed (attempt {attempt + 1}/{MAX_LLM_RETRIES}): {error_str[:100]}")
                    if attempt < MAX_LLM_RETRIES - 1:
                        print(f"   🔄 Retrying in 2s...")
                        time.sleep(2)
                    else:
                        print(f"   ❌ Batch {batch_number} failed after {MAX_LLM_RETRIES} retries. Skipping.")
                        state["errors"].append(f"Batch {batch_number}: {error_str[:200]}")
                        skipped_batches.append(batch_number)
                        break

        state["current_batch"] = batch_number
        state["merged"] = merged
        state["skipped_batches"] = skipped_batches
        save_checkpoint(state)

    print(f"\n✅ Phase 1 complete: All {total_batches} batches processed")
    print(f"   Skipped batches: {skipped_batches if skipped_batches else 'None'}")
    state["phase"] = "format"
    return state


def node_format_newsletter(state: NewsletterState) -> NewsletterState:
    """Phase 2: Format newsletter with deduplication and limits.
    
    LLM Output Model: MonthlyNewsletter
        - title, organization, month
        - executive_summary
        - total_articles
        - top_stories, opentext_news, internal_ai_highlights, global_ai_news, tss_use_cases
        - key_takeaways, tss_should_watch, bottom_line
    """
    print("\n" + "=" * 80)
    print("  [LANGGRAPH NODE] PHASE 2: Formatting Newsletter")
    print("=" * 80)

    if state.get("phase") in ["html", "done"]:
        print("   ⏭️  Skipping formatting (already completed)")
        return state

    merged = state["merged"]
    formatter_agent = news_formatter_agent()

    # Deduplicate
    print("\nRemoving duplicate news...")
    merged["global_ai_news"] = deduplicate(merged["global_ai_news"])
    merged["opentext_news"] = deduplicate(merged["opentext_news"])
    merged["tss_relevant_news"] = deduplicate(merged["tss_relevant_news"])
    print("global news",merged["global_ai_news"],"\nopentext news",merged["opentext_news"],"\ntss ne",merged["tss_relevant_news"])
    # Limit results before sending to formatter
    merged["global_ai_news"] = merged["global_ai_news"]#[:15]
    merged["opentext_news"] = merged["opentext_news"]#[:15]
    merged["tss_relevant_news"] = merged["tss_relevant_news"]#[:15]

    print(f"\nGlobal AI News     : {len(merged['global_ai_news'])}")
    print(f"OpenText News      : {len(merged['opentext_news'])}")
    print(f"TSS Relevant News  : {len(merged['tss_relevant_news'])}")

    # Retry loop for formatter
    for attempt in range(MAX_LLM_RETRIES):
        try:
            formatter_prompt = news_formatter_prompt(merged)
            # Agent returns MonthlyNewsletter Pydantic model
            formatted_result = formatter_agent.run_sync(formatter_prompt).output
            
            # Convert Pydantic model to dict for JSON-safe checkpoint storage
            if hasattr(formatted_result, 'model_dump'):
                state["formatted_newsletter"] = formatted_result.model_dump()
            elif hasattr(formatted_result, 'dict'):
                state["formatted_newsletter"] = formatted_result.dict()
            else:
                state["formatted_newsletter"] = dict(formatted_result)
                
            print(f"   ✅ Newsletter formatted successfully")
            break
            
        except Exception as e:
            error_str = str(e)
            is_safety_error = any(kw in error_str.lower() for kw in [
                "unsafe", "flagged", "content policy", "moderation",
                "permissiondenied", "403", "blocked"
            ])

            if is_safety_error:
                print(f"   🚫 Formatting blocked by safety filter")
                sanitized_merged = {
                    k: (v[:5] if isinstance(v, list) else v)
                    for k, v in merged.items()
                }
                formatter_prompt = news_formatter_prompt(sanitized_merged)
                time.sleep(2)
                continue

            print(f"   ⚠️ Formatting failed (attempt {attempt + 1}/{MAX_LLM_RETRIES}): {error_str[:100]}")
            if attempt < MAX_LLM_RETRIES - 1:
                print(f"   🔄 Retrying in 2s...")
                time.sleep(2)
            else:
                print(f"   ❌ Formatting failed after {MAX_LLM_RETRIES} retries.")
                state["errors"].append(f"Format: {error_str[:200]}")
                raise

    state["phase"] = "html"
    save_checkpoint(state)
    return state


def node_generate_html(state: NewsletterState) -> NewsletterState:
    """Phase 3: Generate HTML with retry logic.
    
    Receives MonthlyNewsletter as dict and converts to HTML.
    """
    print("\n" + "=" * 80)
    print("  [LANGGRAPH NODE] PHASE 3: Generating HTML")
    print("=" * 80)

    if state.get("phase") == "done":
        print("   ⏭️  Skipping HTML generation (already completed)")
        return state

    html_agent = newsletter_formatter_agent()
    formatted_newsletter = state["formatted_newsletter"]

    for attempt in range(MAX_LLM_RETRIES):
        try:
            html_prompt = newsletter_html_prompt(formatted_newsletter)
            html = html_agent.run_sync(html_prompt).output
            state["html_output"] = html
            print(f"   ✅ HTML generated successfully")
            break
        except Exception as e:
            error_str = str(e)
            is_safety_error = any(kw in error_str.lower() for kw in [
                "unsafe", "flagged", "content policy", "moderation",
                "permissiondenied", "403", "blocked"
            ])

            if is_safety_error:
                print(f"   🚫 HTML generation blocked by safety filter")
                time.sleep(2)
                continue

            print(f"   ⚠️ HTML generation failed (attempt {attempt + 1}/{MAX_LLM_RETRIES}): {error_str[:100]}")
            if attempt < MAX_LLM_RETRIES - 1:
                print(f"   🔄 Retrying in 2s...")
                time.sleep(2)
            else:
                print(f"   ❌ HTML generation failed after {MAX_LLM_RETRIES} retries.")
                state["errors"].append(f"HTML: {error_str[:200]}")
                raise

    Path(OUTPUT_HTML).write_text(html, encoding="utf-8")
    print(f"\n📄 HTML saved: {OUTPUT_HTML}")

    state["phase"] = "done"
    state["status"] = "completed"
    save_checkpoint(state)
    return state


# ==========================================================
# LangGraph Builder
# ==========================================================

def build_newsletter_graph():
    """Build LangGraph with checkpoint memory."""
    workflow = StateGraph(NewsletterState)

    workflow.add_node("analyze", node_analyze_news)
    workflow.add_node("format", node_format_newsletter)
    workflow.add_node("html", node_generate_html)

    workflow.set_entry_point("analyze")
    workflow.add_edge("analyze", "format")
    workflow.add_edge("format", "html")
    workflow.add_edge("html", END)

    memory = MemorySaver()
    app = workflow.compile(checkpointer=memory)
    return app


# ==========================================================
# Main
# ==========================================================

def main():
    print("=" * 80)
    print("  🤖 AI NEWSLETTER PIPELINE - LANGGRAPH CHECKPOINT")
    print("  Features: Resume from checkpoint + Auto-retry + Safety filter handling")
    print("=" * 80)

    # Load articles
    print("\nLoading AI News...")
    articles = load_articles(MASTER_REPORT)
    print(f"Total Articles : {len(articles)}")

    total_batches = (len(articles) + BATCH_SIZE - 1) // BATCH_SIZE
    print(f"Total Batches  : {total_batches}")

    # Try to load checkpoint
    checkpoint = load_checkpoint()

    if checkpoint:
        print(f"\n🔄 Resuming from previous run...")
        initial_state = checkpoint
        if not initial_state.get("articles"):
            initial_state["articles"] = articles
            initial_state["total_batches"] = total_batches
    else:
        print(f"\n🆕 Starting fresh run...")
        initial_state = {
            "phase": "analyze",
            "articles": articles,
            "current_batch": 0,
            "total_batches": total_batches,
            "merged": {},
            "formatted_newsletter": None,
            "html_output": None,
            "errors": [],
            "status": "running",
            "skipped_batches": []
        }

    # Build and run graph
    app = build_newsletter_graph()
    config = {"configurable": {"thread_id": "newsletter_pipeline"}}

    try:
        final_state = app.invoke(initial_state, config=config)

        print(f"\n{'='*80}")
        print("  🎉 ALL DONE!")
        print(f"{'='*80}")
        print(f"📄 Output: {OUTPUT_HTML}")

        if final_state.get("skipped_batches"):
            print(f"\n⏭️  Skipped batches: {final_state['skipped_batches']}")

        if final_state.get("errors"):
            print(f"\n⚠️  Warnings ({len(final_state['errors'])}):")
            for err in final_state["errors"]:
                print(f"   • {err}")

        # Optional Email
        # send_mail(
        #     subject="Monthly AI Newsletter",
        #     html_file=OUTPUT_HTML
        # )

    except Exception as e:
        print(f"\n❌ Pipeline failed: {e}")
        save_checkpoint(initial_state)
        raise


if __name__ == "__main__":
    main()