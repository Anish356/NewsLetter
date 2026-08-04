from pygooglenews import GoogleNews

gn = GoogleNews(lang="en", country="US")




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

result = gn.search(
    "OpenText AI",
    when="30d"
)
#print(result)
for article in result["entries"]:
    print(article["title"])
    print(article["link"])
    print(article["published"])
    print(article["source"]["title"])
    print("-" * 80)
