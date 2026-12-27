---
name: fastapi-clean-architecture
description: Build FastAPI applications using Clean Architecture principles with proper layer separation (Domain, Infrastructure, API), dependency injection, repository pattern, Unit of Work, and comprehensive testing. Use this skill when designing or implementing Python backend services that require maintainability, testability, and scalability.
---

# FastAPI Clean Architecture Skill

## Overview

This skill guides you in building FastAPI applications following Clean Architecture principles. It emphasizes proper layer separation, dependency injection, the repository and Unit of Work patterns, a single domain-error-to-HTTP mapping, and comprehensive testing strategies.

## When to Use This Skill

- Starting a new FastAPI project requiring clean architecture
- Refactoring existing FastAPI code for better maintainability
- Implementing domain-driven design with FastAPI
- Building testable, scalable backend services
- Integrating multiple data sources (PostgreSQL, Redis, external APIs)

## Core Architecture Principles

### Three-Layer Architecture

```
src/
├── api/              # API Layer (Routes, DTOs, HTTP error mapping)
├── domain/           # Domain Layer (Entities, Services, Repository/UoW interfaces)
└── infra/            # Infrastructure Layer (Database, External Services)
```

**Layer Responsibilities:**

1. **API Layer** (`src/api/`)
   - HTTP endpoints and routing
   - Request/Response DTOs (Pydantic models)
   - Input validation (shape/format only)
   - Authentication/Authorization middleware
   - Domain-exception → HTTP status mapping (one global handler)
   - API-local FastAPI dependencies (`dependencies.py`)

2. **Domain Layer** (`src/domain/`)
   - Business entities and value objects
   - Business rules and validation
   - **Business services** (concrete classes: use-case orchestration)
   - Interfaces for things the domain needs from outside: repositories, Unit of Work, ports (email sender, clock, ...)
   - Domain exceptions (all derive from `DomainError`)
   - Framework-agnostic: no FastAPI, SQLAlchemy or HTTP imports

3. **Infrastructure Layer** (`src/infra/`)
   - Database repositories and Unit of Work (SQLAlchemy)
   - External API adapters (implement domain ports)
   - Cache implementations (Redis)
   - File storage adapters
   - **No business rules**: if a class decides *what should happen*, it belongs in the domain

### Dependency Flow

```
API Layer → Domain Layer ← Infrastructure Layer
        \                  /
         composition root (src/main.py + src/config/)
```

**Critical Rules:**
- API depends on Domain only (domain services, entities, exceptions)
- Infrastructure implements Domain interfaces (repositories, UoW, ports)
- Domain NEVER imports from API or Infrastructure
- Only the composition root (`src/main.py`, `src/config/`) knows both sides and wires them together. **Routers must not import the container or `src.config.dependency`**; they receive services through `src/api/dependencies.py`.

## Project Structure Template

```
project-name/
├── src/
│   ├── api/
│   │   ├── path/              # Route modules
│   │   │   ├── users.py
│   │   │   └── auth.py
│   │   ├── middlewares/       # Custom middleware and handlers
│   │   │   ├── auth.py
│   │   │   └── error_handler.py   # DomainError -> HTTP mapping
│   │   ├── schemas/           # Request/Response DTOs
│   │   │   └── user.py
│   │   └── dependencies.py    # get_user_service(...) etc.
│   ├── domain/
│   │   ├── modules/           # Business modules
│   │   │   ├── user/
│   │   │   │   ├── entity.py       # User entity
│   │   │   │   ├── service.py      # UserService (concrete, business logic)
│   │   │   │   ├── repository.py   # IUserRepository (abstract)
│   │   │   │   └── exceptions.py   # Domain exceptions
│   │   │   └── order/
│   │   │       ├── entity.py
│   │   │       ├── service.py
│   │   │       └── value_objects.py
│   │   ├── ports/             # Interfaces for external capabilities
│   │   │   └── email_sender.py
│   │   └── shared/            # Shared domain logic
│   │       ├── base_entity.py
│   │       ├── exceptions.py       # DomainError base + generic errors
│   │       └── unit_of_work.py     # IUnitOfWork (abstract)
│   ├── infra/
│   │   ├── database/
│   │   │   ├── alchemist/     # SQLAlchemy implementations
│   │   │   │   ├── modules/
│   │   │   │   │   ├── user/
│   │   │   │   │   │   └── repository.py  # UserRepository
│   │   │   │   │   └── order/
│   │   │   │   │       └── repository.py
│   │   │   │   ├── unit_of_work.py        # SqlAlchemyUnitOfWork
│   │   │   │   └── session.py
│   │   │   └── migrations/    # Database migrations
│   │   ├── adapters/          # External service adapters (implement ports)
│   │   │   ├── email/
│   │   │   │   └── smtp_sender.py
│   │   │   └── storage/
│   │   │       └── s3_storage.py
│   │   └── cache/             # Redis implementations
│   │       └── redis_cache.py
│   ├── config/                # Composition root helpers
│   │   ├── settings.py        # Environment configuration
│   │   └── dependency.py      # DI Container
│   └── main.py                # FastAPI app entry point (composition root)
├── tests/
│   ├── api/                   # API integration tests
│   ├── domain/                # Domain unit tests (entities + services)
│   ├── infra/                 # Repository / UoW tests (real DB)
│   └── conftest.py            # Pytest fixtures
├── pyproject.toml
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Implementation Patterns

### 1. Domain Entity Pattern

```python
# src/domain/modules/user/entity.py
from dataclasses import dataclass
from datetime import datetime

