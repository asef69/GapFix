"""Imports every `app/<module>/models.py` so SQLAlchemy and Alembic see all tables.

New modules (from either developer) are picked up automatically; nobody needs
to edit this file or `alembic/env.py` to register tables.
"""

from __future__ import annotations

import importlib
import pkgutil

import app


def import_all_models() -> None:
    importlib.import_module("app.core.models")
    for module in pkgutil.iter_modules(app.__path__):
        if not module.ispkg:
            continue
        name = f"app.{module.name}.models"
        try:
            importlib.import_module(name)
        except ModuleNotFoundError as exc:
            if exc.name != name:
                raise
