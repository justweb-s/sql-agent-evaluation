from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass(slots=True)
class BenchmarkExample:
    id: str
    question: str
    expected_answer: str
    category: str
    difficulty: Optional[str] = None
    expected_sql: Optional[str] = None
    expected_result: Optional[str] = None


@dataclass(slots=True)
class AgentResult:
    agent_type: str
    question: str
    final_answer: str
    success: bool
    error: Optional[str]
    latency_seconds: float
    sql_query: Optional[str]
    raw_result: Optional[str]
    intermediate_steps: int


@dataclass(slots=True)
class EvaluationResult:
    correctness: int
    judge_reasoning: str


@dataclass(slots=True)
class BenchmarkRow:
    example_id: str
    category: str
    difficulty: Optional[str]
    agent_type: str
    question: str
    expected_answer: str
    expected_sql: Optional[str]
    expected_result: Optional[str]
    predicted_answer: str
    evaluation_mode: str
    correctness: int
    judge_reasoning: str
    success: bool
    latency_seconds: float
    sql_query: Optional[str]
    raw_result: Optional[str]
    intermediate_steps: int
    error_type: Optional[str]
    error: Optional[str]
