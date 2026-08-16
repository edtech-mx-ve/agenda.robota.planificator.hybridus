from pathlib import Path

from planificator_hybridus import api


def test_web_assets_exist():
    assert (api.STATIC_DIR / "index.html").exists()
    assert (api.STATIC_DIR / "styles.css").exists()
    assert (api.STATIC_DIR / "app.js").exists()


def test_html_has_basic_accessibility_structure():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert '<html lang="es">' in html
    assert 'class="skip-link"' in html
    assert '<main id="main"' in html
    assert '<label>' in html
    assert 'aria-live="polite"' in html
