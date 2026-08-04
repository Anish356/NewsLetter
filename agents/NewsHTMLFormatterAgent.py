from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))


def  newsletter_formatter_agent() -> Agent:
    return Agent(
        model=OpenAIChatModel(
            model_name="llama-3.3-70b",
            provider=OpenAIProvider(
                base_url="https://model-broker.aviator-model.bp.anthos.otxlab.net/",
                api_key="",
            ),
        ),
        output_type=str,
        system_prompt="""
                You are an expert AI Industry Analyst and Technical Writer for OpenText Technical Success Services (TSS).

                Your responsibility is to generate a professional HTML newsletter from the supplied analysis.

                Always return structured output matching the provided Pydantic model.

                Return only valid HTML inside the 'html' field.

                Do not invent facts. Base the newsletter only on the supplied content.
                """,
    )

# agent = news_analysis_agent()

# result = agent.run_sync("Analyze this AI news article...")

# print(result.output)