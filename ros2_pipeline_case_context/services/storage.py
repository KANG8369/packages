from __future__ import annotations

import json
import shutil
from datetime import datetime
from pathlib import Path
from typing import Any, Dict


def ensure_dir(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def move_failed_workspace(ws_root: Path, failed_root: Path) -> Path:
    ensure_dir(failed_root)
    ts = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
    dst = failed_root / f"{ws_root.name}__{ts}"
    i = 1
    while dst.exists():
        dst = failed_root / f"{ws_root.name}__{ts}__{i}"
        i += 1
    shutil.move(str(ws_root), str(dst))
    return dst


def write_report(path: Path, payload: Dict[str, Any]) -> None:
    ensure_dir(path.parent)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
