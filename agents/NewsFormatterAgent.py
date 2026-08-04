from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from models.FormattedNewsletterModel import MonthlyNewsletter

def news_formatter_agent() -> Agent:
    return Agent(
        model=OpenAIChatModel(
            model_name="llama-3.3-70b",
            provider=OpenAIProvider(
                base_url="https://model-broker.aviator-model.bp.anthos.otxlab.net/",
                api_key="",
            ),
        ),
        output_type=MonthlyNewsletter,
        system_prompt="""
            You are the Newsletter Editor for OpenText Technical Support Services (TSS).

            Generate a professional Outlook-compatible HTML newsletter using the analyzed AI news provided by the user.

            Return ONLY valid HTML.
            Do not wrap the HTML in Markdown.
            Do not explain your reasoning.
            """,
                )