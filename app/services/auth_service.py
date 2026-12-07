from uuid import UUID

from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError, UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.user import User
from app.repositories.user_repository import UserRepository
from app.schemas.auth import AuthResponse, LoginRequest, RegisterRequest, UserResponse


class AuthService:
    def __init__(self, db: Session) -> None:
        self.user_repo = UserRepository(db)

    def register(self, payload: RegisterRequest) -> AuthResponse:
        normalized_email = str(payload.email).strip().lower()
        if self.user_repo.get_by_email(normalized_email) is not None:
            raise ConflictError("An account with this email already exists")

        user = User(
            full_name=payload.full_name.strip(),
            email=normalized_email,
            password_hash=hash_password(payload.password),
        )
        saved = self.user_repo.create(user)
        token = create_access_token(saved.id, saved.email)
        return AuthResponse(access_token=token, user=UserResponse.model_validate(saved))

    def login(self, payload: LoginRequest) -> AuthResponse:
        normalized_email = str(payload.email).strip().lower()
        user = self.user_repo.get_by_email(normalized_email)
        if user is None or not verify_password(payload.password, user.password_hash):
            raise UnauthorizedError("Invalid email or password")

        token = create_access_token(user.id, user.email)
        return AuthResponse(access_token=token, user=UserResponse.model_validate(user))

    def get_profile(self, user_id: UUID) -> UserResponse:
        user = self.user_repo.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found")
        return UserResponse.model_validate(user)
