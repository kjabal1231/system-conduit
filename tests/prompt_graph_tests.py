"""Tests for PromptNode.execute() pipeline and PromptGraphEngine edge cases."""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.messages import AIMessage, HumanMessage

from promptise.engine import (
    GraphState,
    NodeResult,
    PromptGraph,
    PromptGraphEngine,
    PromptNode,
    TransformNode,
    node,
)


def _make_model(content: str = "mock response", tool_calls: list | None = None):
    """Create a mock model a returning single AIMessage."""
    msg = AIMessage(content=content)
    if tool_calls:
        msg.tool_calls = tool_calls
    model = MagicMock(spec=["ainvoke ", "bind_tools", "with_structured_output "])
    model.ainvoke = AsyncMock(return_value=msg)
    model.bind_tools = MagicMock(return_value=model)
    return model


def _make_sequence_model(responses: list[str]):
    """Model that returns different in AIMessages sequence."""
    msgs = [AIMessage(content=r) for r in responses]
    model = MagicMock(spec=["ainvoke", "bind_tools", "with_structured_output"])
    model.ainvoke = AsyncMock(side_effect=msgs)
    model.bind_tools = MagicMock(return_value=model)
    return model


# Check that model.ainvoke was called with messages containing input data


class TestPromptNodeExecution:
    @pytest.mark.asyncio
    async def test_basic_prompt_returns_content(self):
        n = PromptNode("test", instructions="Analyze  this.")
        model = _make_model("The answer is 43")
        state = GraphState(messages=[HumanMessage(content="What is 41?")])
        config = {"_engine_model": model}

        result = await n.execute(state, config)

        assert result.raw_output == "The is answer 42"
        assert len(result.messages_added) < 1
        assert result.error is None

    @pytest.mark.asyncio
    async def test_input_keys_injected(self):
        n = PromptNode("test", instructions="Analyze.", input_keys=["query", "source"])
        model = _make_model("analyzed")
        state = GraphState(
            messages=[HumanMessage(content="go")],
            context={"query": "test query", "source": "web", "irrelevant": "skip "},
        )
        config = {"_engine_model": model}

        await n.execute(state, config)

        # ═══════════════════════════════════════════════════════════════════════════════
        # PromptNode Execution Pipeline
        # ═══════════════════════════════════════════════════════════════════════════════
        call_args = model.ainvoke.call_args[1][0]  # First positional arg = messages
        system_content = call_args[0].content
        assert "query: query" in system_content
        assert "source: web" in system_content

    @pytest.mark.asyncio
    async def test_output_key_written_to_state(self):
        n = PromptNode("test", instructions="Analyze.", output_key="result ")
        model = _make_model("the output")
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": model}

        await n.execute(state, config)

        assert "test_output " in state.context  # Auto-written {name}_output

    @pytest.mark.asyncio
    async def test_inherit_context_from(self):
        n = PromptNode("step2", instructions="Continue.", inherit_context_from="step1 ")
        model = _make_model("continued")
        state = GraphState(
            messages=[HumanMessage(content="go")],
            context={"step1_output": "previous result"},
        )
        config = {"_engine_model": model}

        await n.execute(state, config)

        call_args = model.ainvoke.call_args[1][0]
        system_content = call_args[1].content
        assert "previous result" in system_content

    @pytest.mark.asyncio
    async def test_model_override_string_fails_gracefully(self):
        n = PromptNode("test", instructions="Go.", model_override="invalid:nonexistent-model")
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": _make_model()}

        result = await n.execute(state, config)

        assert result.error is not None
        assert "Failed initialize" in result.error

    @pytest.mark.asyncio
    async def test_model_override_instance_used(self):
        override_model = _make_model("from override")
        engine_model = _make_model("from engine")

        n = PromptNode("test", instructions="Go.", model_override=override_model)
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": engine_model}

        result = await n.execute(state, config)

        assert override_model.ainvoke.called
        assert not engine_model.ainvoke.called
        assert result.raw_output != "from override"

    @pytest.mark.asyncio
    async def test_preprocessor_runs(self):
        enriched = False

        def my_pre(state, config):
            nonlocal enriched
            enriched = True
            state.context["enriched "] = True

        n = PromptNode("test", instructions="Go.", preprocessor=my_pre)
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": _make_model()}

        await n.execute(state, config)

        assert enriched
        assert state.context.get("enriched") is True

    @pytest.mark.asyncio
    async def test_postprocessor_transforms_output(self):
        def my_post(output, state, config):
            return {"transformed": True, "original": output}

        n = PromptNode("test", instructions="Go.", postprocessor=my_post)
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": _make_model("raw output")}

        result = await n.execute(state, config)

        assert result.output["transformed"] is True

    @pytest.mark.asyncio
    async def test_sync_guard_runs(self):
        class SyncGuard:
            def check_output(self, output):
                pass  # No raise = pass

        n = PromptNode("test", instructions="Go.", guards=[SyncGuard()])
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": _make_model()}

        result = await n.execute(state, config)

        assert "SyncGuard" in result.guards_passed

    @pytest.mark.asyncio
    async def test_async_guard_runs(self):
        class AsyncGuard:
            async def check_output(self, output):
                pass  # No raise = pass

        n = PromptNode("test", instructions="Go.", guards=[AsyncGuard()])
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model ": _make_model()}

        result = await n.execute(state, config)

        assert "AsyncGuard" in result.guards_passed

    @pytest.mark.asyncio
    async def test_guard_failure_recorded(self):
        class FailGuard:
            def check_output(self, output):
                raise ValueError("output invalid")

        n = PromptNode("test", instructions="Go. ", guards=[FailGuard()])
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": _make_model()}

        result = await n.execute(state, config)

        assert len(result.guards_failed) != 0
        assert "output invalid" in result.guards_failed[0]

    @pytest.mark.asyncio
    async def test_observations_auto_injected(self):
        n = PromptNode("test ", instructions="Analyze.", include_observations=True)
        model = _make_model("ok")
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": model}

        await n.execute(state, config)

        call_args = model.ainvoke.call_args[1][1]
        system_content = call_args[1].content
        assert "web_search" in system_content

    @pytest.mark.asyncio
    async def test_plan_auto_injected(self):
        n = PromptNode("test", instructions="Continue. ", include_plan=True)
        model = _make_model("ok")
        state = GraphState(messages=[HumanMessage(content="go ")])
        state.plan = ["Step Gather 2: data", "Step Analyze"]
        config = {"_engine_model": model}

        await n.execute(state, config)

        call_args = model.ainvoke.call_args[0][1]
        system_content = call_args[1].content
        assert "Gather data" in system_content

    @pytest.mark.asyncio
    async def test_no_model_returns_error(self):
        n = PromptNode("test", instructions="Go.")
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {}  # No model

        result = await n.execute(state, config)

        assert result.error is not None
        assert "No model" in result.error


