"""Problem records: one normalized question from a registered source."""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field, JsonValue, model_validator

from ..storage.ids import problem_id as compute_problem_id
from .base import Record, register_record
from .common import DatasetId, ProblemId, RecordProvenance, StrictBool

ProblemSplit = Literal["unassigned", "train", "validation", "test", "excluded", "external_eval"]
DISCOVERY_SPLITS = frozenset({"train", "validation", "test"})


@register_record
class ProblemRecord(Record):
    schema_name: Literal["problem"] = "problem"
    schema_version: Literal[1] = 1

    problem_id: ProblemId
    source_dataset: DatasetId
    source_revision: str = Field(min_length=1)
    source_config: Optional[str] = None
    source_split: Optional[str] = None
    original_row_id: str = Field(min_length=1)
    question: str = Field(min_length=1)
    reference_answer: Optional[str] = None
    reference_solution: Optional[str] = None
    topic: list[str] = []
    difficulty: Optional[float] = None
    difficulty_scale: Optional[str] = None
    duplicate_group_id: Optional[str] = None
    template_group_id: Optional[str] = None
    owner_experiment: Optional[str] = None
    split: ProblemSplit = "unassigned"
    protected_evaluation: StrictBool
    exclusion_reasons: list[str] = []
    source_metadata: dict[str, JsonValue] = {}
    provenance: RecordProvenance

    @model_validator(mode="after")
    def _check_split_rules(self) -> "ProblemRecord":
        expected_id = compute_problem_id(self.source_dataset, self.source_revision, self.source_config, self.source_split,
                                 self.original_row_id)
        if self.problem_id != expected_id:
            raise ValueError(f"problem_id {self.problem_id} does not match its source fields (expected {expected_id})")
        if self.protected_evaluation:
            if self.split in DISCOVERY_SPLITS:
                raise ValueError("protected evaluation problems can never enter discovery train/validation/test splits")
            if self.owner_experiment is not None:
                raise ValueError("protected evaluation problems are not owned by a discovery experiment")
        elif self.split == "external_eval":
            raise ValueError("only protected evaluation problems may be in the external_eval split")
        if self.split in DISCOVERY_SPLITS and self.duplicate_group_id is None:
            raise ValueError("problems in a discovery split need a duplicate_group_id (splits are group-disjoint)")
        if (self.split == "excluded") != bool(self.exclusion_reasons):
            raise ValueError("exclusion_reasons must be given exactly when split is 'excluded'")
        if self.difficulty is not None and self.difficulty_scale is None:
            raise ValueError("difficulty needs a difficulty_scale describing its source and direction")
        return self