from src.domain.modules.user.exceptions import UserAlreadyInactiveError

@dataclass
class User:
    """Domain entity representing a user.

    Pure business logic with no framework dependencies.
    """
    id: int | None
    email: str
    name: str
    created_at: datetime
    is_active: bool = True

    def deactivate(self) -> None:
        """Business rule: Deactivate user account."""
        if not self.is_active:
            raise UserAlreadyInactiveError(f"User {self.email} is already inactive")
        self.is_active = False

    def has_valid_email(self) -> bool:
        """Business rule: email must look like local@domain.tld."""
        local, _, domain = self.email.partition("@")
        return bool(local) and "." in domain and not domain.startswith(".") and not domain.endswith(".")
```

### 2. Domain Exceptions

```python
# src/domain/shared/exceptions.py
class DomainError(Exception):
    """Base class for every business-rule violation.

    The API layer maps subclasses to HTTP status codes in ONE place
    (see "Global Domain-Error Handler"). Domain code never knows about HTTP.
    """

class NotFoundError(DomainError):
    pass

class AlreadyExistsError(DomainError):
    pass

class ValidationError(DomainError):
    pass
```

```python
# src/domain/modules/user/exceptions.py
from src.domain.shared.exceptions import AlreadyExistsError, DomainError, NotFoundError, ValidationError

class UserNotFoundError(NotFoundError):
    pass

class UserAlreadyExistsError(AlreadyExistsError):
    pass

class InvalidEmailError(ValidationError):
    pass

class UserAlreadyInactiveError(DomainError):
    pass
```

### 3. Repository Interface Pattern

```python
# src/domain/modules/user/repository.py
from abc import ABC, abstractmethod

from src.domain.modules.user.entity import User

class IUserRepository(ABC):
    """Abstract repository interface in domain layer.

    Defines contract without implementation details. Repositories never
    commit or roll back: that is the Unit of Work's job.
    """

    @abstractmethod
    async def get_by_id(self, user_id: int) -> User | None:
        """Retrieve user by ID."""

    @abstractmethod
    async def get_by_email(self, email: str) -> User | None:
        """Retrieve user by email."""

    @abstractmethod
    async def create(self, user: User) -> User:
        """Create new user."""

    @abstractmethod
    async def update(self, user: User) -> User:
        """Update existing user."""

    @abstractmethod
    async def list_active(self, limit: int = 100) -> list[User]:
        """List all active users."""
```

### 4. Unit of Work Interface

A Unit of Work owns **one session/transaction** and hands out repositories bound to it. This makes multi-repository operations atomic and keeps transaction control out of repositories.

```python
# src/domain/shared/unit_of_work.py
from abc import ABC, abstractmethod
from types import TracebackType
from typing import Self

from src.domain.modules.user.repository import IUserRepository

