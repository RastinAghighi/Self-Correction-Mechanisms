"""Where a reasoning trace that enters annotation came from (Stage 5B).

Three origins are kept apart:

* ``natural_discovery``: a :class:`~selfcorr.contracts.trace.GenerationTrace` from the seven discovery experiments,
  generated without any intervention (D-036). Only these count toward the D-005 collection quotas.
* ``intervention``: a trace produced under a token-level reasoning intervention (for example periodic insertion or
  entropy-gated waiting, implemented by a separate team). It can be annotated with the same contracts, but its
  intervention provenance is preserved and it never enters the natural quotas.
* ``external``: an :class:`~selfcorr.contracts.external_annotation.ExternalAnnotationRecord` (PRM800K, ProcessBench,
  ReasoningFlow). External text is never presented as DeepSeek-8B output and has no subject-model token ids.

Intervention metadata is hidden from blinded human tasks (``annotation.human.tasks``); text that an intervention
inserted into the trace stays visible, because removing it would change the annotated text.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field, JsonValue, model_validator

from .base import ContractModel
from .common import NonNegStrictInt, PosStrictInt, TraceId

SourceKind = Literal["natural_discovery", "intervention", "external"]


class InsertedSpan(ContractModel):
    """Generated-text characters ``[char_start, char_end)`` inserted by the intervention (not sampled)."""

    char_start: NonNegStrictInt
    char_end: PosStrictInt

    @model_validator(mode="after")
    def _check(self) -> "InsertedSpan":
        if self.char_end <= self.char_start:
            raise ValueError("inserted spans are non-empty")
        return self


class InterventionProvenance(ContractModel):
    intervention_id: str = Field(min_length=1)
    condition: str = Field(min_length=1)            # e.g. "periodic_insertion", "entropy_gated_wait", "control"
    method: str = Field(min_length=1)
    parameters: dict[str, JsonValue] = {}
    implementation_repo: Optional[str] = None
    implementation_revision: Optional[str] = None
    paired_natural_trace_id: Optional[TraceId] = None
    inserted_spans: list[InsertedSpan] = []


class ReasoningSource(ContractModel):
    source_kind: SourceKind
    trace_id: Optional[TraceId] = None
    external_record_id: Optional[str] = None
    experiment_id: Optional[str] = None
    intervention: Optional[InterventionProvenance] = None

    @model_validator(mode="after")
    def _check(self) -> "ReasoningSource":
        if self.source_kind == "external":
            if self.external_record_id is None or self.trace_id is not None or self.intervention is not None:
                raise ValueError("external sources name an external_record_id only (no trace id, no intervention)")
        else:
            if self.trace_id is None or self.external_record_id is not None:
                raise ValueError(f"{self.source_kind} sources name a generation trace_id")
            if (self.source_kind == "intervention") != (self.intervention is not None):
                raise ValueError("intervention provenance is given exactly for intervention sources")
        return self

    @property
    def counts_toward_natural_quotas(self) -> bool:
        return self.source_kind == "natural_discovery"
