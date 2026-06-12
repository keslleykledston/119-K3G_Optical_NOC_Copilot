"""Exclude pytest / fixture SmartAPI sources from operational alarm views."""

from __future__ import annotations

from sqlalchemy import select

from db.models import SmartAPISource

# Sources created by db/tests/conftest.py and API test fixtures.
TEST_SOURCE_BASE_URLS = ("http://test", "http://t")


def production_source_ids_subquery():
    return select(SmartAPISource.id).where(
        SmartAPISource.base_url.notin_(TEST_SOURCE_BASE_URLS)
    )
