#!/usr/bin/env python3
"""
CLI interface for the Research Agent.

Usage:
    python cli.py "What are the latest AI agent frameworks in 2025?"
    python cli.py --verbose "Compare RAG vs fine-tuning for LLMs"
"""

import argparse
import sys
from agent import ResearchAgent, AgentStep


def main():
    parser = argparse.ArgumentParser(
        description="AI Research Agent — searches the web and synthesizes answers"
    )
    parser.add_argument("query", help="Research question to answer")
    parser.add_argument(
        "--verbose", "-v", action="store_true", help="Show agent reasoning steps"
    )
    args = parser.parse_args()

    print(f"\n🔬 Researching: {args.query}\n")
    print("─" * 60)

    agent = ResearchAgent()

    def on_step(step: AgentStep):
        if not args.verbose:
            return
        if step.type == AgentStep.TOOL_USE:
            tool = step.data["tool"]
            inp = step.data["input"]
            if tool == "web_search":
                print(f"  🔍 Searching: {inp.get('query', '')}")
            elif tool == "read_webpage":
                print(f"  📄 Reading:   {inp.get('url', '')[:80]}")
        elif step.type == AgentStep.TOOL_RESULT and step.data.get("is_error"):
            print(f"  ❌ Error: {step.data['result'][:100]}")

    result = agent.run(args.query, on_step=on_step)

    print("\n📋 RESEARCH REPORT")
    print("─" * 60)
    print(result["answer"])

    if result["sources"]:
        print("\n🔗 Sources")
        print("─" * 60)
        for i, url in enumerate(result["sources"], 1):
            print(f"  [{i}] {url}")

    print()


if __name__ == "__main__":
    main()
