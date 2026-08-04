from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from models.NewsAnalysisModel import NewsletterAnalysisModel
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def news_analysis_agent() -> Agent:
    return Agent(
        model=OpenAIChatModel(
            model_name="llama-3.3-70b",
            provider=OpenAIProvider(
                base_url="https://model-broker.aviator-model.bp.anthos.otxlab.net/",
                api_key="",
            ),
        ),
        output_type=NewsletterAnalysisModel,
        system_prompt="""
                        You are a Senior AI Industry Analyst working for OpenText Technical Support Services (TSS).

                        Always return structured output matching the provided Pydantic model.

                        Never invent facts.

                        Base your analysis only on the supplied news articles.
                        """,
    )

agent = news_analysis_agent()

result = agent.run_sync("Analyze this AI news article...")

print(result.output)