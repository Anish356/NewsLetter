from pygooglenews import GoogleNews

gn = GoogleNews(lang="en", country="US")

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

all_articles = []
seen_links = set()

for query in query_groups:
    print(f"Searching: {query}")

    try:
        result = gn.search(query, when="30d")

        for article in result.get("entries", []):
            link = article.get("link")

            # Skip duplicates
            if link in seen_links:
                continue

            seen_links.add(link)

            all_articles.append({
                "query": query,
                "title": article.get("title"),
                "link": link,
                "published": article.get("published"),
                "source": article.get("source", {}).get("title"),
                "summary": article.get("summary"),
            })

    except Exception as e:
        print(f"Error for query: {query}")
        print(e)

print(f"\nTotal unique articles: {len(all_articles)}")

# Example
for article in all_articles[:5]:
    print(article)