class IUnitOfWork(ABC):
    """One business transaction. Use as `async with uow:`.

    Leaving the block without calling commit() rolls back.
    Add one repository attribute per aggregate as the app grows.
    """

    users: IUserRepository

    async def __aenter__(self) -> Self:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.rollback()  # no-op after commit

    @abstractmethod
    async def commit(self) -> None: ...

    @abstractmethod
    async def rollback(self) -> None: ...
```

### 5. Business Service (Domain Layer)

The service is business logic, so it lives in the **domain**. There is no `IUserService`: with a single implementation an interface only adds indirection. Tests substitute the *UoW*, not the service. (Introduce an interface only when a second implementation really exists.)

```python
# src/domain/modules/user/service.py
from collections.abc import Callable
from datetime import datetime, timezone

from src.domain.modules.user.entity import User
from src.domain.modules.user.exceptions import (
    InvalidEmailError,
    UserAlreadyExistsError,
    UserNotFoundError,
)
from src.domain.shared.unit_of_work import IUnitOfWork

class UserService:
    """Orchestrates user use cases inside a Unit of Work."""

    def __init__(self, uow_factory: Callable[[], IUnitOfWork]):
        # A factory: each use case gets its own UoW (own session/transaction).
        self._uow_factory = uow_factory

    async def register_user(self, email: str, name: str) -> User:
        user = User(
            id=None,
            email=email,
            name=name,
            created_at=datetime.now(timezone.utc),
            is_active=True,
        )
        if not user.has_valid_email():
            raise InvalidEmailError(f"Invalid email: {email}")

        async with self._uow_factory() as uow:
            if await uow.users.get_by_email(email):
                raise UserAlreadyExistsError(f"User {email} already exists")
            created = await uow.users.create(user)
            await uow.commit()
            return created

    async def deactivate_user(self, email: str) -> User:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_email(email)
            if not user:
                raise UserNotFoundError(f"User {email} not found")
            user.deactivate()  # business rule lives in the entity
            updated = await uow.users.update(user)
            await uow.commit()
            return updated

    async def get_user_profile(self, email: str) -> User:
        async with self._uow_factory() as uow:
            user = await uow.users.get_by_email(email)
            if not user:
                raise UserNotFoundError(f"User {email} not found")
            return user
```

### 6. Concrete Repository and Unit of Work (Infrastructure)

```python
# src/infra/database/alchemist/modules/user/repository.py
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from src.domain.modules.user.entity import User
from src.domain.modules.user.repository import IUserRepository
from src.infra.database.alchemist.models import UserModel

class UserRepository(IUserRepository):
    """SQLAlchemy implementation. Uses the UoW's session; never commits."""

    def __init__(self, session: AsyncSession):
        self._session = session

    async def get_by_id(self, user_id: int) -> User | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user_id)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def get_by_email(self, email: str) -> User | None:
        result = await self._session.execute(
            select(UserModel).where(UserModel.email == email)
        )
        model = result.scalar_one_or_none()
        return self._to_entity(model) if model else None

    async def create(self, user: User) -> User:
        model = UserModel(
            email=user.email,
            name=user.name,
            created_at=user.created_at,
            is_active=user.is_active,
        )
        self._session.add(model)
        await self._session.flush()  # assigns the id; commit is up to the UoW
        return self._to_entity(model)

    async def update(self, user: User) -> User:
        result = await self._session.execute(
            select(UserModel).where(UserModel.id == user.id)
        )
        model = result.scalar_one()
        model.name = user.name
        model.email = user.email
        model.is_active = user.is_active
        await self._session.flush()
        return self._to_entity(model)

    async def list_active(self, limit: int = 100) -> list[User]:
        result = await self._session.execute(
            select(UserModel).where(UserModel.is_active.is_(True)).limit(limit)
        )
        return [self._to_entity(m) for m in result.scalars().all()]

    @staticmethod
    def _to_entity(model: UserModel) -> User:
        return User(
            id=model.id,
            email=model.email,
            name=model.name,
            created_at=model.created_at,
            is_active=model.is_active,
        )
```

```python
# src/infra/database/alchemist/unit_of_work.py
from types import TracebackType

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from src.domain.shared.unit_of_work import IUnitOfWork
from src.infra.database.alchemist.modules.user.repository import UserRepository

