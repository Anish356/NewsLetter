from langchain_community.tools import DuckDuckGoSearchResults
import json
import time

# ==========================================================
# Initialize Search Tool
# ==========================================================

search = DuckDuckGoSearchResults(
    output_format="list",
    max_results=5
)

# ==========================================================
# Search Queries
# ==========================================================

query_groups = [

    # OpenText
    '(OpenText OR Documentum OR Aviator)',
    '("OpenText Cloud" OR "Information Management" OR "Enterprise Content Management")',
    '("OpenText AI" OR "OpenText Titanium X" OR "OpenText partnership")',

    # Foundation Models
    '(OpenAI OR ChatGPT OR GPT-5 OR Sora)',
    '(Anthropic OR Claude)',
    '("Google Gemini" OR DeepMind)',
    '(Mistral OR DeepSeek OR Qwen OR Grok OR xAI)',
    '(Meta Llama OR Gemma OR Phi)',

    # Agentic AI
    '("Agentic AI" OR "AI Agent")',
    '(LangChain OR LangGraph OR MCP)',
    '(CrewAI OR AutoGen OR Semantic Kernel)',
    '("OpenAI Agents SDK" OR PydanticAI OR DSPy)',

    # RAG
    '(RAG OR GraphRAG OR LlamaIndex)',
    '(Qdrant OR Pinecone OR Weaviate)',
    '(Milvus OR Chroma OR pgvector OR FAISS)',

    # AI Infrastructure
    '(vLLM OR Ollama OR llama.cpp)',
    '(TensorRT OR Triton OR ONNX Runtime)',
    '(Kubeflow OR MLflow OR BentoML)',
    '(Ray OR Hugging Face OR Transformers)',

    # Enterprise AI
    '("Enterprise AI" OR "Enterprise Search" OR "Knowledge Management")',
    '("Customer Support AI" OR "Intelligent Automation" OR "AI Productivity")',
    '("AI Governance" OR "AI Compliance" OR "AI Security")',

    # Cloud Platforms
    '("Azure OpenAI" OR "Amazon Bedrock" OR "Vertex AI")',
    '("Microsoft AI" OR "Google AI" OR "AWS AI")',
    '("IBM watsonx" OR "Oracle AI" OR "SAP Joule" OR "Salesforce Einstein")',
    '("ServiceNow AI" OR "Amazon Q")',

    # AI Coding
    '("GitHub Copilot" OR Cursor OR Windsurf)',
    '("Amazon Q Developer" OR Devin AI OR Replit AI)',

    # Regulation
    '("AI regulation" OR "EU AI Act" OR "AI policy")',
    '("AI ethics" OR "AI transparency" OR "algorithmic accountability")',
    '("NIST AI" OR "ISO 42001")',

    # Safety
    '("AI safety" OR "AI alignment" OR "AI evaluation")',
    '("AI red teaming" OR "Frontier AI" OR "AI risk")',

    # Security
    '("AI cyberattack" OR "AI malware" OR "Prompt Injection")',
    '("Model Poisoning" OR Deepfake OR "AI phishing")',
    '("Adversarial AI" OR "Synthetic Media")',

    # Industry
    '("AI healthcare" OR "AI medicine" OR "Drug Discovery AI")',
    '("AI finance" OR "Fraud Detection AI")',
    '("AI sustainability" OR "AI energy" OR "AI climate")',

    # Hardware
    '(NVIDIA OR Blackwell OR TPU)',
    '("AI Hardware" OR "AI Compute" OR "AI Chip")',
    '("GPU Shortage" OR "AI Data Center" OR HBM)',
    '(AMD MI300 OR AMD MI350 OR Intel Gaudi)',

    # Legal
    '("AI copyright" OR "AI lawsuit" OR "AI patent")',
    '("Training Data" OR "Generative AI Legal" OR "AI Liability")',

    # Robotics
    '("Humanoid Robot" OR "Physical AI")',
    '("Tesla Optimus" OR "Figure AI" OR "Agility Robotics")',

    # Government
    '("AI government" OR "AI public sector")',
    '("AI defense" OR "AI military")',
    '("AI election" OR "AI surveillance")',

    # Search
    '(Perplexity OR Glean OR "Enterprise Search")',

    # Enterprise Trends
    '("Enterprise Automation" OR "Digital Transformation" OR "AI Workplace")',
]

# ==========================================================
# Search
# ==========================================================

all_articles = {}
failed_queries = []

for idx, query in enumerate(query_groups, start=1):

    print("=" * 100)
    print(f"[{idx}/{len(query_groups)}] Searching: {query}")

    try:
        results = search.invoke(query)

        if not results:
            print("No results.")
            continue

        for article in results:

            url = article.get("link")

            if not url:
                continue

            if url not in all_articles:

                all_articles[url] = {
                    "title": article.get("title", ""),
                    "link": url,
                    "snippet": article.get("snippet", ""),
                    "query": query
                }

                print("✓", article.get("title"))

        time.sleep(1)

    except Exception as e:
        print("Error:", e)
        failed_queries.append(query)

# ==========================================================
# Results
# ==========================================================

articles = list(all_articles.values())

print("\n" + "=" * 100)
print(f"Total Unique Articles : {len(articles)}")
print(f"Failed Queries        : {len(failed_queries)}")

# ==========================================================
# Save JSON
# ==========================================================

with open("duckduckgo_ai_news.json", "w", encoding="utf-8") as f:
    json.dump(articles, f, indent=4, ensure_ascii=False)

print("\nSaved to duckduckgo_ai_news.json")

# ==========================================================
# Preview
# ==========================================================

print("\nSample Results\n")

for i, article in enumerate(articles[:10], start=1):
    print("=" * 80)
    print(f"{i}. {article['title']}")
    print("URL      :", article["link"])
    print("Snippet  :", article["snippet"])
    print("Matched  :", article["query"])

# ==========================================================
# Failed Queries
# ==========================================================

if failed_queries:
    print("\nFailed Queries:")
    for q in failed_queries:
        print("-", q)