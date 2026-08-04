from datetime import datetime, timedelta
import requests


def fetch_all_ai_news(
    api_key: str,
    days: int = 30,
    max_pages: int = 5,
    page_size: int = 100,
):
    """
    Fetch AI-related news from NewsAPI covering OpenText TSS interests
    AND global AI developments impacting any company or people.

    Args:
        api_key: NewsAPI key
        days: Number of days to look back
        max_pages: Maximum pages to fetch
        page_size: Articles per page (max 100)

    Returns:
        List of cleaned news articles.
    """

    today = datetime.utcnow().date()
    from_date = today - timedelta(days=days)

    url = "https://newsapi.org/v2/everything"

    # Each query group fetches a different slice of AI news
    # We rotate through them to get diverse coverage
    query_groups = [
        # Group 1: OpenText & Enterprise Content
        '(OpenText OR Aviator OR Documentum OR "Enterprise Content Management" OR "Information Management")',

        # Group 2: LLMs & Foundation Models
        '(OpenAI OR ChatGPT OR GPT-5 OR Anthropic OR Claude OR Gemini OR Mistral AI OR DeepSeek OR Grok OR xAI)',

        # Group 3: AI Agents, Frameworks & Orchestration
        '("Agentic AI" OR "AI Agent" OR LangChain OR LangGraph OR LlamaIndex OR MCP OR CrewAI OR AutoGen OR Semantic Kernel)',

        # Group 4: RAG & Vector Databases
        '(RAG OR GraphRAG OR Qdrant OR Pinecone OR Milvus OR Chroma OR Weaviate OR pgvector OR "vector database")',

        # Group 5: AI Infrastructure & MLOps
        '(vLLM OR Ollama OR Hugging Face OR Transformers OR MLflow OR Kubeflow OR TensorRT OR Triton OR Ray OR BentoML)',

        # Group 6: Enterprise AI, Security & Governance
        '("Enterprise AI" OR "AI Security" OR "AI Governance" OR "AI Compliance" OR "Customer Support AI" OR "Knowledge Management" OR "Intelligent Automation")',

        # Group 7: Cloud AI & Platforms
        '("Azure OpenAI" OR "Amazon Bedrock" OR "Vertex AI" OR "Microsoft AI" OR "Google AI" OR "AWS AI" OR "IBM watsonx")',

        # Group 8: AI Regulation, Policy & Ethics (Global Impact)
        '("AI regulation" OR "AI Act" OR "AI policy" OR "AI ethics" OR "AI bias" OR "AI transparency" OR "AI accountability" OR "algorithmic accountability")',

        # Group 9: AI Safety, Alignment & Risk (Global Impact)
        '("AI safety" OR "AI alignment" OR "AI risk" OR "existential risk" OR "AI red teaming" OR "AI evaluation" OR "frontier AI" OR "AI pause")',

        # Group 10: AI Workforce & Labor Impact (Global Impact)
        '("AI jobs" OR "AI workforce" OR "AI unemployment" OR "AI reskilling" OR "AI labor" OR "automation jobs" OR "AI hiring" OR "AI skills gap")',

        # Group 11: AI in Critical Sectors (Global Impact)
        '("AI healthcare" OR "AI medicine" OR "AI drug discovery" OR "AI finance" OR "AI fraud detection" OR "AI climate" OR "AI sustainability" OR "AI energy")',

        # Group 12: AI Cybersecurity Threats & Defense (Global Impact)
        '("AI cyberattack" OR "deepfake" OR "AI phishing" OR "AI malware" OR "AI defense" OR "adversarial AI" OR "AI security threat" OR "synthetic media")',

        # Group 13: AI Hardware & Compute (Global Impact)
        '(NVIDIA OR "AI chip" OR "AI hardware" OR "TPU" OR "GPU shortage" OR "AI compute" OR "quantum computing" OR "edge AI" OR "AI data center")',

        # Group 14: AI Intellectual Property & Legal (Global Impact)
        '("AI copyright" OR "AI patent" OR "AI lawsuit" OR "training data legal" OR "AI intellectual property" OR "generative AI legal" OR "AI liability")',

        # Group 15: AI Accessibility & Inclusion (Global Impact)
        '("AI accessibility" OR "assistive technology" OR "AI disability" OR "inclusive AI" OR "AI for good" OR "AI humanitarian")',

        # Group 16: AI in Public Sector & Defense (Global Impact)
        '("AI government" OR "AI defense" OR "AI military" OR "AI surveillance" OR "AI public sector" OR "AI election" OR "AI voting")',
    ]

    all_articles = []
    seen_urls = set()

    # Fetch each query group to get diverse coverage
    for group_idx, query in enumerate(query_groups, 1):
        print(f"\n--- Fetching Query Group {group_idx}/{len(query_groups)} ---")
        print(f"Query: {query[:80]}...")

        for page in range(1, max_pages + 1):
            params = {
                "q": query,
                "language": "en",
                "sortBy": "publishedAt",
                "from": from_date.isoformat(),
                "to": today.isoformat(),
                "pageSize": page_size,
                "page": page,
                "apiKey": api_key,
            }

            try:
                response = requests.get(url, params=params, timeout=30)
                response.raise_for_status()
                data = response.json()
            except Exception as e:
                print(f"  Error on page {page}: {e}")
                break

            if data.get("status") != "ok":
                print(f"  API error: {data.get('message', 'Unknown')}")
                break

            page_articles = data.get("articles", [])

            if not page_articles:
                break

            new_count = 0
            for article in page_articles:
                article_url = article.get("url")

                if not article_url or article_url in seen_urls:
                    continue

                title = article.get("title")

                if not title or title == "[Removed]" or title.lower().startswith("removed"):
                    continue

                # Skip low-quality sources (optional filtering)
                source_name = article.get("source", {}).get("name", "Unknown")
                if source_name.lower() in ["youtube", "reddit", "twitter", "x"]:
                    continue

                seen_urls.add(article_url)
                new_count += 1

                all_articles.append(
                    {
                        "title": title,
                        "description": article.get("description"),
                        "content": article.get("content"),
                        "publishedAt": article.get("publishedAt"),
                        "source": source_name,
                        "url": article_url,
                        "query_group": group_idx,
                    }
                )

            print(f"  Page {page}: {len(page_articles)} fetched, {new_count} new unique")

            if len(page_articles) < page_size:
                break

    # Sort by published date (newest first)
    all_articles.sort(
        key=lambda x: x.get("publishedAt") or "",
        reverse=True,
    )

    print(f"\n{'='*50}")
    print(f"Total unique articles fetched: {len(all_articles)}")
    print(f"{'='*50}")

    # Show distribution by query group
    group_counts = {}
    for art in all_articles:
        g = art.get("query_group", 0)
        group_counts[g] = group_counts.get(g, 0) + 1

    print("\nArticles by query group:")
    for g, count in sorted(group_counts.items()):
        print(f"  Group {g}: {count} articles")

    return all_articles


# Example usage
if __name__ == "__main__":
    articles = fetch_all_ai_news(
        api_key='c0948fc561964885b5ad1b473dc0228a',
        days=7,
        max_pages=2,
        page_size=100,
    )
    print(f"\nFirst article: {articles[0]['title'] if articles else 'None'}")