class SqlAlchemyUnitOfWork(IUnitOfWork):
    """One AsyncSession per UoW; repositories share it."""

    def __init__(self, session_factory: async_sessionmaker[AsyncSession]):
        self._session_factory = session_factory

    async def __aenter__(self) -> "SqlAlchemyUnitOfWork":
        self._session = self._session_factory()
        self.users = UserRepository(self._session)
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        try:
            await super().__aexit__(exc_type, exc, tb)  # rollback if not committed
        finally:
            await self._session.close()

    async def commit(self) -> None:
        await self._session.commit()

    async def rollback(self) -> None:
        await self._session.rollback()
```

### 7. Dependency Injection Container (Composition Root)

```python
# src/config/dependency.py
from dependency_injector import containers, providers

from src.domain.modules.user.service import UserService
from src.infra.database.alchemist.session import AsyncSessionLocal
from src.infra.database.alchemist.unit_of_work import SqlAlchemyUnitOfWork

class Container(containers.DeclarativeContainer):
    """Wires domain to infrastructure. Only src/main.py imports this."""

    # Inject the session *factory* (a singleton), never a session: a shared
    # AsyncSession is not concurrency-safe and leaks transactions between requests.
    session_factory = providers.Object(AsyncSessionLocal)

    # Factory => a new UoW (and session) every time it is called
    uow = providers.Factory(SqlAlchemyUnitOfWork, session_factory=session_factory)

    # `.provider` injects the callable itself, so the service can open a UoW per use case
    user_service = providers.Factory(UserService, uow_factory=uow.provider)
```

No `wiring_config`, no `@inject`/`Provide[...]` in routers: that would make the API import the container (API → config → infra).

### 8. API Layer

```python
# src/api/dependencies.py
from fastapi import Request

from src.domain.modules.user.service import UserService

def get_user_service(request: Request) -> UserService:
    """Resolve the service from the container stored on the app by main.py.

    The API knows only the domain type; it never imports the Container.
    """
    return request.app.state.container.user_service()
```

```python
# src/api/path/users.py
from typing import Annotated

from fastapi import APIRouter, Depends, status

from src.api.dependencies import get_user_service
from src.api.schemas.user import UserCreateRequest, UserResponse
from src.domain.modules.user.service import UserService

router = APIRouter(prefix="/v1/users", tags=["users"])

UserServiceDep = Annotated[UserService, Depends(get_user_service)]

