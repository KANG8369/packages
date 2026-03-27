from __future__ import annotations

import re

from domain.build_result import BuildFailureEvidence

FAILED_RE = re.compile(r"^Failed\s+<<<\s+([^\s]+)", re.MULTILINE)
ABORTED_RE = re.compile(r"^Aborted\s+<<<\s+([^\s]+)", re.MULTILINE)
STDERR_RE = re.compile(r"^--- stderr:\s+([^\s]+)", re.MULTILINE)
SUMMARY_RE = re.compile(r"Summary:.*", re.DOTALL)


def _extract_first_error_excerpt(log_text: str) -> str:
    markers = ["CMake Error", "fatal error:", " error:", "ModuleNotFoundError", "ImportError"]
    lines = log_text.splitlines()
    for idx, line in enumerate(lines):
        if any(marker in line for marker in markers):
            block = [line]
            for next_line in lines[idx + 1 : idx + 12]:
                if re.match(r"^(---|Failed\s+<<<|Aborted\s+<<<|Summary:)", next_line):
                    break
                block.append(next_line)
            return "\n".join(block).strip()
    return ""


def parse_build_log(log_text: str, max_excerpt_chars: int = 12000) -> BuildFailureEvidence:
    failed_packages = FAILED_RE.findall(log_text)
    aborted_packages = ABORTED_RE.findall(log_text)
    stderr_packages = STDERR_RE.findall(log_text)
    summary_match = SUMMARY_RE.search(log_text)
    summary_excerpt = summary_match.group(0).strip() if summary_match else ""
    excerpt = log_text[-max_excerpt_chars:] if len(log_text) > max_excerpt_chars else log_text

    return BuildFailureEvidence(
        failed_packages=failed_packages,
        aborted_packages=aborted_packages,
        stderr_packages=stderr_packages,
        first_error_excerpt=_extract_first_error_excerpt(log_text),
        summary_excerpt=summary_excerpt,
        raw_log_excerpt=excerpt,
    )
