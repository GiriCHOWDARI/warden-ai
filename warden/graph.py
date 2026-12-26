"""LangGraph wiring: Ingest -> {Review, TestGen, Security(static+cve->triage)}
(parallel) -> Aggregator. This is the only file that knows the pipeline shape;
every node function depends on interfaces injected at the composition root
(see api/main.py), never on concrete LLM/scanner classes (DIP).
See docs/HLD.md "Pipeline" for the diagram this implements."""
from __future__ import annotations

from typing import TypedDict

from langgraph.graph import END, StateGraph

from warden.agents.aggregator import aggregate
from warden.agents.review_agent import ReviewAgent
from warden.agents.security.dependency_scanner import DependencyCveScanner
from warden.agents.security.static_scanner import StaticPatternScanner
from warden.agents.security.triage_agent import SecurityTriageAgent
from warden.agents.test_gen import LLMTestGenerator
from warden.core.interfaces import LLMClient
from warden.core.models import CodeContext, Job, ReviewResult, SecurityReport, TestSuiteResult
from warden.core.registry import ScannerRegistry


class WardenState(TypedDict, total=False):
    job_id: str
    ctx: CodeContext
    requirements_ctx: CodeContext | None
    review: ReviewResult
    tests: TestSuiteResult
    security: SecurityReport
    job: Job


def build_graph(llm: LLMClient):
    review_agent = ReviewAgent(llm)
    test_generator = LLMTestGenerator(llm)
    triage_agent = SecurityTriageAgent(llm)
    registry = ScannerRegistry().register(StaticPatternScanner()).register(DependencyCveScanner())

    def ingest(state: WardenState) -> WardenState:
        return state  # ctx is already populated by the caller; placeholder for future parsing.

    def review_node(state: WardenState) -> WardenState:
        return {"review": review_agent.review(state["ctx"])}

    def test_gen_node(state: WardenState) -> WardenState:
        return {"tests": test_generator.generate(state["ctx"])}

    def security_node(state: WardenState) -> WardenState:
        raw = registry.scan_all(state["ctx"])
        req_ctx = state.get("requirements_ctx")
        if req_ctx is not None:
            raw.extend(registry.scan_all(req_ctx))
        return {"security": triage_agent.triage(state["ctx"], raw)}

    def aggregator_node(state: WardenState) -> WardenState:
        job = aggregate(state["job_id"], state["review"], state["tests"], state["security"])
        return {"job": job}

    builder = StateGraph(WardenState)
    builder.add_node("ingest", ingest)
    builder.add_node("review", review_node)
    builder.add_node("test_gen", test_gen_node)
    builder.add_node("security", security_node)
    builder.add_node("aggregate", aggregator_node)

    builder.set_entry_point("ingest")
    builder.add_edge("ingest", "review")
    builder.add_edge("ingest", "test_gen")
    builder.add_edge("ingest", "security")
    builder.add_edge("review", "aggregate")
    builder.add_edge("test_gen", "aggregate")
    builder.add_edge("security", "aggregate")
    builder.add_edge("aggregate", END)

    return builder.compile()
