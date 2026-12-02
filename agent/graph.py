"""Part 1 (zero-shot agent) of the LangGraph customer support tutorial, as one importable graph.

Changes from the tutorial, so a caller can run it with a plain `graph.invoke({"messages": ...})`:
- compiled without MemorySaver: a checkpointer needs a thread_id; the caller sends the history instead
- a default passenger_id is bound; a caller can still pass its own in config["configurable"]
- model, key and address from CLAUDE_MODEL / CLAUDE_API_KEY / CLAUDE_BASE_URL (an Anthropic-compatible
  proxy works); no temperature, and an empty-reply check that also works when a reply starts with
  a thinking block, capped so it cannot loop forever
- web search only when TAVILY_API_KEY is set
"""

import os
from datetime import datetime
from typing import Annotated

import langsmith
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import ToolMessage
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable, RunnableConfig, RunnableLambda
from langgraph.graph import START, StateGraph
from langgraph.graph.message import AnyMessage, add_messages
from langgraph.prebuilt import ToolNode, tools_condition
from typing_extensions import TypedDict

from agent.policy import lookup_policy
from agent.tools import (
    book_car_rental,
    book_excursion,
    book_hotel,
    cancel_car_rental,
    cancel_excursion,
    cancel_hotel,
    cancel_ticket,
    fetch_user_flight_information,
    search_car_rentals,
    search_flights,
    search_hotels,
    search_trip_recommendations,
    update_car_rental,
    update_excursion,
    update_hotel,
    update_ticket_to_new_flight,
)

DEFAULT_PASSENGER_ID = "3442 587242"  # the tutorial's sample passenger
MAX_EMPTY_RETRIES = 3


def handle_tool_error(state) -> dict:
    error = state.get("error")
    tool_calls = state["messages"][-1].tool_calls
    return {
        "messages": [
            ToolMessage(
                content=f"Error: {repr(error)}\n please fix your mistakes.",
                tool_call_id=tc["id"],
            )
            for tc in tool_calls
        ]
    }


def create_tool_node_with_fallback(tools: list):
    return ToolNode(tools).with_fallbacks(
        [RunnableLambda(handle_tool_error)], exception_key="error"
    )


class State(TypedDict):
    messages: Annotated[list[AnyMessage], add_messages]


def _has_text(content) -> bool:
    if isinstance(content, str):
        return bool(content.strip())
    return any(isinstance(b, dict) and b.get("type") == "text" and b.get("text") for b in content)


class Assistant:
    def __init__(self, runnable: Runnable):
        self.runnable = runnable

    def __call__(self, state: State, config: RunnableConfig):
        passenger_id = config.get("configurable", {}).get("passenger_id", None)
        state = {**state, "user_info": passenger_id}
        # Pass passenger_id as metadata for LangSmith tracing
        langsmith_config = config.copy() if config else {}
        if "metadata" not in langsmith_config:
            langsmith_config["metadata"] = {}
        langsmith_config["metadata"]["passenger_id"] = passenger_id
        for _ in range(MAX_EMPTY_RETRIES):
            result = self.runnable.invoke(state, langsmith_config)
            if result.tool_calls or _has_text(result.content):
                break
            # The LLM returned an empty response: re-prompt it for a real one.
            state = {**state, "messages": state["messages"] + [("user", "Respond with a real output.")]}
        return {"messages": result}


def _root(url: str) -> str | None:
    """The SDK adds /v1/messages itself, so https://host/v1 becomes https://host."""
    url = url.strip().rstrip("/")
    return url.removesuffix("/v1") or None


_key = os.environ["CLAUDE_API_KEY"]
llm = ChatAnthropic(
    model=os.environ.get("CLAUDE_MODEL", "claude-haiku-4-5"),
    api_key=_key,
    base_url=_root(os.environ.get("CLAUDE_BASE_URL", "")),
    # This SDK sends the key as a Bearer token; proxies that serve Anthropic's API check x-api-key.
    default_headers={"x-api-key": _key},
    max_tokens=16000,
)

primary_assistant_prompt = ChatPromptTemplate.from_messages(
    [
        (
            "system",
            "You are a helpful customer support assistant for Swiss Airlines. "
            " Use the provided tools to search for flights, company policies, and other information to assist the user's queries. "
            " When searching, be persistent. Expand your query bounds if the first search returns no results. "
            " If a search comes up empty, expand your search before giving up."
            "\n\nCurrent user:\n<User>\n{user_info}\n</User>"
            "\nCurrent time: {time}.",
        ),
        ("placeholder", "{messages}"),
    ]
).partial(time=datetime.now)

part_1_tools = [
    fetch_user_flight_information,
    search_flights,
    lookup_policy,
    update_ticket_to_new_flight,
    cancel_ticket,
    search_car_rentals,
    book_car_rental,
    update_car_rental,
    cancel_car_rental,
    search_hotels,
    book_hotel,
    update_hotel,
    cancel_hotel,
    search_trip_recommendations,
    book_excursion,
    update_excursion,
    cancel_excursion,
]
if os.environ.get("TAVILY_API_KEY"):
    from langchain_tavily import TavilySearch

    part_1_tools.insert(0, TavilySearch(max_results=1))

part_1_assistant_runnable = primary_assistant_prompt | llm.bind_tools(part_1_tools)

builder = StateGraph(State)
builder.add_node("assistant", Assistant(part_1_assistant_runnable))
builder.add_node("tools", create_tool_node_with_fallback(part_1_tools))
builder.add_edge(START, "assistant")
builder.add_conditional_edges("assistant", tools_condition)
builder.add_edge("tools", "assistant")

graph = builder.compile().with_config(configurable={"passenger_id": DEFAULT_PASSENGER_ID})
