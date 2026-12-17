"""Streamlit AppTest end-to-end UI tests covering customer, owner, and admin flows."""

from __future__ import annotations

import os
import sys
from pathlib import Path

from streamlit.testing.v1 import AppTest

PROJECT_ROOT = Path(__file__).resolve().parents[1]
APP_DIR = PROJECT_ROOT / "app"
if str(APP_DIR) not in sys.path:
    sys.path.insert(0, str(APP_DIR))


def test_14_all_pages_navigate_and_owner_flows_work(tmp_path: Path, monkeypatch) -> None:
    tmp_db = tmp_path / "apptest_v2.db"
    monkeypatch.setenv("LOCALBIZ_DB_PATH", str(tmp_db))
    monkeypatch.setenv("ADMIN_USERNAME", "test_admin")
    monkeypatch.setenv("ADMIN_PASSWORD", "AdminPass!2026")

    prev_cwd = os.getcwd()
    os.chdir(str(APP_DIR))
    try:
        # 1. Home loads cleanly with 3D hero and 0 real businesses empty state
        at = AppTest.from_file(str(APP_DIR / "Home.py"), default_timeout=20)
        at.run()
        assert not at.exception
        assert any("No approved local shops listed yet" in m.value for m in at.markdown)

        # 2. Navigate across all public & portal pages
        for page in [
            "pages/1_Discover.py",
            "pages/2_Shop_Profile.py",
            "pages/6_Register_Business.py",
            "pages/3_Owner_Portal.py",
            "pages/4_Dashboard.py",
            "pages/5_Recommendations.py",
            "pages/7_Admin.py",
        ]:
            at.switch_page(page)
            at.run()
            assert not at.exception, f"Exception on {page}: {at.exception}"

        # 3. Verify Discover Clear button works with no StreamlitAPIException
        at.switch_page("pages/1_Discover.py")
        at.run()
        at.text_input(key="discover_q").set_value("coffee").run()
        clear_btns = [b for b in at.button if b.label == "Clear"]
        assert clear_btns
        clear_btns[0].click().run()
        assert not at.exception
        assert at.text_input(key="discover_q").value == ""

        # 4. Register a real business via UI form
        at.switch_page("pages/6_Register_Business.py")
        at.run()
        at.text_input[0].set_value("Monica Test Owner")
        at.text_input[1].set_value("monica.test@local.in")
        at.text_input[2].set_value("+91 98450 99887")
        at.text_input[3].set_value("SecurePass123")
        at.text_input[4].set_value("SecurePass123")
        at.text_input[5].set_value("Namma Fresh Mart")
        at.text_input[6].set_value("Yelahanka")
        at.text_input[7].set_value("Main Road, Yelahanka")
        at.text_area[0].set_value("Fresh neighbourhood groceries and farm produce.")
        submit_reg = [b for b in at.button if "Create Owner Account" in b.label][0]
        submit_reg.click().run()
        assert not at.exception
        assert any("Pending Approval" in s.value for s in at.success)

        # 5. Admin logs in and approves the business
        at.switch_page("pages/7_Admin.py")
        at.run()
        at.text_input[0].set_value("test_admin")
        at.text_input[1].set_value("AdminPass!2026")
        [b for b in at.button if "Sign In as Administrator" in b.label][0].click().run()
        assert not at.exception
        approve_btns = [b for b in at.button if "Approve" in b.label]
        assert approve_btns
        approve_btns[0].click().run()
        assert not at.exception

        # 6. Owner logs in, views dashboard, and logs out
        at.switch_page("pages/3_Owner_Portal.py")
        at.run()
        at.text_input[0].set_value("monica.test@local.in")
        at.text_input[1].set_value("SecurePass123")
        [b for b in at.button if "Log In to Owner Dashboard" in b.label][0].click().run()
        assert not at.exception
        assert any("Approved & Live in Marketplace" in s.value for s in at.success)

        # Logout works
        [b for b in at.button if "Log Out" in b.label][0].click().run()
        assert not at.exception
        assert any("Business Owner Login" in m.value for m in at.markdown)
    finally:
        os.chdir(prev_cwd)
