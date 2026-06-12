from __future__ import annotations

import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from db.models_user_preferences import DEFAULT_LANGUAGE, SUPPORTED_LANGUAGES, UserPreference

DEFAULT_TENANT_LANGUAGE: dict[str, str] = {
    "default": "pt-BR",
    "demo-dwdm": "pt-BR",
    "demo-ipmpls": "en-US",
    "demo-gpon": "es-ES",
}


def normalize_language(value: str | None, *, tenant_id: str | None = None) -> str:
    if value and value in SUPPORTED_LANGUAGES:
        return value
    if tenant_id and tenant_id in DEFAULT_TENANT_LANGUAGE:
        return DEFAULT_TENANT_LANGUAGE[tenant_id]
    return DEFAULT_LANGUAGE


def parse_accept_language(header: str | None) -> str:
    if not header:
        return DEFAULT_LANGUAGE
    for part in header.split(","):
        tag = part.split(";")[0].strip()
        if tag in SUPPORTED_LANGUAGES:
            return tag
        if tag.startswith("pt"):
            return "pt-BR"
        if tag.startswith("en"):
            return "en-US"
        if tag.startswith("es"):
            return "es-ES"
    return DEFAULT_LANGUAGE


class UserPreferencesRepository:
    def __init__(self, db: Session):
        self.db = db

    def get_or_create(
        self,
        user_id: str,
        *,
        tenant_id: str | None = None,
        language: str | None = None,
    ) -> UserPreference:
        pref = self.db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
        if pref:
            return pref
        lang = normalize_language(language, tenant_id=tenant_id)
        pref = UserPreference(
            id=uuid.uuid4(),
            user_id=user_id,
            tenant_id=tenant_id,
            language=lang,
        )
        self.db.add(pref)
        self.db.flush()
        return pref

    def resolve_language(
        self,
        *,
        user_id: str | None = None,
        tenant_id: str | None = None,
        accept_language: str | None = None,
        explicit: str | None = None,
    ) -> str:
        if explicit and explicit in SUPPORTED_LANGUAGES:
            return explicit
        if user_id:
            pref = self.db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))
            if pref:
                return pref.language
        if tenant_id and tenant_id in DEFAULT_TENANT_LANGUAGE:
            return DEFAULT_TENANT_LANGUAGE[tenant_id]
        return parse_accept_language(accept_language)

    def update(
        self,
        user_id: str,
        *,
        language: str | None = None,
        theme: str | None = None,
        timezone: str | None = None,
        tenant_id: str | None = None,
    ) -> dict:
        pref = self.get_or_create(user_id, tenant_id=tenant_id)
        if language is not None:
            if language not in SUPPORTED_LANGUAGES:
                raise ValueError(f"Unsupported language: {language}")
            pref.language = language
        if theme is not None:
            pref.theme = theme
        if timezone is not None:
            pref.timezone = timezone
        if tenant_id is not None:
            pref.tenant_id = tenant_id
        self.db.commit()
        return self.to_dict(pref)

    def to_dict(self, pref: UserPreference) -> dict:
        return {
            "user_id": pref.user_id,
            "tenant_id": pref.tenant_id,
            "language": pref.language,
            "theme": pref.theme,
            "timezone": pref.timezone,
            "created_at": pref.created_at,
            "updated_at": pref.updated_at,
        }
