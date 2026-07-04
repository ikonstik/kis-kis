import firebase_admin
from firebase_admin import credentials, auth
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.config import settings
import structlog

logger = structlog.get_logger()

_firebase_initialized = False


def init_firebase():
    """Инициализирует Firebase Admin SDK при старте приложения."""
    global _firebase_initialized
    if not _firebase_initialized:
        try:
            cred = credentials.Certificate(settings.firebase_credentials_dict)
            firebase_admin.initialize_app(cred)
            _firebase_initialized = True
            logger.info("Firebase Admin SDK initialized successfully")
        except Exception as e:
            logger.error("Failed to initialize Firebase Admin SDK", error=str(e))
            raise e


async def verify_firebase_token(token: str) -> dict:
    """Проверяет и декодирует Firebase ID Token."""
    if not _firebase_initialized:
        init_firebase()

    try:
        decoded_token = auth.verify_id_token(token)
        return decoded_token
    except Exception as e:
        logger.warning("Invalid Firebase token", error=str(e))
        raise ValueError(f"Invalid Firebase token: {e}")


# Security scheme для извлечения Bearer токена
security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Dependency для FastAPI, которая проверяет токен и возвращает пользователя."""
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Bearer authentication required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token = credentials.credentials
    try:
        user_info = await verify_firebase_token(token)
        return user_info
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )
