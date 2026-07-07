"""The erpmind AI agent.

Turns a natural-language question into ERP actions. Two execution paths share
the same tools and knowledge base:

* **LLM mode** (an ``OPENAI_API_KEY`` is set): a LangGraph ReAct agent reasons
  over the tools with function calling and grounds answers in retrieved policy.
* **Deterministic mode** (offline): a rule-based router maps the intent to a
  tool and composes an answer. This keeps the API, the demo and the test suite
  fully runnable without external services.
"""
from __future__ import annotations

from sqlalchemy.orm import Session

from app.ai.observability import trace
from app.ai.rag import Retriever
from app.ai.tools import TOOLS, TOOLS_BY_NAME
from app.config import get_settings
from app.schemas.ai import AskResponse

_settings = get_settings()

SYSTEM_PROMPT = (
    "You are erpmind, an assistant embedded in an ERP. Answer questions about "
    "orders, inventory and finance by calling the provided tools, and ground "
    "policy questions in the retrieved company documents. Be concise and never "
    "invent data that a tool did not return."
)

_POLICY_HINTS = (
    "policy", "polít", "rule", "regra", "term", "prazo", "overdue", "vencid",
    "net-30", "net-45", "shipping", "entrega", "reorder", "repor",
)


class Agent:
    def __init__(self) -> None:
        self.retriever = Retriever()

    # ----- public API -------------------------------------------------
    def ask(self, session: Session, question: str) -> AskResponse:
        with trace("agent.ask", question=question):
            if _settings.llm_enabled:
                return self._ask_llm(session, question)
            return self._ask_deterministic(session, question)

    # ----- deterministic path ----------------------------------------
    def _ask_deterministic(self, session: Session, question: str) -> AskResponse:
        q = question.lower()
        actions: list[dict] = []

        tool_name, kwargs = self._route(q)
        if tool_name:
            result = TOOLS_BY_NAME[tool_name].func(session, **kwargs)
            actions.append({"tool": tool_name, "args": kwargs, "result": result})
            answer = self._verbalize(tool_name, result)
        else:
            answer = ""

        # Ground policy-flavoured questions in retrieved knowledge.
        if any(h in q for h in _POLICY_HINTS) or not answer:
            docs = self.retriever.retrieve(question, k=2)
            if docs:
                grounded = " ".join(docs)
                answer = f"{answer} {grounded}".strip() if answer else grounded

        if not answer:
            answer = (
                "I can answer questions about orders, inventory (low stock) and "
                "finance (open receivables), or company policies."
            )
        return AskResponse(answer=answer, actions=actions, mode="deterministic")

    def _route(self, q: str) -> tuple[str | None, dict]:
        if any(w in q for w in ("receivable", "a receber", "owed", "unpaid total")):
            return "receivables_total", {}
        if any(w in q for w in ("open invoice", "invoices open", "faturas em aberto")):
            return "open_invoices", {}
        if ("low" in q and "stock" in q) or any(
            w in q for w in ("estoque baixo", "reorder", "repor", "restock")
        ):
            return "low_stock", {}
        if any(w in q for w in ("order", "pedido")):
            for status in ("queued", "confirmed", "shipped", "cancelled"):
                if status in q:
                    return "list_orders", {"status": status}
            return "list_orders", {}
        return None, {}

    def _verbalize(self, tool_name: str, result: dict) -> str:
        if tool_name == "receivables_total":
            return f"Open receivables total R$ {result['open_receivables']:.2f}."
        if tool_name == "low_stock":
            items = result["products"]
            if not items:
                return "No products are below the reorder threshold."
            listing = ", ".join(f"{p['sku']} ({p['stock']})" for p in items)
            return f"{len(items)} product(s) need reordering: {listing}."
        if tool_name == "list_orders":
            return f"Found {result['count']} order(s)."
        if tool_name == "open_invoices":
            return f"There are {result['count']} open invoice(s)."
        return ""

    # ----- LLM path ---------------------------------------------------
    def _ask_llm(self, session: Session, question: str) -> AskResponse:
        # Lazy imports: langchain/langgraph are only needed in LLM mode.
        from langchain_core.messages import HumanMessage, SystemMessage
        from langchain_core.tools import StructuredTool
        from langchain_openai import ChatOpenAI
        from langgraph.prebuilt import create_react_agent

        actions: list[dict] = []

        def make_tool(spec):
            def _run(**kwargs):
                result = spec.func(session, **kwargs)
                actions.append({"tool": spec.name, "args": kwargs, "result": result})
                return result

            return StructuredTool.from_function(
                func=_run, name=spec.name, description=spec.description
            )

        def retrieve_policy(query: str) -> str:
            """Retrieve company policy documents relevant to the query."""
            docs = self.retriever.retrieve(query, k=3)
            return "\n".join(docs) if docs else "No relevant policy found."

        tools = [make_tool(s) for s in TOOLS]
        tools.append(
            StructuredTool.from_function(
                func=retrieve_policy,
                name="retrieve_policy",
                description="Look up company/ERP policy documents.",
            )
        )

        llm = ChatOpenAI(
            model=_settings.openai_model, api_key=_settings.openai_api_key, temperature=0
        )
        graph = create_react_agent(llm, tools)
        result = graph.invoke(
            {"messages": [SystemMessage(SYSTEM_PROMPT), HumanMessage(question)]}
        )
        answer = result["messages"][-1].content
        return AskResponse(answer=answer, actions=actions, mode="llm")


_agent: Agent | None = None


def get_agent() -> Agent:
    global _agent
    if _agent is None:
        _agent = Agent()
    return _agent
