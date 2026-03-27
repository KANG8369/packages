from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List
import logging

from agents.coder.agent import (
    build_coder_chain,
    generate_package,
    repair_package_from_build,
)
from domain.case_context import TaskCase
from domain.package_artifact import PackageArtifact
from services.build import build_workspace
from services.case_loader import load_task_case
from services.storage import move_failed_workspace
from services.workspace import materialize_ros2_workspace


def run_one_case(
    *,
    coder_chain: dict,
    task_case: TaskCase,
    output_root: Path,
    failed_root: Path,
    ros_distro: str,
    max_attempts: int,
    project_root: Path,
    logger: logging.Logger,
) -> Dict[str, Any]:
    item: Dict[str, Any] = {
        "case_name": task_case.case_name,
        "description_file": Path(task_case.description_file).name,
        "success": False,
        "attempts_used": 0,
        "package_name": "",
        "workspace_path": "",
        "log_path": "",
        "last_error": "",
        "context_packages": [ctx.package_name for ctx in task_case.package_contexts],
    }

    logger.info("============================================================")
    logger.info("Starting case: %s", task_case.case_name)
    logger.info("Task file: %s", task_case.description_file)
    if task_case.package_contexts:
        logger.info(
            "Loaded %d context package(s): %s",
            len(task_case.package_contexts),
            ", ".join(ctx.package_name for ctx in task_case.package_contexts),
        )
    else:
        logger.info("No context packages provided for case: %s", task_case.case_name)

    if not task_case.description_text:
        item["last_error"] = "Empty description"
        logger.warning("Skipping empty task.txt for case: %s", task_case.case_name)
        return item

    current_package: PackageArtifact | None = None
    build_result = None

    for attempt in range(1, max_attempts + 1):
        item["attempts_used"] = attempt
        logger.info(
            "[Attempt %d/%d] %s",
            attempt,
            max_attempts,
            "Generating package" if current_package is None else "Repairing package",
        )

        try:
            if current_package is None:
                current_package = generate_package(
                    coder_chain,
                    task_case.description_text,
                    task_case.package_contexts,
                )
            else:
                assert build_result is not None and build_result.failure is not None
                current_package = repair_package_from_build(
                    coder_chain,
                    task_case.description_text,
                    current_package,
                    build_result.failure,
                    task_case.package_contexts,
                )
        except Exception as e:
            item["last_error"] = f"Coder failed: {e}"
            logger.exception("Coder stage failed for case %s", task_case.case_name)
            return item

        item["package_name"] = current_package.package_name
        logger.info("Package name: %s", current_package.package_name)

        try:
            ws_root = materialize_ros2_workspace(current_package, output_root=output_root)
        except Exception as e:
            item["last_error"] = f"Workspace writing failed: {e}"
            logger.exception("Workspace materialization failed for case %s", task_case.case_name)
            return item

        item["workspace_path"] = str(ws_root)
        logger.info("Workspace materialized: %s", ws_root)

        try:
            build_result = build_workspace(
                ws_root=ws_root,
                package_name=current_package.package_name,
                ros_distro=ros_distro,
                project_root=project_root,
            )
        except Exception as e:
            item["last_error"] = f"Build execution failed: {e}"
            logger.exception("Build service failed for case %s", task_case.case_name)
            return item

        item["log_path"] = build_result.log_path
        logger.info("Build log: %s", build_result.log_path)

        if build_result.success and build_result.artifacts_verified:
            item["success"] = True
            item["last_error"] = ""
            logger.info("Build SUCCESS for %s", current_package.package_name)
            return item

        if build_result.success and not build_result.artifacts_verified:
            logger.error("Build returned success but expected install artifacts were not found.")

        if build_result.failure:
            logger.error(
                "Build FAILED (rc=%s) | failed=%s | aborted=%s",
                build_result.return_code,
                build_result.failure.failed_packages,
                build_result.failure.aborted_packages,
            )
            if build_result.failure.first_error_excerpt:
                logger.error("First error excerpt:\n%s", build_result.failure.first_error_excerpt[:1000])
        else:
            logger.error("Build FAILED (rc=%s) with no parsed failure evidence.", build_result.return_code)

        if ws_root.exists():
            moved = move_failed_workspace(ws_root, failed_root)
            item["workspace_path"] = str(moved)
            moved_log = moved / "build_logs" / "build.txt"
            if moved_log.exists():
                item["log_path"] = str(moved_log)
            logger.info("Moved failed workspace to: %s", moved)

        failure_summary = (
            build_result.failure.first_error_excerpt
            if build_result and build_result.failure and build_result.failure.first_error_excerpt
            else "Unknown build failure"
        )
        item["last_error"] = (
            f"Build failed (attempt {attempt}/{max_attempts}, rc={build_result.return_code}). "
            f"First error: {failure_summary[:500]}"
        )

        if attempt >= max_attempts:
            logger.error("Max attempts reached for case %s", task_case.case_name)
            return item

    return item


def run_batch(
    *,
    description_dir: Path,
    output_root: Path,
    failed_root: Path,
    ros_distro: str,
    max_attempts: int,
    coder_model: str,
    project_root: Path,
    logger: logging.Logger,
) -> Dict[str, Any]:
    case_dirs: List[Path] = sorted(p for p in description_dir.iterdir() if p.is_dir())
    if not case_dirs:
        logger.warning("No case directories found in %s", description_dir)
        return {
            "pipeline": "Coder -> Build -> Coder(repair)",
            "ros_distro": ros_distro,
            "max_attempts": max_attempts,
            "items": [],
        }

    logger.info("Found %d case directorie(s) in %s", len(case_dirs), description_dir)
    coder_chain = build_coder_chain(model_name=coder_model)

    items: List[Dict[str, Any]] = []
    for case_dir in case_dirs:
        try:
            task_case = load_task_case(case_dir)
        except Exception as e:
            logger.exception("Failed to load case directory: %s", case_dir)
            items.append(
                {
                    "case_name": case_dir.name,
                    "description_file": "task.txt",
                    "success": False,
                    "attempts_used": 0,
                    "package_name": "",
                    "workspace_path": "",
                    "log_path": "",
                    "last_error": f"Case loading failed: {e}",
                    "context_packages": [],
                }
            )
            continue

        items.append(
            run_one_case(
                coder_chain=coder_chain,
                task_case=task_case,
                output_root=output_root,
                failed_root=failed_root,
                ros_distro=ros_distro,
                max_attempts=max_attempts,
                project_root=project_root,
                logger=logger,
            )
        )

    ok = sum(1 for item in items if item.get("success"))
    logger.info("============================================================")
    logger.info("Completed batch: %d/%d succeeded", ok, len(items))

    return {
        "pipeline": "CaseLoader -> Coder -> Build -> Coder(repair) [max 4 attempts by default]",
        "ros_distro": ros_distro,
        "max_attempts": max_attempts,
        "items": items,
    }
