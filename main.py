import json
from pathlib import Path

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
from prompts.HTML_Formate import newsletter_html_prompt

# Optional
# from tools.SendMail import send_mail

MASTER_REPORT = "ai_news_reports/MASTER_REPORT.json"
OUTPUT_HTML = "monthly_ai_newsletter.html"

# Number of articles analyzed in one LLM call
BATCH_SIZE = 8


# ==========================================================
# Utilities
# ==========================================================

def load_articles(json_file: str):
    """
    Reads MASTER_REPORT.json and flattens all articles into one list.
    """

    with open(json_file, "r", encoding="utf-8") as f:
        data = json.load(f)

    articles = []

    for group in data.get("query_groups", []):
        articles.extend(group.get("articles", []))

    return articles


def chunk_data(items, size):
    """
    Split list into batches.
    """

    for i in range(0, len(items), size):
        yield items[i:i + size]


def deduplicate(news):
    """
    Remove duplicate articles based on title.
    """

    seen = set()
    unique = []

    for article in news:

        title = article.title.strip().lower()

        if title in seen:
            continue

        seen.add(title)
        unique.append(article)

    return unique


# ==========================================================
# Main
# ==========================================================

def main():

    print("=" * 80)
    print("Loading AI News")
    print("=" * 80)

    articles = load_articles(MASTER_REPORT)

    print(f"Total Articles : {len(articles)}")

    # ------------------------------------------------------
    # Create Agents
    # ------------------------------------------------------

    analysis_agent = news_analysis_agent()
    formatter_agent = news_formatter_agent()
    html_agent = newsletter_formatter_agent()

    # ------------------------------------------------------
    # Accumulator
    # ------------------------------------------------------

    merged = {
        "executive_summary": [],

        "global_ai_news": [],

        "opentext_news": [],

        "tss_relevant_news": [],

        "key_takeaways": [],

        "bottom_line": []
    }

    total_batches = (len(articles) + BATCH_SIZE - 1) // BATCH_SIZE

    print(f"\nTotal Batches : {total_batches}")

    # ------------------------------------------------------
    # Analyze News
    # ------------------------------------------------------

    for batch_number, batch in enumerate(
        chunk_data(articles, BATCH_SIZE),
        start=1
    ):

        print(f"\nProcessing Batch {batch_number}/{total_batches}")

        prompt = news_analysis_prompt(
            json.dumps(batch, indent=2)
        )

        result = analysis_agent.run_sync(prompt).output

        merged["executive_summary"].append(
            result.executive_summary
        )

        merged["global_ai_news"].extend(
            result.global_ai_news
        )

        merged["opentext_news"].extend(
            result.opentext_news
        )

        merged["tss_relevant_news"].extend(
            result.tss_relevant_news
        )

        merged["key_takeaways"].extend(
            result.key_takeaways
        )

        merged["bottom_line"].append(
            result.bottom_line
        )

    # ------------------------------------------------------
    # Remove Duplicates
    # ------------------------------------------------------

    print("\nRemoving duplicate news...")

    merged["global_ai_news"] = deduplicate(
        merged["global_ai_news"]
    )

    merged["opentext_news"] = deduplicate(
        merged["opentext_news"]
    )

    merged["tss_relevant_news"] = deduplicate(
        merged["tss_relevant_news"]
    )

    # ------------------------------------------------------
    # Limit results
    # ------------------------------------------------------

    merged["global_ai_news"] = merged["global_ai_news"][:15]
    merged["opentext_news"] = merged["opentext_news"][:15]
    merged["tss_relevant_news"] = merged["tss_relevant_news"][:15]

    print(f"\nGlobal News     : {len(merged['global_ai_news'])}")
    print(f"OpenText News   : {len(merged['opentext_news'])}")
    print(f"TSS News        : {len(merged['tss_relevant_news'])}")

    # ------------------------------------------------------
    # Newsletter Formatter
    # ------------------------------------------------------

    print("\nFormatting Newsletter...")

    formatter_prompt = news_formatter_prompt(merged)

    formatted_newsletter = formatter_agent.run_sync(
        formatter_prompt
    ).output

    # ------------------------------------------------------
    # HTML Generator
    # ------------------------------------------------------

    print("Generating HTML Newsletter...")

    html_prompt = newsletter_html_prompt(
        formatted_newsletter
    )

    html = html_agent.run_sync(
        html_prompt
    ).output

    # ------------------------------------------------------
    # Save HTML
    # ------------------------------------------------------

    Path(OUTPUT_HTML).write_text(
        html,
        encoding="utf-8"
    )

    print(f"\nHTML saved successfully")
    print(f"Location : {OUTPUT_HTML}")

    # ------------------------------------------------------
    # Optional Email
    # ------------------------------------------------------

    # send_mail(
    #     subject="Monthly AI Newsletter",
    #     html_file=OUTPUT_HTML
    # )

    print("\nPipeline completed successfully.")


if __name__ == "__main__":
    main()