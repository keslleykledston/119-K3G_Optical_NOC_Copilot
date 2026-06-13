"""Verify Smart API locationSite pattern resolution."""

from __future__ import annotations

from db.dwdm_aliases import normalize_site_code, SMARTAPI_SITE_PATTERNS


def test_abnr_resolves_to_abon():
    assert normalize_site_code("03-INFORR-ABNR-01") == "ABON"


def test_rnp_cnt_resolves_to_rlis():
    assert normalize_site_code("05-INFORR-RNP-CNT") == "RLIS"


def test_smartapi_patterns_include_field_names():
    assert "ABNR" in SMARTAPI_SITE_PATTERNS["ABON"]
    assert "05-INFORR-RNP-CNT" in SMARTAPI_SITE_PATTERNS["RLIS"]
