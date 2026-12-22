"""The scanner must open on a manipulated sample, and a clean sample must show no findings."""
from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = Path(__file__).resolve().parent.parent / "app" / "streamlit_app.py"


def test_first_screen_shows_a_hidden_instruction():
    app = AppTest.from_file(str(APP), default_timeout=60).run()
    assert not app.exception
    assert app.selectbox[0].value.startswith("manipulated")
    assert "High" in app.metric[0].value

    clean = next(o for o in app.selectbox[0].options if o.startswith("clean"))
    app.selectbox[0].set_value(clean).run()
    assert not app.exception
    assert "Low" in app.metric[0].value
