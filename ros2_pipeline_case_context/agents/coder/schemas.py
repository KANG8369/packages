from __future__ import annotations

from pydantic import BaseModel, Field

from domain.build_result import BuildFailureEvidence
from domain.package_artifact import PackageArtifact


class CoderGenerateInput(BaseModel):
    description: str = Field(...)


class CoderRepairInput(BaseModel):
    description: str = Field(...)
    current_package: PackageArtifact
    build_failure: BuildFailureEvidence


class CoderOutput(PackageArtifact):
    pass
