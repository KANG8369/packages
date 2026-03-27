from __future__ import annotations

from typing import List

from pydantic import BaseModel, Field


class Ros2File(BaseModel):
    path: str = Field(..., description="Relative POSIX path inside the package root.")
    content: str = Field(..., description="Full UTF-8 text content of the file.")


class PackageArtifact(BaseModel):
    package_name: str = Field(..., description="ROS 2 package name.")
    files: List[Ros2File] = Field(default_factory=list)
