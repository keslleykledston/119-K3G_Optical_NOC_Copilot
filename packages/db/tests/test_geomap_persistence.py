"""Tests for GeoMap GPS snapshot persistence."""

from __future__ import annotations

from db.geomap_persistence import import_snapshot_into_repo, write_snapshot_file


def test_import_snapshot_updates_site_coordinates(geomap_session):
    session, tenant = geomap_session
    from db.repositories.geomaps import GeoMapsRepository

    repo = GeoMapsRepository(session)
    repo.sync_from_topology(tenant)
    session.flush()

    payload = {
        "version": 1,
        "sites": [
            {
                "code": "JNDA",
                "name": "Jundiá",
                "latitude": -1.2345,
                "longitude": -59.9999,
            }
        ],
        "links": [],
    }
    result = import_snapshot_into_repo(repo, tenant, payload)
    session.flush()

    site = repo.get_site_by_code(tenant, "JNDA")
    assert site is not None
    assert site.latitude == -1.2345
    assert site.longitude == -59.9999
    assert result["sites_updated"] >= 1


def test_write_snapshot_file(tmp_path):
    path = write_snapshot_file({"version": 1, "sites": [], "links": []}, tmp_path / "snap.json")
    assert path.exists()
    assert "sites" in path.read_text(encoding="utf-8")
