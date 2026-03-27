from __future__ import annotations

import subprocess
from pathlib import Path

from domain.build_result import BuildResult
from services.build_parser import parse_build_log


def _artifacts_verified(ws_root: Path, package_name: str) -> bool:
    install_root = ws_root / "install"
    if not install_root.exists():
        return False
    expected_paths = [
        install_root / package_name,
        install_root / "share" / package_name,
        install_root / "lib" / package_name,
    ]
    return any(p.exists() for p in expected_paths)


def read_build_log(path: Path, max_chars: int = 40000) -> str:
    if not path.exists():
        return f"(log file not found: {path})"
    text = path.read_text(encoding="utf-8", errors="replace")
    max_chars = max(1000, int(max_chars))
    if len(text) > max_chars:
        return f"[NOTE] Log truncated to last {max_chars} characters.\n\n" + text[-max_chars:]
    return text


def build_workspace(
    ws_root: Path,
    package_name: str,
    ros_distro: str,
    project_root: Path,
) -> BuildResult:
    script = project_root / "scripts" / "build_ros2_ws.sh"
    if not script.exists():
        raise RuntimeError(f"Build script not found: {script}")

    log_file = ws_root / "build_logs" / "build.txt"
    proc = subprocess.run(
        ["bash", str(script), str(ws_root), ros_distro],
        text=True,
        cwd=str(project_root),
    )

    success = proc.returncode == 0
    artifacts_verified = _artifacts_verified(ws_root, package_name) if success else False
    failure = None if success else parse_build_log(read_build_log(log_file))

    return BuildResult(
        success=success,
        return_code=proc.returncode,
        log_path=str(log_file),
        workspace_path=str(ws_root),
        artifacts_verified=artifacts_verified,
        failure=failure,
    )
