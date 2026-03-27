from __future__ import annotations

from pathlib import Path
from typing import Iterable, List

from domain.case_context import ContextFile, PackageContext, TaskCase

_ALLOWED_EXACT_FILENAMES = {
    "package.xml",
    "CMakeLists.txt",
    "setup.py",
    "setup.cfg",
}
_ALLOWED_SUFFIXES = {
    ".py",
    ".cpp",
    ".cc",
    ".cxx",
    ".c",
    ".hpp",
    ".hh",
    ".hxx",
    ".h",
    ".msg",
    ".srv",
    ".action",
    ".xml",
    ".yaml",
    ".yml",
    ".launch.py",
}
_ALLOWED_TOP_DIRS = {
    "src",
    "include",
    "launch",
    "msg",
    "srv",
    "action",
    "config",
    "params",
    "resource",
}


def _is_relevant_file(package_root: Path, file_path: Path) -> bool:
    rel = file_path.relative_to(package_root)
    rel_str = rel.as_posix()
    if rel.name in _ALLOWED_EXACT_FILENAMES:
        return True
    if any(rel_str.endswith(suffix) for suffix in _ALLOWED_SUFFIXES):
        pass
    else:
        return False

    if len(rel.parts) == 1:
        return True
    return rel.parts[0] in _ALLOWED_TOP_DIRS


def _iter_relevant_files(package_root: Path) -> Iterable[Path]:
    for path in sorted(p for p in package_root.rglob("*") if p.is_file()):
        if _is_relevant_file(package_root, path):
            yield path


def _load_context_package(package_root: Path) -> PackageContext:
    package_name = package_root.name
    files: List[ContextFile] = []
    for path in _iter_relevant_files(package_root):
        rel = path.relative_to(package_root).as_posix()
        files.append(
            ContextFile(
                package_name=package_name,
                path=rel,
                content=path.read_text(encoding="utf-8", errors="replace"),
            )
        )
    return PackageContext(package_name=package_name, files=files)


def load_task_case(case_dir: Path) -> TaskCase:
    if not case_dir.is_dir():
        raise ValueError(f"Case path is not a directory: {case_dir}")

    task_file = case_dir / "task.txt"
    if not task_file.exists():
        raise FileNotFoundError(f"task.txt not found in case directory: {case_dir}")

    description_text = task_file.read_text(encoding="utf-8", errors="replace").strip()
    package_contexts: List[PackageContext] = []

    packages_dir = case_dir / "packages"
    if packages_dir.exists():
        for pkg_dir in sorted(p for p in packages_dir.iterdir() if p.is_dir()):
            package_contexts.append(_load_context_package(pkg_dir))

    return TaskCase(
        case_name=case_dir.name,
        description_file=str(task_file),
        description_text=description_text,
        package_contexts=package_contexts,
    )
