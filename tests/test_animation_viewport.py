from planificator_hybridus import api


def test_playback_does_not_scroll_each_strips_row_into_view():
    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert 'row.scrollIntoView' not in js
    assert 'warehousePanel.scrollIntoView' in js
    assert 'const warehousePanel = grid.closest(".panel");' in js


def test_playback_keeps_step_highlighting_without_forced_table_scroll():
    js = (api.STATIC_DIR / "app.js").read_text(encoding="utf-8")

    assert 'row.classList.add("current-action")' in js
    assert 'renderPlaybackPosition(playbackIndex)' in js
