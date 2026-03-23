from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    '''
    Setting for the program
    '''
    openai_api_key: str = ""
    app_api_key: str = "dev-key"
    openai_model: str = "gpt-4.1-mini"
    ai_data_quality: bool = False 

    # Define the config from .env file
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )


settings = Settings()