"""Pytest configuration: explicitly opt into development mode and server-side test role allowlists."""

from __future__ import annotations

import os
import tempfile

os.environ.setdefault("KAVACH_ENV", "development")
os.environ.setdefault("KAVACH_ADMIN_PHONES", "+919000000001")
os.environ.setdefault("KAVACH_OPERATOR_PHONES", "+919444444444")
os.environ.setdefault("KAVACH_DATABASE_URL", f"sqlite:///{tempfile.gettempdir()}/kavach_pytest.db")
