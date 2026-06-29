from datetime import datetime

from pydantic import EmailStr, Field

from infrastructure.db.schemas.base import MongoDocument, UserPreferences, UserProfile


class UserDocument(MongoDocument):
    name: str = ""
    email: EmailStr
    password_hash: str = ""

    profile: UserProfile = Field(default_factory=UserProfile)
    preferences: UserPreferences = Field(default_factory=UserPreferences)
    updated_at: datetime = Field(default_factory=datetime.utcnow)
