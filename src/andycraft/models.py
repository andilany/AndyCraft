from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from pathlib import Path


class RuleSeverity(StrEnum):
    REQUIRED = "required"
    PREFERRED = "preferred"
    CONDITIONAL = "conditional"
    OPTIONAL = "optional"
    USER_DECISION = "user_decision"

    @property
    def rank(self) -> int:
        return {
            RuleSeverity.REQUIRED: 50,
            RuleSeverity.PREFERRED: 40,
            RuleSeverity.USER_DECISION: 40,
            RuleSeverity.CONDITIONAL: 30,
            RuleSeverity.OPTIONAL: 20,
        }[self]


class DetectionConfidence(StrEnum):
    DETECTED = "detected"
    PROBABLE = "probable"
    NOT_DETECTED = "not_detected"


class ContextMode(StrEnum):
    FULL = "full"
    COMPACT = "compact"


class SelectionMode(StrEnum):
    MINIMAL = "minimal"
    BALANCED = "balanced"
    STRICT = "strict"
    CUSTOM = "custom"


@dataclass(frozen=True, slots=True)
class RuleDocument:
    id: str
    title: str
    severity: RuleSeverity
    scopes: tuple[str, ...]
    path: str
    body: str
    version: str = "1.0.0"
    description: str = ""
    rationale: str = ""
    category: str = "engineering"
    tags: tuple[str, ...] = ()
    sources: tuple[str, ...] = ()
    source_type: str = "project"
    evidence_level: str = "project_policy"
    supported_harnesses: tuple[str, ...] = ("*",)
    supported_models: tuple[str, ...] = ("*",)
    activation: str = "selected"
    conflicts: tuple[str, ...] = ()
    dependencies: tuple[str, ...] = ()
    supersedes: tuple[str, ...] = ()
    native_behavior: tuple[str, ...] = ()
    status: str = "active"
    last_verified_at: str = ""
    review_after: str = ""

    @property
    def estimated_tokens(self) -> int:
        return (len(self.body.encode("utf-8")) + 3) // 4


@dataclass(frozen=True, slots=True)
class ProfileDefinition:
    name: str
    description: str
    extends: tuple[str, ...]
    modules: tuple[str, ...]


@dataclass(frozen=True, slots=True)
class Detection:
    key: str
    confidence: DetectionConfidence
    evidence: tuple[str, ...] = ()


@dataclass(slots=True)
class ProjectManifest:
    version: int = 1
    profile: str = "python-backend"
    rules_version: str = ""
    ides: list[str] | None = None
    language: dict[str, bool] = field(default_factory=dict)
    backend: dict[str, bool] = field(default_factory=dict)
    data: dict[str, bool] = field(default_factory=dict)
    messaging: dict[str, bool] = field(default_factory=dict)
    security: dict[str, bool] = field(default_factory=dict)
    frontend: dict[str, bool | str] = field(default_factory=dict)
    ml: dict[str, bool] = field(default_factory=dict)
    infrastructure: dict[str, bool] = field(default_factory=dict)
    extra_profiles: list[str] = field(default_factory=list)
    include_modules: list[str] = field(default_factory=list)
    exclude_modules: list[str] = field(default_factory=list)
    context_mode: ContextMode = ContextMode.FULL
    always_modules: list[str] = field(default_factory=list)
    max_context_bytes: int | None = None
    max_context_tokens: int | None = None
    selection_mode: SelectionMode = SelectionMode.BALANCED
    models: list[str] = field(default_factory=list)
    scopes: list[str] = field(default_factory=list)
    pins: dict[str, str] = field(default_factory=dict)
    progress_seconds: int = 60
    # Local precondition for an edit. Never serialize it as a TOML setting.
    source_digest: str | None = field(default=None, compare=False, repr=False)


@dataclass(frozen=True, slots=True)
class EffectiveRules:
    modules: tuple[str, ...]
    rules: tuple[RuleDocument, ...]
    sources: Mapping[str, str]
    on_demand: tuple[RuleDocument, ...] = ()
    excluded: Mapping[str, str] = field(default_factory=dict)


@dataclass(frozen=True, slots=True)
class PlannedWrite:
    path: Path
    content: str
    changed: bool
    expected_digest: str | None = None


@dataclass(frozen=True, slots=True)
class PlannedDelete:
    path: Path
    changed: bool
    expected_digest: str | None = None


@dataclass(frozen=True, slots=True)
class DoctorFinding:
    level: str
    code: str
    message: str


@dataclass(frozen=True, slots=True)
class SyncResult:
    writes: tuple[PlannedWrite, ...]
    selected_profiles: tuple[str, ...]
    detections: tuple[Detection, ...] = ()
    warnings: tuple[str, ...] = ()
    deletes: tuple[PlannedDelete, ...] = ()

    @property
    def changed(self) -> bool:
        return any(write.changed for write in self.writes) or any(
            delete.changed for delete in self.deletes
        )
