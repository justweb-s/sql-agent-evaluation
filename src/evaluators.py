from __future__ import annotations

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from src.prompts import get_evaluator_prompt
from src.schemas import EvaluationResult


def build_judge_llm(model_name: str) -> ChatOpenAI:
    return ChatOpenAI(model=model_name, temperature=0)


def _parse_evaluator_output(text: str) -> EvaluationResult:
    score = 0
    reason = "Evaluator output could not be parsed."

    for line in text.splitlines():
        normalized = line.strip()
        if normalized.lower().startswith("score="):
            value = normalized.split("=", 1)[1].strip()
            score = 1 if value == "1" else 0
        elif normalized.lower().startswith("reason="):
            reason = normalized.split("=", 1)[1].strip() or reason

    return EvaluationResult(correctness=score, judge_reasoning=reason)


def evaluate_answer(
    question: str,
    expected_answer: str,
    predicted_answer: str,
    judge_model_name: str,
    judge_llm=None,
) -> EvaluationResult:
    llm = judge_llm or build_judge_llm(judge_model_name)
    prompt = get_evaluator_prompt().format(
        question=question,
        expected=expected_answer,
        predicted=predicted_answer,
    )
    response = llm.invoke([
        SystemMessage(content="You evaluate question answering correctness."),
        HumanMessage(content=prompt),
    ])
    return _parse_evaluator_output(response.content)


def safe_evaluate_answer(
    question: str,
    expected_answer: str,
    predicted_answer: str,
    judge_model_name: str,
    judge_llm=None,
) -> EvaluationResult:
    if not predicted_answer.strip():
        return EvaluationResult(correctness=0, judge_reasoning="The agent did not return an answer.")

    try:
        return evaluate_answer(
            question=question,
            expected_answer=expected_answer,
            predicted_answer=predicted_answer,
            judge_model_name=judge_model_name,
            judge_llm=judge_llm,
        )
    except Exception as exc:
        return EvaluationResult(correctness=0, judge_reasoning=f"Evaluation failed: {exc}")
