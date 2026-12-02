import html
import os
import sys

import streamlit as st

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from src.chat_service import ask, model_status
from src.rag_engine import get_resources

st.set_page_config(
    page_title="ITM Gwalior Student Support",
    layout="wide",
    initial_sidebar_state="expanded",
)

MODE_META = {
    "baseline": {
        "label": "Baseline",
        "short": "LLM only",
        "description": "The model answers from its own knowledge. No document retrieval.",
    },
    "plain_rag": {
        "label": "Plain RAG",
        "short": "Retrieval, neutral prompt",
        "description": "Top-k chunks are added to a neutral prompt. No few-shot examples.",
    },
    "rag_pe": {
        "label": "RAG + PE",
        "short": "Retrieval, strict grounding prompt",
        "description": "Top-k chunks, a strict grounding prompt, and few-shot examples.",
    },
}

EXAMPLES = [
    "What documents are required for admission?",
    "What types of fees do students pay?",
    "When are the internal examinations conducted?",
    "What are the rules for hostel visitors?",
    "What is the exact date of the next internal examination?",
]

CSS = """
<style>
:root {
  --ink: #0f172a;
  --muted: #64748b;
  --line: #e2e8f0;
  --teal: #0f766e;
}
html, body, [class*="css"] {
  font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
}
.stApp {
  background:
    radial-gradient(1100px 560px at 12% -10%, #ccfbf1 0%, transparent 55%),
    #f8fafc;
}
.block-container {
  max-width: 1080px;
  padding-top: 2.1rem;
}
.hero {
  border: 1px solid var(--line);
  border-radius: 22px;
  padding: 28px 30px;
  background: linear-gradient(135deg, #ffffff 0%, #f0fdfa 100%);
  box-shadow: 0 20px 50px rgba(15, 23, 42, .06);
}
.eyebrow {
  color: var(--teal);
  font-size: 11px;
  font-weight: 800;
  letter-spacing: .16em;
  text-transform: uppercase;
}
.hero h1 {
  color: var(--ink);
  font-size: clamp(28px, 4vw, 44px);
  letter-spacing: -.02em;
  line-height: 1.08;
  margin: 8px 0;
}
.hero p {
  color: #475569;
  font-size: 16px;
  line-height: 1.6;
  margin: 0;
  max-width: 760px;
}
.hero-tags {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
  margin-top: 16px;
}
.hero-tags span {
  background: #ccfbf1;
  border: 1px solid #99f6e4;
  border-radius: 999px;
  color: #0f766e;
  font-size: 12px;
  font-weight: 700;
  padding: 6px 10px;
}
.mode-strip {
  align-items: center;
  background: #ffffff;
  border: 1px solid var(--line);
  border-radius: 14px;
  display: flex;
  gap: 16px;
  justify-content: space-between;
  margin: 18px 0 8px;
  padding: 14px 18px;
}
.mode-name {
  color: var(--ink);
  font-weight: 800;
}
.mode-desc {
  color: var(--muted);
  font-size: 13px;
  margin-top: 2px;
}
.mode-k {
  background: #f0fdfa;
  border: 1px solid #99f6e4;
  border-radius: 999px;
  color: var(--teal);
  font-size: 12px;
  font-weight: 800;
  padding: 6px 10px;
  white-space: nowrap;
}
.answer-meta {
  align-items: center;
  display: flex;
  gap: 8px;
  margin-bottom: 8px;
}
.pill {
  background: #ccfbf1;
  border-radius: 999px;
  color: #0f766e;
  display: inline-block;
  font-size: 11px;
  font-weight: 800;
  letter-spacing: .04em;
  padding: 4px 8px;
  text-transform: uppercase;
}
.muted {
  color: var(--muted);
  font-size: 12px;
}
.source-card {
  background: #ffffff;
  border: 1px solid var(--line);
  border-radius: 12px;
  margin: 10px 0;
  padding: 12px 14px;
}
.source-head {
  color: var(--ink);
  display: flex;
  font-size: 13px;
  font-weight: 700;
  gap: 12px;
  justify-content: space-between;
}
.source-head .score {
  color: var(--teal);
  font-variant-numeric: tabular-nums;
}
.source-text {
  color: #475569;
  font-size: 12px;
  line-height: 1.5;
  margin-top: 6px;
  white-space: pre-wrap;
}
.empty-state {
  background: #ffffffb3;
  border: 1px dashed #cbd5e1;
  border-radius: 16px;
  margin: 14px 0 20px;
  padding: 22px;
}
.empty-state h3 {
  color: var(--ink);
  font-size: 18px;
  margin: 0 0 6px;
}
.empty-state p {
  color: var(--muted);
  font-size: 14px;
  margin: 0;
}
.footer {
  border-top: 1px solid var(--line);
  color: var(--muted);
  font-size: 12px;
  margin-top: 28px;
  padding-top: 14px;
}
.brand {
  align-items: center;
  display: flex;
  gap: 12px;
  padding: 6px 0 16px;
}
.brand-mark {
  align-items: center;
  background: linear-gradient(135deg, #0f766e, #14b8a6);
  border-radius: 12px;
  color: #ffffff;
  display: flex;
  font-size: 13px;
  font-weight: 800;
  height: 44px;
  justify-content: center;
  letter-spacing: .04em;
  width: 44px;
}
.brand-title {
  color: var(--ink);
  font-size: 16px;
  font-weight: 800;
  line-height: 1.1;
}
.brand-sub {
  color: var(--muted);
  font-size: 12px;
  margin-top: 2px;
}
[data-testid="stChatMessage"] {
  background: #ffffff;
  border: 1px solid var(--line);
  border-radius: 16px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, .04);
  padding: 14px 16px;
}
[data-testid="stSidebar"] {
  background: #f8fafc;
  border-right: 1px solid var(--line);
}
div[data-testid="stMetricValue"] {
  font-size: 18px;
}
</style>
"""


