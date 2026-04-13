from pathlib import Path

from dotenv import load_dotenv
from pydantic import Field
from pydantic_settings import BaseSettings

# Load .env before Settings reads environment
load_dotenv(Path(__file__).parent.parent / ".env", override=True)


class Settings(BaseSettings):
    # Provider: "anthropic" or "openai"
    provider: str = Field(default="anthropic", validation_alias="JIM_PROVIDER")

    # API keys — only the active provider's key is required
    anthropic_api_key: str = ""
    openai_api_key: str = ""

    # Models — defaults depend on provider, but can be overridden
    model: str = Field(default="", validation_alias="JIM_MODEL")
    qa_model: str = Field(default="", validation_alias="JIM_QA_MODEL")

    # Server
    host: str = Field(default="127.0.0.1", validation_alias="JIM_HOST")
    port: int = Field(default=8424, validation_alias="JIM_PORT")
    log_level: str = Field(default="info", validation_alias="JIM_LOG_LEVEL")
    memory_dir: Path = Field(default=Path.home() / ".jim" / "memory", validation_alias="JIM_MEMORY_DIR")

    def get_model(self) -> str:
        if self.model:
            return self.model
        if self.provider == "openai":
            return "gpt-4o"
        return "claude-sonnet-4-6"

    def get_qa_model(self) -> str:
        if self.qa_model:
            return self.qa_model
        if self.provider == "openai":
            return "gpt-4o"
        return "claude-sonnet-4-6"

    def get_api_key(self) -> str:
        if self.provider == "openai":
            return self.openai_api_key
        return self.anthropic_api_key


settings = Settings()
