"""Versioned, validated data contracts for every persisted research artifact."""

from .activation import ActivationRecord
from .annotation import AnnotationRecord, CorrectionEvent, FinalAnswerCheck, JudgeProvenance, TextSpan
from .base import MIGRATIONS, RECORD_TYPES, Record, load_record, register_migration, register_record
from .common import RecordProvenance, SamplingParams, StorageRef
from .dataset_manifest import DatasetManifest, ShardEntry
from .evaluation import ComputeInfo, EvaluationRecord, SteeringSpec
from .io import read_json_record, read_jsonl, read_jsonl_collect, write_json_record, write_jsonl
from .manifest import GateEntry, GitState, ModelRef, RunManifest, StageEntry
from .probe import Normalization, ProbeRecord, Regularization
from .problem import ProblemRecord
from .trace import GenerationTrace

__all__ = [
    "ActivationRecord",
    "AnnotationRecord",
    "ComputeInfo",
    "CorrectionEvent",
    "DatasetManifest",
    "ShardEntry",
    "EvaluationRecord",
    "FinalAnswerCheck",
    "GateEntry",
    "GenerationTrace",
    "GitState",
    "JudgeProvenance",
    "MIGRATIONS",
    "ModelRef",
    "Normalization",
    "ProbeRecord",
    "ProblemRecord",
    "RECORD_TYPES",
    "Record",
    "RecordProvenance",
    "Regularization",
    "RunManifest",
    "SamplingParams",
    "StageEntry",
    "SteeringSpec",
    "StorageRef",
    "TextSpan",
    "load_record",
    "read_json_record",
    "read_jsonl",
    "read_jsonl_collect",
    "register_migration",
    "register_record",
    "write_json_record",
    "write_jsonl",
]
