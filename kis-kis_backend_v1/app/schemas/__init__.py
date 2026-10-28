# Common
from app.schemas.common import (
    BaseSchema,
    PaginationParams,
    PaginatedResponse,
    InfoMessageResponse,
    ErrorResponse,
)

# User
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
)

# Child
from app.schemas.child import (
    ChildCreate,
    ChildUpdate,
    ChildResponse,
    ChildListResponse,
)

# Chat Session
from app.schemas.chat_session import (
    ChatSessionCreate,
    ChatSessionUpdate,
    ChatSessionResponse,
    ChatSessionListResponse,
)

# Message
from app.schemas.message import (
    MessageBase,
    MessageCreate,
    MessageResponse,
    MessageListResponse,
)

# Chat
from app.schemas.chat import (
    ChatRequest,
    ChatResponse,
    StreamChunk,
    LLMRequest,
    LLMResponse,
)

# Auth
from app.schemas.auth import (
    TokenRequest,
    TokenResponse,
    ParentCredentials,
    ParentRegisterRequest,
    ParentAuthResponse,
    LoginResponse,
    AuthErrorResponse,
)

__all__ = [
    # Common
    "BaseSchema",
    "PaginationParams",
    "PaginatedResponse",
    "InfoMessageResponse",
    "ErrorResponse",
    # User
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    # Child
    "ChildCreate",
    "ChildUpdate",
    "ChildResponse",
    "ChildListResponse",
    # Chat Session
    "ChatSessionCreate",
    "ChatSessionUpdate",
    "ChatSessionResponse",
    "ChatSessionListResponse",
    # Message
    "MessageBase",
    "MessageCreate",
    "MessageResponse",
    "MessageListResponse",
    # Chat
    "ChatRequest",
    "ChatResponse",
    "StreamChunk",
    "LLMRequest",
    "LLMResponse",
    # Auth
    "TokenRequest",
    "TokenResponse",
    "ParentCredentials",
    "ParentRegisterRequest",
    "ParentAuthResponse",
    "LoginResponse",
    "AuthErrorResponse",
]
