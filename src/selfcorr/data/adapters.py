"""Registry of dataset adapters.

An adapter converts one upstream layout into :class:`selfcorr.contracts.ProblemRecord`. Several datasets share an
adapter when their layout is the same (``hf_qa`` = plain question/answer columns). Every dataset config names its
adapter, and the configuration registry rejects unknown names, so adding a dataset is a config change plus, only
when the layout is new, one adapter.

Stage 1 registers the adapters and their contracts but implements none of them: loading rows requires the
``data`` extra and real bounded-sample validation (roadmap stage 1).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, NoReturn

from ..errors import ConfigError, StageNotImplementedError

if TYPE_CHECKING:  # pragma: no cover
    from ..config.schema import DatasetConfig


@dataclass(frozen=True)
class AdapterSpec:
    name: str
    source_kind: str
    description: str
    implemented: bool = False
    roadmap_stage: int = 1


ADAPTERS: dict[str, AdapterSpec] = {
    spec.name: spec
    for spec in (
        AdapterSpec("hf_qa", "huggingface", "Question/answer columns mapped directly through fields."),
        AdapterSpec("hf_gsm8k", "huggingface", "GSM8K: final answer after the last '#### ' marker."),
        AdapterSpec("hf_s1_metadata", "huggingface", "s1: reference answer inside a Python-literal 'metadata' string."),
        AdapterSpec("hf_deepscaler_csv", "huggingface", "DeepScaleR Difficulty: single CSV file of one config."),
        AdapterSpec(
            "hf_alpaca_prompt_completion", "huggingface", "MathScaleQA: Alpaca-wrapped prompt, answer in completion."
        ),
        AdapterSpec("hf_openmathreasoning", "huggingface", "OpenMathReasoning: group solution rows into problems."),
        AdapterSpec("hf_lemma_instruction", "huggingface", "LEMMA: instruction/output trajectories."),
        AdapterSpec("evalplus_humaneval", "huggingface", "HumanEval+: prompts; grading only via sandboxed EvalPlus."),
        AdapterSpec("reasoning_gym", "procedural", "Reasoning Gym: items generated from (generator, config, seed)."),
    )
}


def get_adapter(name: str) -> AdapterSpec:
    try:
        return ADAPTERS[name]
    except KeyError:
        raise ConfigError(f"unknown dataset adapter {name!r}; registered: {sorted(ADAPTERS)}") from None


def load_problems(dataset: "DatasetConfig", **_: object) -> NoReturn:
    """Load problem records for ``dataset``. Not implemented in Stage 1."""
    spec = get_adapter(dataset.adapter)
    raise StageNotImplementedError(
        f"dataset adapter {spec.name!r} for {dataset.id!r} is not implemented yet "
        f"(roadmap stage {spec.roadmap_stage}: real dataset adapters and bounded sample validation)"
    )
