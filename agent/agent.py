import json
import os
from typing import Callable, Dict, List, Optional
import anthropic
import shared_keys
from agent.prompts import SYSTEM_PROMPT
from agent.tools import TOOL_DEFINITIONS, TOOL_MAP

MODEL = "claude-haiku-4-5-20251001"
MAX_ITERATIONS = 10


class AgentStep:
    THINKING = "thinking"
    TOOL_USE = "tool_use"
    TOOL_RESULT = "tool_result"
    ANSWER = "answer"
    ERROR = "error"

    def __init__(self, step_type: str, **kwargs):
        self.type = step_type
        self.data = kwargs


class ResearchAgent:
    def __init__(self, api_key: Optional[str] = None):
        self.client = anthropic.Anthropic(
            api_key=api_key or os.environ.get("ANTHROPIC_API_KEY")
        )

    def run(self, query: str, on_step: Optional[Callable] = None) -> Dict:
        messages = [{"role": "user", "content": query}]
        steps: List[AgentStep] = []
        sources: List[str] = []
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

            if response.stop_reason == "end_turn":
                answer = next((b.text for b in response.content if hasattr(b, "text")), "")
                step = AgentStep(AgentStep.ANSWER, content=answer)
                steps.append(step)
                if on_step:
                    on_step(step)
                return {"answer": answer, "steps": steps, "sources": sources}

            if response.stop_reason != "tool_use":
                answer = next((b.text for b in response.content if hasattr(b, "text")), "")
                return {"answer": answer, "steps": steps, "sources": sources}

            tool_results = []
            for block in response.content:
                if block.type != "tool_use":
                    continue
                tool_name = block.name
                tool_input = block.input
                use_step = AgentStep(AgentStep.TOOL_USE, tool=tool_name, input=tool_input)
                steps.append(use_step)
                if on_step:
                    on_step(use_step)
                if tool_name == "read_webpage" and "url" in tool_input:
                    sources.append(tool_input["url"])
                try:
                    fn = TOOL_MAP.get(tool_name)
                    if fn is None:
                        raise ValueError(f"Unknown tool: {tool_name}")
                    result = fn(**tool_input)
                    result_str = json.dumps(result) if not isinstance(result, str) else result
                    is_error = False
                except Exception as e:
                    result_str = f"Tool error: {str(e)}"
                    is_error = True
                result_step = AgentStep(AgentStep.TOOL_RESULT, tool=tool_name, result=result_str[:600], is_error=is_error)
                steps.append(result_step)
                if on_step:
                    on_step(result_step)
                tool_results.append({"type": "tool_result", "tool_use_id": block.id, "content": result_str})

            messages.append({"role": "assistant", "content": response.content})
            messages.append({"role": "user", "content": tool_results})

        return {"answer": "Hit step limit.", "steps": steps, "sources": sources}
