from fastapi import Header, HTTPException, status
from app.config import settings


def verify_api_key(x_api_key: str = Header(...)) -> None:
    # Simple authentication for demonstration purpose: Check if the api_key = the api key in the env file
    if x_api_key != settings.app_api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid API key",
        )