@router.post("/", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
async def create_user(body: UserCreateRequest, user_service: UserServiceDep):
    """Delegates to the service. Domain errors are translated by the global handler."""
    user = await user_service.register_user(email=body.email, name=body.name)
    return UserResponse.from_entity(user)

@router.get("/{email}", response_model=UserResponse)
async def get_user(email: str, user_service: UserServiceDep):
    user = await user_service.get_user_profile(email)
    return UserResponse.from_entity(user)
```

No try/except and no `HTTPException` in endpoints.

### 9. Global Domain-Error Handler

```python
# src/api/middlewares/error_handler.py
from fastapi import FastAPI, Request, status
from fastapi.responses import JSONResponse

from src.domain.shared.exceptions import (
    AlreadyExistsError,
    DomainError,
    NotFoundError,
    ValidationError,
)

# Most specific first; falls back to 400 for any other DomainError
_STATUS_BY_ERROR: list[tuple[type[DomainError], int]] = [
    (NotFoundError, status.HTTP_404_NOT_FOUND),
    (AlreadyExistsError, status.HTTP_409_CONFLICT),
    (ValidationError, status.HTTP_422_UNPROCESSABLE_ENTITY),
]

def register_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(DomainError)
    async def domain_error_handler(request: Request, exc: DomainError) -> JSONResponse:
        code = next(
            (c for err, c in _STATUS_BY_ERROR if isinstance(exc, err)),
            status.HTTP_400_BAD_REQUEST,
        )
        return JSONResponse(
            status_code=code,
            content={"error": type(exc).__name__, "detail": str(exc)},
        )
```

Adding a new business error needs **no API change**: derive it from the right base class.

### 10. Pydantic DTOs (Request/Response)

```python
# src/api/schemas/user.py
from datetime import datetime
from pydantic import BaseModel, EmailStr, Field

from src.domain.modules.user.entity import User

class UserCreateRequest(BaseModel):
    """Request DTO for user creation."""
    name: str = Field(..., min_length=3, max_length=100)
    email: EmailStr

class UserResponse(BaseModel):
    """Response DTO for user data."""
    id: int
    email: str
    name: str
    created_at: datetime
    is_active: bool

    @classmethod
    def from_entity(cls, user: User) -> "UserResponse":
        return cls(
            id=user.id,
            email=user.email,
            name=user.name,
            created_at=user.created_at,
            is_active=user.is_active,
        )
```

## Testing Strategy

### Unit Tests (Domain Entities)

```python
# tests/domain/modules/user/test_entity.py
from datetime import datetime, timezone

import pytest

from src.domain.modules.user.entity import User
from src.domain.modules.user.exceptions import UserAlreadyInactiveError

def make_user(**overrides) -> User:
    data = dict(
        id=1,
        email="test@example.com",
        name="Test User",
        created_at=datetime.now(timezone.utc),
        is_active=True,
    )
    return User(**{**data, **overrides})

def test_user_deactivation():
    user = make_user()
    user.deactivate()
    assert user.is_active is False

def test_user_already_inactive_raises_error():
    with pytest.raises(UserAlreadyInactiveError):
        make_user(is_active=False).deactivate()

@pytest.mark.parametrize("email,valid", [
    ("test@example.com", True),
    ("no-at-sign", False),
    ("a@nodot", False),
    ("@example.com", False),
])
def test_email_validation(email, valid):
    assert make_user(email=email).has_valid_email() is valid
```

### Service Tests (Domain Layer)

Services are domain code, so their tests live under `tests/domain/` and need no database: mock the Unit of Work.

```python
# tests/domain/modules/user/test_service.py
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock

import pytest

from src.domain.modules.user.entity import User
from src.domain.modules.user.exceptions import InvalidEmailError, UserAlreadyExistsError
from src.domain.modules.user.service import UserService

@pytest.fixture
def uow():
    """Fake Unit of Work: async context manager with an AsyncMock repository."""
    uow = MagicMock()
    uow.__aenter__ = AsyncMock(return_value=uow)
    uow.__aexit__ = AsyncMock(return_value=None)
    uow.commit = AsyncMock()
    uow.users = AsyncMock()
    return uow

@pytest.fixture
def user_service(uow):
    return UserService(uow_factory=lambda: uow)

@pytest.mark.asyncio
async def test_register_user_success(user_service, uow):
    uow.users.get_by_email.return_value = None
    uow.users.create.side_effect = lambda u: User(**{**u.__dict__, "id": 1})

    user = await user_service.register_user(email="test@example.com", name="Test User")

    assert user.id == 1
    uow.users.create.assert_awaited_once()
    uow.commit.assert_awaited_once()

@pytest.mark.asyncio
async def test_register_user_already_exists(user_service, uow):
    uow.users.get_by_email.return_value = User(
        id=1, email="test@example.com", name="Existing",
        created_at=datetime.now(timezone.utc),
    )

    with pytest.raises(UserAlreadyExistsError):
        await user_service.register_user(email="test@example.com", name="Test User")
    uow.commit.assert_not_awaited()

@pytest.mark.asyncio
async def test_register_user_invalid_email(user_service, uow):
    with pytest.raises(InvalidEmailError):
        await user_service.register_user(email="nope", name="Test User")
    uow.users.create.assert_not_awaited()
```

### Infrastructure Tests (Repository / UoW)

Test `SqlAlchemyUnitOfWork` and repositories against a real (test) database: commit persists, leaving the block without commit rolls back.

### Integration Tests (API Layer)

```python
# tests/api/test_users.py
import pytest
from httpx import AsyncClient

@pytest.mark.asyncio
async def test_create_user_endpoint(client: AsyncClient):
    response = await client.post(
        "/v1/users/", json={"name": "Test User", "email": "test@example.com"}
    )
    assert response.status_code == 201
    assert response.json()["email"] == "test@example.com"

@pytest.mark.asyncio
async def test_create_duplicate_user_returns_409(client: AsyncClient):
    payload = {"name": "Test User", "email": "test@example.com"}
    await client.post("/v1/users/", json=payload)

    response = await client.post("/v1/users/", json=payload)
    assert response.status_code == 409  # via the global DomainError handler

@pytest.mark.asyncio
async def test_unknown_user_returns_404(client: AsyncClient):
    response = await client.get("/v1/users/missing@example.com")
    assert response.status_code == 404
```

## Database Session Management

```python
# src/infra/database/alchemist/session.py
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    create_async_engine,
    async_sessionmaker,
)

