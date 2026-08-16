from planificator_hybridus import api


def test_agenda_robota_identity_is_used():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert "agenda-robota-logo.png" in html
    assert "Sképsis Apps" not in html
    assert "Agenda Robota Planificator Hybridus" in html
    assert "planificación inteligente híbrida 6×6" in html


def test_alphanumeric_coordinates_are_presented():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")
    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert 'id="robot-cell"' in html
    assert 'id="package-cell"' in html
    assert 'id="destination-cell"' in html
    assert 'const ROWS = ["A", "B", "C", "D", "E", "F"]' in js
    assert 'populateCellSelect(robotSelect, "A1")' in js
    assert 'populateCellSelect(packageSelect, "C3")' in js
    assert 'populateCellSelect(destinationSelect, "F6")' in js


def test_agenda_robota_logo_and_favicon_exist():
    logo = api.STATIC_DIR / "agenda-robota-logo.png"
    favicon = api.STATIC_DIR / "favicon.png"

    assert logo.exists()
    assert favicon.exists()
    assert logo.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert favicon.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
