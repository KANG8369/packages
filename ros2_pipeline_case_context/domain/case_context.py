from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class ContextFile(BaseModel):
    package_name: str = Field(..., description="Source package name.")
    path: str = Field(..., description="Relative POSIX path inside the context package.")
    content: str = Field(..., description="Full UTF-8 text content of the file.")


class PackageContext(BaseModel):
    package_name: str = Field(..., description="Context package name.")
    files: List[ContextFile] = Field(default_factory=list)


class TaskCase(BaseModel):
    case_name: str = Field(..., description="Directory name of the task case.")
    description_file: str = Field(..., description="Path to task.txt")
    description_text: str = Field(..., description="Task prompt text.")
    package_contexts: List[PackageContext] = Field(default_factory=list)