from src.config.settings import app_settings

# Engine configuration: every pool value comes from settings
engine = create_async_engine(
    app_settings.DATABASE_URL,
    echo=app_settings.DEBUG,
    pool_size=app_settings.DB_POOL_SIZE,
    max_overflow=app_settings.DB_MAX_OVERFLOW,
    pool_recycle=app_settings.DB_POOL_RECYCLE,
    pool_pre_ping=True,
)

# Session factory (injected into the Unit of Work)
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False,
)
```

The Unit of Work opens, commits/rolls back and closes sessions; do not add a request-wide session or a `providers.Resource` session.

## Configuration Management

```python
# src/config/settings.py
from typing import Literal

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

class AppSettings(BaseSettings):
    """Application configuration from environment variables."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
    )

    # Application
    APP_NAME: str = "FastAPI Clean Architecture"
    DEBUG: bool = False
    API_VERSION: str = "v1"

    # Database
    DATABASE_URL: str
    DB_POOL_SIZE: int = 10
    DB_MAX_OVERFLOW: int = 20
    DB_POOL_RECYCLE: int = 3600  # seconds

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    REDIS_TTL: int = 3600

    # Security
    # HS256 is symmetric: one shared secret signs and verifies.
    # For RS256/ES256 (asymmetric) replace JWT_SECRET_KEY with a key pair:
    # JWT_PRIVATE_KEY (signs, auth service only) and JWT_PUBLIC_KEY (verifies).
    JWT_SECRET_KEY: str = Field(min_length=32)
    JWT_ALGORITHM: Literal["HS256", "HS384", "HS512"] = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60

    # CORS
    # List explicit origins (no default "*"). Browsers reject
    # "Access-Control-Allow-Origin: *" together with credentials.
    CORS_ORIGINS: list[str] = []
    CORS_CREDENTIALS: bool = False

    @model_validator(mode="after")
    def _check_cors(self) -> "AppSettings":
        if self.CORS_CREDENTIALS and "*" in self.CORS_ORIGINS:
            raise ValueError(
                "CORS_ORIGINS cannot contain '*' when CORS_CREDENTIALS is true"
            )
        return self

app_settings = AppSettings()
```

## Main Application Setup

```python
# src/main.py  (the composition root: the only module that sees API and infra wiring)
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.middlewares.error_handler import register_error_handlers
from src.api.path import users, auth
from src.config.dependency import Container
from src.config.settings import app_settings

def create_app() -> FastAPI:
    """Create and configure FastAPI application."""
    app = FastAPI(
        title=app_settings.APP_NAME,
        version=app_settings.API_VERSION,
        debug=app_settings.DEBUG,
    )

    # Expose the container to API dependencies (src/api/dependencies.py)
    app.state.container = Container()

    app.add_middleware(
        CORSMiddleware,
        allow_origins=app_settings.CORS_ORIGINS,
        allow_credentials=app_settings.CORS_CREDENTIALS,
        allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type"],
    )

    register_error_handlers(app)

    app.include_router(users.router)
    app.include_router(auth.router)

    @app.get("/health")
    async def health_check():
        return {"status": "healthy"}

    return app

app = create_app()
```

In tests, override a service with `app.state.container.user_service.override(...)` or `app.dependency_overrides[get_user_service] = ...`.

## Best Practices Checklist

### Architecture
- ✅ Domain layer has NO dependencies on API or Infrastructure
- ✅ Business services live in `src/domain`, not in `src/infra`
- ✅ All database logic encapsulated in repositories
- ✅ Infrastructure implements domain interfaces (repositories, UoW, ports)
- ✅ API layer only handles HTTP concerns
- ✅ Only `src/main.py` / `src/config` import the container

### Dependency Injection
- ✅ Use `dependency-injector` for the IoC container (composition root only)
- ✅ Inject interfaces for repositories, the UoW and external ports; concrete domain services need no interface
- ✅ Routers get services via `Depends(...)` functions in `src/api/dependencies.py`
- ✅ No `@inject` / `Provide[Container...]` / `wiring_config` in the API layer

### Database
- ✅ Use SQLAlchemy 2.0 async patterns
- ✅ Separate ORM models from domain entities
- ✅ Implement mapper methods (`_to_entity`)
- ✅ Use connection pooling, configured from settings (no hardcoded values)
- ✅ One Unit of Work per use case: commit explicitly, rollback on error/exit
- ✅ Repositories flush but never commit

### Testing
- ✅ 100% coverage for domain layer (entities and services; pure logic)
- ✅ Mock the Unit of Work in service tests
- ✅ Use AsyncMock for async methods
- ✅ Integration tests for endpoints
- ✅ Separate test database for repository/UoW and API tests

### Naming Conventions
- ✅ Entities: PascalCase (`User`, `Order`)
- ✅ Services: `{Name}Service` (concrete class in the domain)
- ✅ Repositories: `I{Name}Repository` (interface), `{Name}Repository` (implementation)
- ✅ Unit of Work: `IUnitOfWork` (interface), `SqlAlchemyUnitOfWork` (implementation)
- ✅ DTOs: `{Name}Request`, `{Name}Response`
- ✅ Follow your project's existing database column naming convention

### Error Handling
- ✅ Domain exceptions derive from `DomainError`
- ✅ Domain errors never reference HTTP
- ✅ One global `DomainError` → HTTP handler in the API layer (no per-endpoint try/except)
- ✅ Proper status codes (400, 404, 409, 422, 500)
- ✅ Meaningful error messages

## Common Pitfalls to Avoid

1. **Importing Infrastructure in Domain**
   - ❌ Never import SQLAlchemy models in domain layer
   - ✅ Use mapper functions to convert between layers

2. **Business Logic in API or Infra**
   - ❌ Never put validation or business rules in endpoints or in infra "service" classes
   - ✅ Move all logic to domain services or entities

3. **Tight Coupling**
   - ❌ Don't instantiate dependencies directly; don't import the container in routers
   - ✅ Use dependency injection wired at the composition root

4. **Anemic Entities**
   - ❌ Don't use entities as plain data containers
   - ✅ Put behavior and validation in entities

5. **Repository Leakage**
   - ❌ Don't expose SQLAlchemy queries outside repositories
   - ✅ Return domain entities only

6. **Improper Transaction Management**
   - ❌ Don't commit/rollback in repositories; don't share one session across requests
   - ✅ Open one Unit of Work per use case in the service; commit explicitly

7. **HTTP Concerns in the Domain**
   - ❌ Don't raise `HTTPException` from services or catch domain errors in each endpoint
   - ✅ Raise `DomainError` subclasses; map them once in the global handler

## Migration Guide (Legacy → Clean Architecture)

### Step 1: Create Domain Layer
1. Extract business entities from database models
2. Define repository and Unit of Work interfaces
3. Move business logic to entities and concrete domain services
4. Define a `DomainError` hierarchy

### Step 2: Create Infrastructure Layer
1. Implement repositories with SQLAlchemy
2. Implement the Unit of Work around one session
3. Keep database models separate from entities

### Step 3: Refactor API Layer
1. Create request/response DTOs
2. Update endpoints to use services via `src/api/dependencies.py`
3. Remove direct database access and per-endpoint try/except
4. Register the global domain-error handler

### Step 4: Testing
1. Write unit tests for entities and services (mocked UoW)
2. Add repository/UoW tests against a test database
3. Create integration tests for endpoints
4. Ensure 100% coverage of the domain

## References

- [Clean Architecture by Robert C. Martin](https://blog.cleancoder.com/uncle-bob/2012/08/13/the-clean-architecture.html)
- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Dependency Injector](https://python-dependency-injector.ets-labs.org/)
- [SQLAlchemy 2.0](https://docs.sqlalchemy.org/en/20/)
- [Pydantic](https://docs.pydantic.dev/)

## Principles Behind This Skill

- **Clean Architecture**: dependencies point inward, toward the domain
- **Domain-driven design**: behavior in entities and domain services
- **Maintainability**: thin API layer, one place for each cross-cutting concern (errors, transactions, wiring)
