#!/usr/bin/env python3
from __future__ import annotations

import json
import os
import subprocess
from collections import defaultdict
from pathlib import Path

N_RUNS = 5


def run_once(run_idx: int) -> Path:
    report_dir = Path("reports")
    report_dir.mkdir(exist_ok=True)
    report_path = report_dir / f"run_{run_idx:02d}.json"

    env = os.environ.copy()
    cmd = ["python3", "-m", "app.main", "--report", str(report_path)]
    proc = subprocess.run(cmd, env=env)

    if proc.returncode != 0 and not report_path.exists():
        report_path.write_text(
            json.dumps({"fatal_error": f"main.py exited with code {proc.returncode}", "items": []}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
    return report_path


def summarize(report_paths):
    stats = defaultdict(lambda: {"successes": 0, "flags": [], "attempts": []})
    for rp in report_paths:
        data = json.loads(Path(rp).read_text(encoding="utf-8"))
        for it in data.get("items", []):
            desc = it.get("case_name", it.get("description_file", "UNKNOWN"))
            success = bool(it.get("success", False))
            attempts = it.get("attempts_used", None)
            stats[desc]["successes"] += int(success)
            stats[desc]["flags"].append(success)
            stats[desc]["attempts"].append(attempts)

    headers = ["case", "success"] + [f"run{i}" for i in range(1, N_RUNS + 1)]
    rows = []
    for desc in sorted(stats.keys()):
        flags = stats[desc]["flags"]
        attempts = stats[desc]["attempts"]
        cells = []
        for ok, a in zip(flags, attempts):
            cells.append(str(a) if ok else f"F({a})")
        while len(cells) < N_RUNS:
            cells.append("-")
        rows.append([desc, f"{stats[desc]['successes']}/{len(flags)}", *cells[:N_RUNS]])

    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], len(str(cell)))

    def fmt(row):
        return "| " + " | ".join(str(c).ljust(widths[i]) for i, c in enumerate(row)) + " |"

    print(fmt(headers))
    print("|" + "|".join("-" * (w + 2) for w in widths) + "|")
    for row in rows:
        print(fmt(row))


def main():
    report_paths = [run_once(i) for i in range(1, N_RUNS + 1)]
    summarize(report_paths)


if __name__ == "__main__":
    main()
