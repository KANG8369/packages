from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from orchestrators.pipeline import run_batch
from services.logger import setup_logger
from services.storage import ensure_dir, write_report


def main() -> int:
    parser = argparse.ArgumentParser(
        description="ROS 2 Package Generator (CaseLoader -> Coder -> Build -> Coder Repair)"
    )
    parser.add_argument(
        "--report",
        type=str,
        default="",
        help="Write batch results as JSON to this path",
    )
    parser.add_argument(
        "--max-attempts",
        type=int,
        default=4,
        help="Terminate after at most 4 attempts per case",
    )
    parser.add_argument(
        "--coder-model",
        type=str,
        default="gpt-5.4-mini",
        help="Model name for Coder agent",
    )
    parser.add_argument(
        "--ros-distro",
        type=str,
        default=os.environ.get("ROS_DISTRO", "humble"),
        help="ROS distro to use (default: env ROS_DISTRO or humble)",
    )
    args = parser.parse_args()

    if "OPENAI_API_KEY" not in os.environ:
        raise RuntimeError("Set OPENAI_API_KEY env variable.")

    logger = setup_logger(PROJECT_ROOT / "logs")

    description_dir = PROJECT_ROOT / "description"
    output_root = PROJECT_ROOT / "generated_ros2_packages"
    failed_root = PROJECT_ROOT / "Failed_packages"

    ensure_dir(output_root)
    ensure_dir(failed_root)

    if not description_dir.exists():
        raise RuntimeError("description/ folder not found.")

    report = run_batch(
        description_dir=description_dir,
        output_root=output_root,
        failed_root=failed_root,
        ros_distro=args.ros_distro,
        max_attempts=max(1, min(int(args.max_attempts), 4)),
        coder_model=args.coder_model,
        project_root=PROJECT_ROOT,
        logger=logger,
    )

    if args.report:
        write_report(Path(args.report), report)

    total = len(report["items"])
    ok = sum(1 for item in report["items"] if item.get("success"))
    print(f"Completed {total} case(s). Success: {ok}/{total}")
    for item in report["items"]:
        status = "OK" if item.get("success") else "FAIL"
        context_names = ",".join(item.get("context_packages", [])) or "-"
        print(
            f"- [{status}] case={item.get('case_name', '')} | task={item['description_file']} | "
            f"context={context_names} | attempts={item['attempts_used']} | "
            f"pkg={item['package_name']} | {item['last_error']}"
        )
    return 0 if ok == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
