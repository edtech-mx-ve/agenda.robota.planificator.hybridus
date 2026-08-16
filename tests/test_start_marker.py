from planificator_hybridus import api


def test_legend_documents_start_marker():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert "S Inicio" in html
    assert "R Robot" in html


def test_grid_keeps_start_marker_during_playback():
    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert "const startCell = config.robot;" in js
    assert 'cell.classList.add("start")' in js
    assert 'labels.push("S")' in js


def test_start_marker_has_visual_style():
    css = (api.STATIC_DIR / "styles.css").read_text(encoding="utf-8")

    assert ".cell.start" in css
    assert ".cell.start.robot" in css
