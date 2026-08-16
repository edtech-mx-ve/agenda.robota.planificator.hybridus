from planificator_hybridus import api


def test_help_is_collapsible_and_compact():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")
    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert 'id="help-toggle"' in html
    assert 'id="help-content"' in html
    assert 'hidden' in html
    assert 'helpToggle.addEventListener("click"' in js


def test_help_explains_battery_percentage_and_recharge():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert "porcentaje de 0 % a 100 %" in html
    assert "cada MOVE consume 1 punto porcentual" in html
    assert "F1" in html
    assert "RECHARGE" in html
    assert "100 %" in html
    assert "energéticamente inviable" in html
