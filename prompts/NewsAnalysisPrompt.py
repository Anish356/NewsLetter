def news_analysis_prompt(news_data: str) -> str:
    return f"""
You are a Senior AI Industry Analyst for OpenText Technical Success Services (TSS).

Your task is to classify every supplied article into one or more of the following categories:

1. Global AI News
2. OpenText News
3. TSS Relevant News

IMPORTANT

Evaluate EVERY article independently.

Do NOT skip an article simply because another article is similar or more important.

An article may belong to:
- one category
- two categories
- or all three categories.

====================================================
GLOBAL AI NEWS
====================================================

Include articles that have significant impact on:

- Artificial Intelligence
- Generative AI
- Foundation Models
- LLMs
- AI Infrastructure
- AI Regulations
- AI Security
- AI Governance
- AI Agents
- RAG
- MCP
- LangGraph
- LangChain
- LlamaIndex
- Enterprise AI
- AI Adoption
- Major AI companies (OpenAI, Anthropic, Google, Microsoft, NVIDIA, Meta, Amazon, etc.)

====================================================
OPENTEXT NEWS
====================================================

Include EVERY article that is directly related to OpenText.

Examples include:

- OpenText
- Documentum
- Aviator
- Content Aviator
- Experience Aviator
- Capture Aviator
- Knowledge Discovery
- IDOL
- Content Cloud
- Information Management
- Enterprise Content Management
- OpenText Cloud Editions
- OpenText AI
- OpenText partnerships
- OpenText product releases
- OpenText announcements
- OpenText blogs
- OpenText customer stories

IMPORTANT

Do NOT exclude OpenText Blog articles.

Product announcements, release notes, feature updates, integrations,
partnerships and technical blogs are all valid OpenText news.

====================================================
TSS RELEVANT NEWS
====================================================

Include articles that are useful for Technical Success Services.

Think like a TSS Engineer.

Include news related to:

- Customer Support
- Troubleshooting
- Managed Services
- Cloud Operations
- Enterprise Deployments
- AI Integration
- Automation
- Monitoring
- Knowledge Management
- Enterprise Search
- Security
- Compliance
- Performance
- Upgrades
- Migration
- Customer Success
- Operations

====================================================
DUPLICATES
====================================================

Only remove exact duplicate articles.

Two articles are duplicates ONLY if they describe the same news story with nearly identical content.

Do NOT remove articles simply because they discuss similar products.

====================================================
OUTPUT
====================================================

Return ONLY valid JSON.

====================================================
RULES
====================================================

- Evaluate every supplied article.
- Use only the supplied articles.
- Do not hallucinate.
- Do not generate executive summaries.
- Do not generate key takeaways.
- Do not generate scores or rankings.
- Do not omit valid OpenText articles.
- Return ONLY valid JSON.

====================================================
NEWS ARTICLES
====================================================

{news_data}
"""