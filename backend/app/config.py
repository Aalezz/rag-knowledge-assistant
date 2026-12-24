from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    anthropic_api_key: str = ""
    # Leave empty for Claude. Set it to use another server that speaks the same API, such as a local Ollama.
    anthropic_base_url: str = ""
    llm_model: str = "claude-sonnet-5-6"
    max_output_tokens: int = 1024

    # Set to an empty string to run lexical search only, with no model download.
    embedding_model: str = "intfloat/multilingual-e5-small"

    data_dir: str = "./data"
    redis_url: str = "redis://localhost:6379/0"
    session_ttl_seconds: int = 3600
    cache_ttl_seconds: int = 86400
    history_turns: int = 6

    chunk_size: int = 1000
    chunk_overlap: int = 120
    top_k: int = 6
    max_upload_mb: int = 20

    # When set, every /api request must send it in the X-API-Key header.
    app_api_key: str = ""
    cors_origins: str = "http://localhost:3000"
