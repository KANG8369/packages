from __future__ import annotations

import json
from typing import Iterable

from langchain_core.prompts import ChatPromptTemplate

try:
    from langchain_openai import ChatOpenAI
except ImportError as e:
    raise ImportError(
        "langchain_openai is required. Install with: pip install langchain-openai"
    ) from e

from agents.coder.prompts import (
    BUILD_REPAIR_SYSTEM_PROMPT,
    INITIAL_GENERATION_SYSTEM_PROMPT,
)
from agents.coder.schemas import CoderOutput
from domain.build_result import BuildFailureEvidence
from domain.case_context import PackageContext
from domain.package_artifact import PackageArtifact


def _package_to_text(package: PackageArtifact) -> str:
    payload = {
        "package_name": package.package_name,
        "files": [{"path": f.path, "content": f.content} for f in package.files],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def _failure_to_text(failure: BuildFailureEvidence) -> str:
    return json.dumps(failure.model_dump(), ensure_ascii=False, indent=2)


def _package_contexts_to_text(package_contexts: Iterable[PackageContext]) -> str:
    payload = []
    for context in package_contexts:
        payload.append(
            {
                "package_name": context.package_name,
                "files": [
                    {"path": f.path, "content": f.content}
                    for f in context.files
                ],
            }
        )
    return json.dumps(payload, ensure_ascii=False, indent=2)


def build_coder_chain(model_name: str = "gpt-5.4-mini") -> dict:
    model = ChatOpenAI(model=model_name, temperature=0)
    structured_model = model.with_structured_output(CoderOutput)

    generate_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", INITIAL_GENERATION_SYSTEM_PROMPT),
            (
                "human",
                "DESCRIPTION:\n{description}\n\nPACKAGE CONTEXT:\n{package_context}",
            ),
        ]
    )

    repair_prompt = ChatPromptTemplate.from_messages(
        [
            ("system", BUILD_REPAIR_SYSTEM_PROMPT),
            (
                "human",
                "DESCRIPTION:\n{description}\n\nPACKAGE CONTEXT:\n{package_context}\n\nCURRENT PACKAGE:\n{current_package}\n\nBUILD FAILURE EVIDENCE:\n{build_failure}",
            ),
        ]
    )

    return {
        "generate": generate_prompt | structured_model,
        "repair": repair_prompt | structured_model,
    }


def generate_package(
    coder_chain: dict,
    description: str,
    package_contexts: list[PackageContext] | None = None,
) -> PackageArtifact:
    return coder_chain["generate"].invoke(
        {
            "description": description,
            "package_context": _package_contexts_to_text(package_contexts or []),
        }
    )


def repair_package_from_build(
    coder_chain: dict,
    description: str,
    current_package: PackageArtifact,
    build_failure: BuildFailureEvidence,
    package_contexts: list[PackageContext] | None = None,
) -> PackageArtifact:
    return coder_chain["repair"].invoke(
        {
            "description": description,
            "package_context": _package_contexts_to_text(package_contexts or []),
            "current_package": _package_to_text(current_package),
            "build_failure": _failure_to_text(build_failure),
        }
    )
