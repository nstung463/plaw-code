from __future__ import annotations

import shutil
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import _pytest.pathlib
import pytest


_original_cleanup_dead_symlinks = _pytest.pathlib.cleanup_dead_symlinks


def _safe_cleanup_dead_symlinks(root):  # type: ignore[no-untyped-def]
    try:
        _original_cleanup_dead_symlinks(root)
    except PermissionError:
        return


_pytest.pathlib.cleanup_dead_symlinks = _safe_cleanup_dead_symlinks


@pytest.fixture
def tmp_path() -> Iterator[Path]:
    root = Path(r"C:\Users\Admin\.codex\memories\plaw-code-test-tmp")
    root.mkdir(parents=True, exist_ok=True)
    path = root / str(uuid4())
    path.mkdir(parents=True, exist_ok=False)
    try:
        yield path
    finally:
        shutil.rmtree(path, ignore_errors=True)
