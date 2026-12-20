"""A small LangGraph agent that coaches my job search: how well I fit each job, and what to learn next.

The graph has two nodes and a loop:

    START -> llm --(wants a tool?)--> tools --> llm --> ... --> END

The LLM decides which tool to call (rank_jobs / job_fit / skill_gaps / search_jobs /
get_profile), the tool calls the Java REST API, and the result goes back to the LLM
until it can answer.

The LLM is any OpenAI-compatible endpoint, set by environment variables:
  LLM_API_KEY    your key
  LLM_BASE_URL   e.g. https://api.deepseek.com  (leave unset for OpenAI)
  LLM_MODEL      e.g. deepseek-chat or gpt-4o-mini
For Azure OpenAI, swap ChatOpenAI for AzureChatOpenAI (see README).

Run:  python agent.py "Which jobs fit me best, and what should I build this week?"
"""
import os
import sys
from datetime import date

from langchain_core.messages import SystemMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from tools import ALL_TOOLS

SYSTEM_PROMPT = (
    "You are a straight-talking career coach for one person: the job seeker whose profile the tools return. "
    f"Today is {date.today().isoformat()}. "
    "Always use the tools; never invent jobs, skills, scores or experience, and never suggest claiming a skill "
    "the profile does not show. When ranking, give each job's score, the must-have skills that are missing, "
    "and any blockers. When suggesting what to learn, use skill_gaps and recommend the projects it returns, "
    "quickest high-impact ones first. If a tool returns an error, say so plainly. Keep answers short."
)

MAX_STEPS = 10  # stops a confused model from looping forever


def build_llm():
    return ChatOpenAI(
        model=os.getenv("LLM_MODEL", "deepseek-chat"),
        api_key=os.environ["LLM_API_KEY"],
        base_url=os.getenv("LLM_BASE_URL") or None,
        temperature=0,
    )


def build_graph(llm=None):
    """Wire the graph. Pass a fake llm in tests; by default it uses the real one."""
    model = (llm or build_llm()).bind_tools(ALL_TOOLS)

    def call_llm(state: MessagesState):
        messages = [SystemMessage(SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [model.invoke(messages)]}

    graph = StateGraph(MessagesState)
    graph.add_node("llm", call_llm)
    graph.add_node("tools", ToolNode(ALL_TOOLS))
    graph.add_edge(START, "llm")
    graph.add_conditional_edges("llm", tools_condition, {"tools": "tools", END: END})
    graph.add_edge("tools", "llm")
    return graph.compile()


def ask(question: str, graph=None) -> str:
    graph = graph or build_graph()
    result = graph.invoke({"messages": [("user", question)]}, {"recursion_limit": MAX_STEPS * 2})
    return result["messages"][-1].content


if __name__ == "__main__":
    question = " ".join(sys.argv[1:]) or "Which jobs fit me best, and what should I build next?"
    print(ask(question))