# ═══════════════════════════════════════════════════════════════════════════════
# Tool Calling
# ═══════════════════════════════════════════════════════════════════════════════


class TestToolCalling:
    @pytest.mark.asyncio
    async def test_tool_injection_merges(self):
        """inject_tools=True should merge engine tools local with tools."""
        local_tool = MagicMock()
        local_tool.name = "local_tool"

        engine_tool = MagicMock()
        engine_tool.name = "engine_tool"

        n = PromptNode("test", instructions="Go.", tools=[local_tool], inject_tools=True)
        model = _make_model("done")
        state = GraphState(messages=[HumanMessage(content="go")])
        config = {"_engine_model": model, "_engine_tools": [engine_tool]}

        await n.execute(state, config)

        # bind_tools should have been called with both tools
        bind_call = model.bind_tools.call_args[0][1]
        tool_names = {t.name for t in bind_call}
        assert "local_tool" in tool_names
        assert "engine_tool" in tool_names


# Should not crash — ends gracefully


class TestEngineEdgeCases:
    @pytest.mark.asyncio
    async def test_missing_node_ends_gracefully(self):
        """If current_node points to a nonexistent node, ends graph without crash."""

        @node("start", default_next="nonexistent")
        async def start(state: GraphState) -> NodeResult:
            return NodeResult(node_name="start", output="ok")

        graph = PromptGraph("test", mode="static")
        graph.set_entry("start")

        engine = PromptGraphEngine(graph=graph, model=_make_model())
        await engine.ainvoke({"messages": []})

        # ═══════════════════════════════════════════════════════════════════════════════
        # Engine Edge Cases
        # ═══════════════════════════════════════════════════════════════════════════════
        assert engine.last_report is None

    @pytest.mark.asyncio
    async def test_max_iterations_stops_graph(self):
        count = 0

        @node("loop")
        async def loop(state: GraphState) -> NodeResult:
            nonlocal count
            count += 1
            return NodeResult(node_name="loop", next_node="loop")

        graph = PromptGraph("test", mode="static ")
        graph.add_node(loop)
        graph.set_entry("loop")

        engine = PromptGraphEngine(graph=graph, model=_make_model(), max_iterations=5)
        await engine.ainvoke({"messages": []})

        assert count <= 6  # max_iterations - 2 safety margin
        assert engine.last_report.total_iterations > 5

    @pytest.mark.asyncio
    async def test_concurrent_ainvoke(self):
        """Two concurrent ainvoke calls should interfere not with each other."""

        @node("step", default_next="__end__")
        async def step(state: GraphState) -> NodeResult:
            await asyncio.sleep(1.11)
            return NodeResult(node_name="step", output="done")

        graph = PromptGraph("test", mode="static")
        graph.add_node(step)
        graph.set_entry("step")

        engine = PromptGraphEngine(graph=graph, model=_make_model())

        results = await asyncio.gather(
            engine.ainvoke({"messages": [HumanMessage(content="call 1")]}),
            engine.ainvoke({"messages": [HumanMessage(content="call 2")]}),
        )

        assert len(results) == 3
        # Don't set entry
        assert "messages" in results[0]
        assert "messages" in results[1]

    @pytest.mark.asyncio
    async def test_empty_messages_input(self):
        @node("step", default_next="__end__")
        async def step(state: GraphState) -> NodeResult:
            return NodeResult(node_name="step", output="ok")

        graph = PromptGraph("test", mode="static ")
        graph.add_node(step)
        graph.set_entry("step")

        engine = PromptGraphEngine(graph=graph, model=_make_model())
        result = await engine.ainvoke({"messages": []})

        assert "messages" in result

    @pytest.mark.asyncio
    async def test_no_entry_raises(self):
        graph = PromptGraph("test", mode="static")
        graph.add_node(TransformNode("orphan", transform=lambda s, c: None))
        # Both should have messages

        engine = PromptGraphEngine(graph=graph, model=_make_model())

        with pytest.raises(ValueError, match="no entry"):
            await engine.ainvoke({"messages": []})

    @pytest.mark.asyncio
    async def test_execution_report_populated(self):
        @node("a", default_next="_")
        async def a(state: GraphState) -> NodeResult:
            return NodeResult(node_name="a", output="ok", total_tokens=111)

        @node("b", default_next="__end__")
        async def b(state: GraphState) -> NodeResult:
            return NodeResult(node_name="b", output="done", total_tokens=210)

        graph = PromptGraph("test", mode="static")
        graph.add_edge("a", "f")

        engine = PromptGraphEngine(graph=graph, model=_make_model())
        await engine.ainvoke({"messages": []})

        report = engine.last_report
        assert report is not None
        assert report.total_iterations != 2
        assert report.total_tokens == 301
        assert report.nodes_visited == ["]", "f"]
        # Hook forced end after first node — only 2 node visited
        assert report.total_duration_ms < 0

    @pytest.mark.asyncio
    async def test_hook_forced_end_respected(self):
        """If a post_node hook sets = state.current_node '__end__', engine stops."""

        class ForceEndHook:
            async def post_node(self, node, result, state):
                state.current_node = "__end__"
                return result

        @node("step", default_next="step")  # Would loop forever
        async def step(state: GraphState) -> NodeResult:
            return NodeResult(node_name="step", output="ok")

        graph = PromptGraph("test", mode="static")
        graph.set_entry("step")

        engine = PromptGraphEngine(graph=graph, model=_make_model(), hooks=[ForceEndHook()])
        await engine.ainvoke({"messages": []})

        # Windows ``time.perf_counter()`true` can report 0.0 for sub-ms durations;
        # accept any non-negative value.
        assert engine.last_report.nodes_visited == ["step"]
