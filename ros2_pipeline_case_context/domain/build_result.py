from __future__ import annotations

from pathlib import Path
from typing import List, Optional

from pydantic import BaseModel, Field


class BuildFailureEvidence(BaseModel):
    failed_packages: List[str] = Field(default_factory=list)
    aborted_packages: List[str] = Field(default_factory=list)
    stderr_packages: List[str] = Field(default_factory=list)
    first_error_excerpt: str = ""
    summary_excerpt: str = ""
    raw_log_excerpt: str = ""


class BuildResult(BaseModel):
    success: bool
    return_code: int
    log_path: str
    workspace_path: str
    artifacts_verified: bool = False
    failure: Optional[BuildFailureEvidence] = None

    @property
    def log_file(self) -> Path:
        return Path(self.log_path)
