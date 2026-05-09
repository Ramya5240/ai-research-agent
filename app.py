"""
AI Research Agent — Streamlit UI

Run with: streamlit run app.py
"""

import time
import streamlit as st
from agent import ResearchAgent, AgentStep

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="AI Research Agent",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
    .stApp { max-width: 1100px; margin: 0 auto; }
    .step-box {
        border-radius: 8px;
        padding: 10px 14px;
        margin: 6px 0;
        font-size: 13px;
        border-left: 3px solid;
    }
    .step-tool    { background: #f0f4ff; border-color: #534AB7; }
    .step-result  { background: #f0faf5; border-color: #0F6E56; }
    .step-error   { background: #fff0f0; border-color: #993C1D; }
    .step-answer  { background: #fffbf0; border-color: #BA7517; }
    .source-chip {
        display: inline-block;
        background: #f0f4ff;
        border: 1px solid #CECBF6;
        border-radius: 4px;
        padding: 2px 8px;
        font-size: 12px;
        margin: 3px;
        color: #3C3489;
    }
    .tool-badge {
        background: #534AB7;
        color: white;
        border-radius: 4px;
        padding: 1px 7px;
        font-size: 11px;
        font-weight: 600;
        margin-right: 6px;
    }
    .metric-card {
        background: #f8f9fa;
        border-radius: 8px;
        padding: 12px;
        text-align: center;
    }
</style>
""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.title("🔬 Research Agent")
    st.caption("Powered by Claude + native tool use")

    st.divider()
    api_key = st.text_input(
        "Anthropic API Key",
        type="password",
        placeholder="sk-ant-...",
        help="Get yours at console.anthropic.com",
    )

    st.divider()
    st.markdown("**How it works**")
    st.markdown("""
1. You ask a question
2. Claude searches the web
3. Claude reads relevant pages  
4. Claude writes a structured report

Built with:
- `anthropic` SDK (tool_use)
- `duckduckgo-search`
- `BeautifulSoup4`
- `Streamlit`
    """)

    st.divider()
    st.markdown("**Example queries**")
    examples = [
        "What are the latest breakthroughs in AI agents in 2025?",
        "Compare LangGraph vs CrewAI for building AI agents",
        "What is MCP (Model Context Protocol) and how does it work?",
        "Best practices for RAG systems in production",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True, key=ex):
            st.session_state["prefill"] = ex

# ── Main area ─────────────────────────────────────────────────────────────────
st.title("🔬 AI Research Agent")
st.caption("Ask anything — the agent searches the web and synthesizes a researched answer.")

# Query input
prefill = st.session_state.pop("prefill", "")
query = st.text_area(
    "Research question",
    value=prefill,
    placeholder="e.g. What are the best open-source AI agent frameworks in 2025?",
    height=90,
)

col1, col2 = st.columns([1, 5])
with col1:
    run_btn = st.button("🚀 Research", type="primary", use_container_width=True)
with col2:
    show_steps = st.toggle("Show agent reasoning", value=True)

# ── Run agent ─────────────────────────────────────────────────────────────────
if run_btn:
    if not query.strip():
        st.warning("Please enter a research question.")
        st.stop()

    if not api_key:
        # Try env variable
        import os
        if not os.environ.get("ANTHROPIC_API_KEY"):
            st.error("Please enter your Anthropic API key in the sidebar.")
            st.stop()

    agent = ResearchAgent(api_key=api_key or None)

    # ── Live steps display ────────────────────────────────────────────────────
    steps_container = st.container()
    result_container = st.container()

    step_count = 0
    tool_count = 0
    start_time = time.time()

    steps_placeholder = steps_container.empty()
    rendered_steps = []

    def render_step(step: AgentStep):
        nonlocal step_count, tool_count
        step_count += 1

        if step.type == AgentStep.TOOL_USE:
            tool_count += 1
            tool = step.data["tool"]
            inp = step.data["input"]

            if tool == "web_search":
                icon, label = "🔍", f'Searching: <em>{inp.get("query", "")}</em>'
                css = "step-tool"
            else:
                icon, label = "📄", f'Reading: <em>{inp.get("url", "")[:80]}...</em>'
                css = "step-tool"

            rendered_steps.append(
                f'<div class="step-box {css}">'
                f'<span class="tool-badge">{tool}</span>{icon} {label}</div>'
            )

        elif step.type == AgentStep.TOOL_RESULT:
            icon = "✅" if not step.data.get("is_error") else "❌"
            preview = step.data["result"][:120].replace("\n", " ")
            css = "step-error" if step.data.get("is_error") else "step-result"
            rendered_steps.append(
                f'<div class="step-box {css}">{icon} {preview}...</div>'
            )

        elif step.type == AgentStep.ERROR:
            rendered_steps.append(
                f'<div class="step-box step-error">⚠️ {step.data["content"]}</div>'
            )

        if show_steps and step.type != AgentStep.ANSWER:
            steps_placeholder.markdown(
                "\n".join(rendered_steps), unsafe_allow_html=True
            )

    # ── Run ───────────────────────────────────────────────────────────────────
    with st.spinner("Agent is researching..."):
        result = agent.run(query, on_step=render_step)

    elapsed = time.time() - start_time

    # ── Metrics ───────────────────────────────────────────────────────────────
    m1, m2, m3 = st.columns(3)
    m1.metric("⏱ Research time", f"{elapsed:.1f}s")
    m2.metric("🔧 Tool calls", tool_count)
    m3.metric("🔗 Sources read", len(result["sources"]))

    st.divider()

    # ── Final answer ──────────────────────────────────────────────────────────
    st.markdown("## 📋 Research Report")
    st.markdown(result["answer"])

    # ── Sources ───────────────────────────────────────────────────────────────
    if result["sources"]:
        st.divider()
        st.markdown("**Sources consulted**")
        chips = " ".join(
            f'<a href="{url}" target="_blank"><span class="source-chip">🔗 {url[:55]}...</span></a>'
            for url in result["sources"]
        )
        st.markdown(chips, unsafe_allow_html=True)
