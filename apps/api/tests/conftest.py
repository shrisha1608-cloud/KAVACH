"""Pytest configuration: explicitly opt into development mode and server-side test role allowlists."""

from __future__ import annotations

import os

os.environ.setdefault("KAVACH_ENV", "development")
os.environ.setdefault("KAVACH_ADMIN_PHONES", "+919000000001")
os.environ.setdefault("KAVACH_OPERATOR_PHONES", "+919444444444")
