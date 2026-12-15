"""Entrada da Vercel: expõe o app FastAPI de src/api (o código fica em layout src/)."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from api.main import app  # noqa: E402

__all__ = ["app"]
