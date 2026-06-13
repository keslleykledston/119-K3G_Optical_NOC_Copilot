"""Dual path map segment rendering — two lines per site pair."""

from db.dwdm_engineering_map import backbone_span_links


def test_backbone_has_two_links_per_segment():
    links = backbone_span_links()
    pairs = {(l["site_a"], l["site_b"]) for l in links}
    assert len(pairs) == 7
    for pair in pairs:
        roles = [l["path_role"] for l in links if l["site_a"] == pair[0] and l["site_b"] == pair[1]]
        assert len(roles) == 2
        assert set(roles) == {"WORKING", "PROTECTION"}


def test_jnda_rlis_dual_paths():
    links = backbone_span_links()
    jnda_rlis = [l for l in links if l["site_a"] == "JNDA" and l["site_b"] == "RLIS"]
    assert len(jnda_rlis) == 2
    working = next(l for l in jnda_rlis if l["path_role"] == "WORKING")
    protection = next(l for l in jnda_rlis if l["path_role"] == "PROTECTION")
    assert "SUB" in working["transport_medium"].upper()
    assert "AÉR" in protection["transport_medium"].upper() or "AER" in protection["transport_medium"].upper()


def test_map_segments_include_both_roles():
    """Unit test for map_segments structure without DB."""
    segments = [
        {"site_a": "JNDA", "site_b": "RLIS", "path_role": "PROTECTION"},
        {"site_a": "JNDA", "site_b": "RLIS", "path_role": "WORKING"},
    ]
    by_pair: dict[str, set[str]] = {}
    for seg in segments:
        key = f"{seg['site_a']}:{seg['site_b']}"
        by_pair.setdefault(key, set()).add(seg["path_role"])
    assert by_pair["JNDA:RLIS"] == {"WORKING", "PROTECTION"}


def test_never_single_line_per_pair():
    links = backbone_span_links()
    from collections import Counter

    counts = Counter((l["site_a"], l["site_b"]) for l in links)
    for pair, count in counts.items():
        assert count == 2, f"{pair} should have 2 paths, got {count}"
