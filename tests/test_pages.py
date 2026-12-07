import glob
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

ROOT = Path(__file__).resolve().parent.parent


def app(rel):
    return AppTest.from_file(str(ROOT / rel), default_timeout=30)


@pytest.mark.parametrize("page", sorted(str(p.relative_to(ROOT)) for p in ROOT.glob("views/*.py")))
def test_page_runs(page):
    if page.endswith("__init__.py"):
        return
    at = app(page).run()
    assert not at.exception, at.exception


def test_app_entry():
    at = app("app.py").run()
    assert not at.exception


def test_calculator_interactions():
    at = app("views/calculators.py").run()
    at.number_input(key="pv_b").set_value(10.0).run()
    at.radio(key="a_m").set_value("€").run()
    at.selectbox(key="ap_pick").set_value("Хладилник").run()
    at.radio(key="v_c").set_value("Дизел").run()
    assert not at.exception, at.exception
    texts = " ".join(m.value for m in at.markdown)
    assert "Годишна икономия" in texts


def test_dispatch_presets_and_market_buttons():
    at = app("views/dispatch.py").run()
    at.button[2].click().run()
    at.selectbox[0].set_value("Лято, ветровит ден").run()
    assert not at.exception
    at = app("views/market.py").run()
    at.button[2].click().run()
    assert not at.exception
    assert any("Газ" in str(m.value) for m in at.metric)
