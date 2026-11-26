"""Generation traces: the exact token-level record of one sampled reasoning trace.

Exact prompt and generated token ids are mandatory because activation replay must re-feed the identical sequence;
re-tokenizing text is not equivalent (boundary merges, special tokens).
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import Field, model_validator

from ..storage.ids import trace_id as compute_trace_id
from .base import Record, register_record
from .common import (
    NonNegStrictInt,
    Precision,
    ProblemId,
    RecordProvenance,
    SamplingParams,
    StrictBool,
    TokenId,
    TraceId,
    ensure_scientific_model_pins,
)

Termination = Literal["eos", "stop_sequence", "max_new_tokens", "context_limit", "error"]
TRUNCATING_TERMINATIONS = frozenset({"max_new_tokens", "context_limit"})


@register_record
class GenerationTrace(Record):
    schema_name: Literal["generation_trace"] = "generation_trace"
    schema_version: Literal[1] = 1

    trace_id: TraceId
    problem_id: ProblemId
    model_id: str = Field(min_length=1)
    model_revision: Optional[str]
    tokenizer_revision: Optional[str]
    prompt_template_id: str = Field(min_length=1)
    prompt_token_ids: list[TokenId] = Field(min_length=1)
    generated_token_ids: list[TokenId]
    generated_text: str
    sampling: SamplingParams
    seed: NonNegStrictInt
    sample_index: NonNegStrictInt
    backend: Literal["vllm", "hf_transformers", "scripted_fixture"]
    precision: Precision
    generation_length: NonNegStrictInt
    termination: Termination
    truncated: StrictBool
    runtime_seconds: Optional[float] = Field(default=None, ge=0)
    error: Optional[str] = None
    provenance: RecordProvenance

    @model_validator(mode="after")
    def _check_consistency(self) -> "GenerationTrace":
        expected_id = compute_trace_id(self.problem_id, self.model_revision, self.prompt_template_id,
                                       self.sampling.model_dump(mode="json"), self.seed, self.sample_index)
        if self.trace_id != expected_id:
            raise ValueError(f"trace_id {self.trace_id} does not match its generation fields (expected {expected_id})")
        if self.generation_length != len(self.generated_token_ids):
            raise ValueError(
                f"generation_length {self.generation_length} != len(generated_token_ids) {len(self.generated_token_ids)}"
            )
        if self.generation_length > self.sampling.max_new_tokens:
            raise ValueError("generation_length exceeds sampling.max_new_tokens")
        if self.truncated != (self.termination in TRUNCATING_TERMINATIONS):
            raise ValueError("truncated must be true exactly when termination is max_new_tokens or context_limit")
        if self.termination == "max_new_tokens" and self.generation_length != self.sampling.max_new_tokens:
            raise ValueError("termination max_new_tokens requires generation_length == sampling.max_new_tokens")
        if (self.termination == "error") != (self.error is not None):
            raise ValueError("error text must be present exactly when termination is 'error'")
        namespace = self.provenance.namespace
        if self.backend == "scripted_fixture" and not self.provenance.synthetic:
            raise ValueError("scripted_fixture traces must be marked synthetic")
        if namespace == "scientific" and self.backend == "scripted_fixture":
            raise ValueError("scientific traces must come from a real generation backend")
        ensure_scientific_model_pins(
            namespace, model_revision=self.model_revision, tokenizer_revision=self.tokenizer_revision
        )
        return self

    @property
    def full_token_ids(self) -> list[int]:
        return [*self.prompt_token_ids, *self.generated_token_ids]
