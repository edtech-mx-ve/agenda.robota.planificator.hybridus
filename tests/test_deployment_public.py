from fastapi.testclient import TestClient

from planificator_hybridus.api import create_app
from planificator_hybridus import __version__


def test_version_is_0_9_10():
    assert __version__ == "0.9.10"


def test_head_root_is_supported():
    with TestClient(create_app()) as client:
        response = client.head("/")

    assert response.status_code == 200


def test_header_and_footer_versions_are_consistent():
    from planificator_hybridus import api

    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert "v0.9.0" not in html
    assert html.count("v0.9.10") >= 2
