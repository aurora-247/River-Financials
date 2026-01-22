from pydantic_settings import BaseSettings

class Settings(BaseSettings):
    DATABASE_URL: str = "sqlite:///./tron_scanner.db"
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # MT5 Manager API Configuration
    MT5_API_URL: str = "http://54.198.100.69:8000"
    MT5_API_KEY: str = ""
    MT5_AUTO_SEND: bool = True  # Automatically send to MT5 when marking as seen
    
    class Config:
        env_file = ".env"

settings = Settings()