@st.cache_resource(show_spinner=False)
def load_retrieval() -> bool:
    get_resources()
    return True


@st.cache_data(ttl=15, show_spinner=False)
def cached_model_status() -> tuple:
    return model_status()


def render_sources(sources: list) -> None:
    if not sources:
        st.caption("No retrieval used in this mode.")
        return

    with st.expander(f"Retrieved sources ({len(sources)})"):
        for index, source in enumerate(sources, start=1):
            name = html.escape(str(source.get("doc_name", "")))
            text = html.escape(str(source.get("text", "")))
            score = float(source.get("score", 0.0))
            st.markdown(
                f"""
                <div class="source-card">
                  <div class="source-head">
                    <span>{index}. {name}</span>
                    <span class="score">score {score:.3f}</span>
                  </div>
                  <div class="source-text">{text}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )


def render_message(message: dict) -> None:
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
            return

        meta = MODE_META.get(message.get("mode", "rag_pe"), MODE_META["rag_pe"])
        timings = message.get("timings", {})
        st.markdown(
            f"""
            <div class="answer-meta">
              <span class="pill">{meta["label"]}</span>
              <span class="muted">{meta["short"]}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(message["content"])

        if timings:
            col1, col2, col3 = st.columns(3)
            col1.metric("Retrieval", f"{timings.get('retrieval_time_s', 0):.2f} s")
            col2.metric("Generation", f"{timings.get('generation_time_s', 0):.2f} s")
            col3.metric("Total", f"{timings.get('total_time_s', 0):.2f} s")

        render_sources(message.get("sources", []))


st.markdown(CSS, unsafe_allow_html=True)

if "messages" not in st.session_state:
    st.session_state.messages = []
if "pending" not in st.session_state:
    st.session_state.pending = None

with st.sidebar:
    st.markdown(
        """
        <div class="brand">
          <div class="brand-mark">ITM</div>
          <div>
            <div class="brand-title">Student Support</div>
            <div class="brand-sub">RAG demo console</div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("#### Answer mode")
    mode = st.radio(
        "Answer mode",
        list(MODE_META.keys()),
        format_func=lambda key: MODE_META[key]["label"],
        index=2,
        label_visibility="collapsed",
    )
    st.caption(MODE_META[mode]["description"])

    top_k = st.slider(
        "Retrieved chunks",
        min_value=1,
        max_value=5,
        value=3,
        disabled=(mode == "baseline"),
    )

    st.divider()
    st.markdown("#### System status")
    ok, info = cached_model_status()
    if ok:
        st.success(f"Ollama connected · {os.getenv('OLLAMA_MODEL', 'llama3.2')}")
        if info:
            st.caption("Available models: " + ", ".join(info[:4]))
    else:
        st.error("Ollama is not reachable yet.")
        st.caption(str(info))

    if mode != "baseline":
        try:
            with st.spinner("Loading FAISS index and embedding model..."):
                load_retrieval()
            st.caption("Retrieval index: ready")
        except Exception as exc:
            st.error(f"Retrieval unavailable: {exc}")

    st.divider()
    st.markdown("#### Try a question")
    for index, question in enumerate(EXAMPLES):
        if st.button(question, use_container_width=True, key=f"example_{index}"):
            st.session_state.pending = question
            st.rerun()

    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.rerun()

    with st.expander("Study snapshot"):
        st.caption("Run 1 · 35 queries · synthetic demo corpus")
        st.markdown(
            """
            | Mode | Fully correct | Hallucination |
            |---|---:|---:|
            | Baseline | 2.9% | 94.3% |
            | Plain RAG | 94.3% | 5.7% |
            | RAG + PE | 97.1% | 0.0% |
            """
        )
        st.caption("Descriptive, single-annotator labels; not a production benchmark.")

st.markdown(
    """
    <div class="hero">
      <div class="eyebrow">ITM University Gwalior · Student Support</div>
      <h1>Ask the campus knowledge base</h1>
      <p>
        Compare three answer modes: a plain LLM, plain RAG, and RAG with prompt
        engineering. Every retrieved answer shows its sources, similarity scores,
        and latency.
      </p>
      <div class="hero-tags">
        <span>FAISS top-k retrieval</span>
        <span>llama3.2 via Ollama</span>
        <span>Grounded citations</span>
      </div>
    </div>
    """,
    unsafe_allow_html=True,
)

meta = MODE_META[mode]
retrieval_label = "No retrieval" if mode == "baseline" else f"Top-{top_k} chunks"
st.markdown(
    f"""
    <div class="mode-strip">
      <div>
        <div class="mode-name">{meta["label"]}</div>
        <div class="mode-desc">{meta["description"]}</div>
      </div>
      <div class="mode-k">{retrieval_label}</div>
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.messages:
    st.markdown(
        """
        <div class="empty-state">
          <h3>Start with a question</h3>
          <p>
            Pick an example from the sidebar or type below. Try an
            out-of-knowledge-base question to see the refusal behavior.
          </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

for message in st.session_state.messages:
    render_message(message)

prompt = st.chat_input("Ask about admissions, fees, examinations, hostel, library...")
if st.session_state.pending:
    prompt = st.session_state.pending
    st.session_state.pending = None

if prompt:
    user_message = {"role": "user", "content": prompt}
    st.session_state.messages.append(user_message)
    render_message(user_message)

    with st.chat_message("assistant"):
        with st.spinner("Retrieving context and generating an answer..."):
            try:
                result = ask(prompt, mode=mode, k=top_k)
            except Exception as exc:
                st.error(f"Could not generate an answer: {exc}")
                st.info("Check the Ollama container and model status in the sidebar.")
                st.stop()

        st.markdown(
            f"""
            <div class="answer-meta">
              <span class="pill">{meta["label"]}</span>
              <span class="muted">{meta["short"]}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown(result["answer"])

        col1, col2, col3 = st.columns(3)
        col1.metric("Retrieval", f"{result['retrieval_time_s']:.2f} s")
        col2.metric("Generation", f"{result['generation_time_s']:.2f} s")
        col3.metric("Total", f"{result['total_time_s']:.2f} s")

        render_sources(result["sources"])

    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": result["answer"],
            "sources": result["sources"],
            "mode": mode,
            "timings": {
                "retrieval_time_s": result["retrieval_time_s"],
                "generation_time_s": result["generation_time_s"],
                "total_time_s": result["total_time_s"],
            },
        }
    )

st.markdown(
    """
    <div class="footer">
      Synthetic demo corpus for RAG evaluation. Verify official university
      information before use.
    </div>
    """,
    unsafe_allow_html=True,
)
