"""Streamlit AppTest end-to-end navigation tests across all LocalBiz Connect pages."""

from __future__ import annotations

import os
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_DIR = PROJECT_ROOT / "app"


def test_all_pages_navigate_and_render_without_exceptions(tmp_path: Path) -> None:
    tmp_db = tmp_path / "apptest.db"
    os.environ["LOCALBIZ_DB_PATH"] = str(tmp_db)
    prev_cwd = os.getcwd()
    os.chdir(str(APP_DIR))
    try:
        at = AppTest.from_file(str(APP_DIR / "Home.py"), default_timeout=20)
        at.run()
        assert not at.exception, f"Exception on Home.py: {at.exception}"
        assert len(at.markdown) > 0

        subpages = [
            "pages/1_Discover.py",
            "pages/2_Shop_Profile.py",
            "pages/3_Demo_Workspace.py",
            "pages/4_Dashboard.py",
            "pages/5_Recommendations.py",
        ]
        for page in subpages:
            at.switch_page(page)
            at.run()
            assert not at.exception, f"Exception on {page}: {at.exception}"
            assert len(at.markdown) > 0

        # Verify Clear filter button on Discover does not raise StreamlitAPIException
        at.switch_page("pages/1_Discover.py")
        at.run()
        at.text_input(key="discover_q").set_value("coffee").run()
        clear_btns = [b for b in at.button if b.label == "Clear"]
        assert clear_btns, "Expected Clear button on Discover page"
        clear_btns[0].click().run()
        assert not at.exception
        assert at.text_input(key="discover_q").value == ""
    finally:
        os.chdir(prev_cwd)
        os.environ.pop("LOCALBIZ_DB_PATH", None)
