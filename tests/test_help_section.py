from planificator_hybridus import api


def test_help_section_exists_and_covers_hybrid_pipeline():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert 'id="help-title"' in html
    assert "¿Cómo funciona Agenda Robota Planificator Hybridus?" in html
    assert "CBR" in html
    assert "Sistema Basado en Reglas" in html
    assert "STRIPS" in html
    assert "A*" in html
    assert "red bayesiana" in html
    assert "supervisión ética" in html


def test_help_includes_usage_learning_formulas_and_battery():
    html = (api.STATIC_DIR / "index.html").read_text(encoding="utf-8")

    assert "Retrieve → Reuse → Revise → Retain" in html
    assert "S′ = (S − DEL) ∪ ADD" in html
    assert "c<sub>efectivo</sub>" in html
    assert "A1–F6" in html
    assert "porcentaje de 0 % a 100 %" in html
    assert "cada MOVE consume 1 punto porcentual" in html
    assert "RECHARGE" in html
    assert "F1" in html
