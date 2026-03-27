"""Workspace materialization and package snapshot helpers."""

from __future__ import annotations

import shutil
from pathlib import Path, PurePosixPath

from domain.package_artifact import PackageArtifact, Ros2File


def _safe_join(pkg_root: Path, rel_posix_path: str) -> Path:
    if not rel_posix_path:
        raise ValueError("Empty file path in model output")

    p = PurePosixPath(rel_posix_path)
    if p.is_absolute():
        raise ValueError(f"Absolute paths are not allowed: {rel_posix_path}")
    if any(part == ".." for part in p.parts):
        raise ValueError(f"Path traversal is not allowed: {rel_posix_path}")

    candidate = (pkg_root / Path(*p.parts)).resolve()
    pkg_root_resolved = pkg_root.resolve()
    if pkg_root_resolved not in candidate.parents and candidate != pkg_root_resolved:
        raise ValueError(f"Path escapes package root: {rel_posix_path}")
    return candidate


def materialize_ros2_workspace(spec: PackageArtifact, output_root: Path) -> Path:
    pkg_name = (spec.package_name or "").strip()
    if not pkg_name:
        raise ValueError("Empty package_name from model output.")

    ws_root = (output_root / pkg_name).resolve()
    pkg_root = ws_root / "src" / pkg_name

    if ws_root.exists():
        shutil.rmtree(ws_root)

    pkg_root.mkdir(parents=True, exist_ok=True)

    for f in spec.files:
        fp = _safe_join(pkg_root, f.path)
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text(f.content, encoding="utf-8")

    (ws_root / "build_logs").mkdir(parents=True, exist_ok=True)
    return ws_root


def snapshot_package_artifact(ws_root: Path, package_name: str) -> PackageArtifact:
    pkg_root = ws_root / "src" / package_name
    if not pkg_root.exists():
        raise FileNotFoundError(f"Package root not found: {pkg_root}")

    files = []
    for path in sorted(p for p in pkg_root.rglob("*") if p.is_file()):
        rel = path.relative_to(pkg_root).as_posix()
        files.append(
            Ros2File(path=rel, content=path.read_text(encoding="utf-8", errors="replace"))
        )
    return PackageArtifact(package_name=package_name, files=files)
