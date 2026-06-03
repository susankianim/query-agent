import os
from dataclasses import dataclass
from dotenv import load_dotenv


@dataclass
class Settings:
    llm_api_key: str
    llm_base_url: str
    llm_model: str
    fuseki_query_endpoint: str


def load_settings() -> Settings:
    load_dotenv()

    settings = Settings(
        llm_api_key=os.getenv("LLM_API_KEY", ""),
        llm_base_url=os.getenv("LLM_BASE_URL", ""),
        llm_model=os.getenv("LLM_MODEL", ""),
        fuseki_query_endpoint=os.getenv("FUSEKI_QUERY_ENDPOINT", ""),
    )

    missing = [
        name
        for name, value in {
            "LLM_API_KEY": settings.llm_api_key,
            "LLM_BASE_URL": settings.llm_base_url,
            "LLM_MODEL": settings.llm_model,
            "FUSEKI_QUERY_ENDPOINT": settings.fuseki_query_endpoint,
        }.items()
        if not value
    ]

    if missing:
        raise ValueError(f"Missing environment variables: {', '.join(missing)}")

    return settings