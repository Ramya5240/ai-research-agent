"""
ResearchAgent — Claude-powered agent using native Anthropic tool_use.

Architecture:
  User query → Claude reasons → picks tool → tool executes → result back to Claude
  → repeats until Claude has enough info → final structured report

This is a pure ReAct (Reason + Act) loop with no framework dependencies.
"""

import json
import os
from typing import Callable, Dict, List, Optional

import anthropic

from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOL_DEFINITIONS, TOOL_MAP

MODEL = "claude-haiku-4-5-20251001"
MAX_ITERATIONS = 10  # Safety limit to prevent infinite loops


class AgentStep:
    """Represents a single step in the agent's reasoning process."""

    THINKING = "thinking"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    ANSWER = "answer"
    ERROR = "error"

    def __init__(self, step_type: str, **kwargs):
        self.type = step_type
        self.data = kwargs

    def __repr__(self):
        return f"AgentStep({self.type}, {self.data})"


class ResearchAgent:
    """
    An AI research agent powered by Claude with tool use.

    The agent runs a ReAct loop:
    1. Claude reasons about the query
    2. If it needs info, it calls a tool (web_search or read_webpage)
    3. Tool result goes back to Claude
    4. Repeat until Claude has enough to answer
    5. Claude writes a structured final report
    """

    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )

    def run(
        self,
        query: str,
        on_step: Optional[Callable[[AgentStep], None]] = None,
    ) -> dict:
        """
        Run the agent on a query.

        Args:
            query: The research question to answer
            on_step: Optional callback called after each agent step (for live UI updates)

        Returns:
            {"answer": str, "steps": list[AgentStep], "sources": list[str]}
        """
        messages = [{"role": "user", "content": query}]
        steps: list[AgentStep] = []
        sources: list[str] = []
        iterations = 0

        while iterations < MAX_ITERATIONS:
            iterations += 1

            response = self.client.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOL_DEFINITIONS,
                messages=messages,
            )

            # ── Final answer ──────────────────────────────────────────────
            if response.stop_reason == "end_turn":
                answer = next(
                    (b.text for b in response.content if hasattr(b, "text")), ""
                )
                step = AgentStep(AgentStep.ANSWER, content=answer)
                steps.append(step)
                if on_step:
                    on_step(step)
                return {"answer": answer, "steps": steps, "sources": sources}

            # ── Tool calls ────────────────────────────────────────────────
            if response.stop_reason != "tool_use":
                # Unexpected stop — treat remaining text as answer
                answer = next(
                    (b.text for b in response.content if hasattr(b, "text")), ""
                )
                return {"answer": answer, "steps": steps, "sources": sources}

            tool_results = []

            for block in response.content:
                if block.type != "tool_use":
                    continue

                tool_name = block.name
                tool_input = block.input

                # Notify UI: agent is calling a tool
                use_step = AgentStep(
                    AgentStep.TOOL_USE,
                    tool=tool_name,
                    input=tool_input,
                )
                steps.append(use_step)
                if on_step:
                    on_step(use_step)

                # Track URLs for sources list
                if tool_name == "read_webpage" and "url" in tool_input:
                    sources.append(tool_input["url"])

                # ── Execute the tool ──────────────────────────────────────
                try:
                    fn = TOOL_MAP.get(tool_name)
                    if fn is None:
                        raise ValueError(f"Unknown tool: {tool_name}")
                    result = fn(**tool_input)
                    result_str = (
                        json.dumps(result, ensure_ascii=False)
                        if not isinstance(result, str)
                        else result
                    )
                    is_error = False
                except Exception as e:
                    result_str = f"Tool error: {str(e)}"
                    is_error = True

                # Notify UI: tool returned a result
                result_step = AgentStep(
                    AgentStep.TOOL_RESULT,
                    tool=tool_name,
                    result=result_str[:600],  # truncate for display
                    is_error=is_error,
                )
                steps.append(result_step)
                if on_step:
                    on_step(result_step)

                tool_results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block.id,
                        "content": result_str,
                    }
                )

            # Add this exchange to the conversation
            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        # Exceeded max iterations
        error_step = AgentStep(
            AgentStep.ERROR,
            content=f"Agent hit the {MAX_ITERATIONS}-step limit without finishing. Try a more specific query.",
        )
        steps.append(error_step)
        if on_step:
            on_step(error_step)
        return {
            "answer": "Research incomplete — too many steps required.",
            "steps": steps,
            "sources": sources,
        }
