from __future__ import annotations

import time
from uuid import uuid4

from langchain_community.agent_toolkits import SQLDatabaseToolkit
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from src.prompts import (
    get_baseline_sql_prompt,
    get_generate_query_prompt,
    get_query_check_prompt,
    get_result_synthesis_prompt,
    get_schema_selection_prompt,
)
from src.schemas import AgentResult


def build_llm(model_name: str, temperature: float = 0) -> ChatOpenAI:
    return ChatOpenAI(model=model_name, temperature=temperature)


def get_sql_tools(db, llm):
    toolkit = SQLDatabaseToolkit(db=db, llm=llm)
    tools = toolkit.get_tools()
    return {tool.name: tool for tool in tools}


def clean_sql_query(text: str) -> str:
    cleaned = text.strip()
    if cleaned.startswith("```"):
        parts = [part for part in cleaned.split("```") if part.strip()]
        if parts:
            cleaned = parts[0].replace("sql", "", 1).strip()
    return cleaned.strip()


def run_baseline_agent(question: str, db, model_name: str, top_k: int = 5) -> AgentResult:
    start_time = time.perf_counter()
    llm = build_llm(model_name=model_name, temperature=0)

    try:
        table_info = db.get_table_info()
        sql_prompt = get_baseline_sql_prompt(dialect=db.dialect, table_info=table_info, top_k=top_k)
        sql_response = llm.invoke([
            SystemMessage(content=sql_prompt),
            HumanMessage(content=question),
        ])
        sql_query = clean_sql_query(sql_response.content)

        raw_result = db.run_no_throw(sql_query)
        if isinstance(raw_result, str) and raw_result.lower().startswith("error"):
            latency = time.perf_counter() - start_time
            return AgentResult(
                agent_type="baseline",
                question=question,
                final_answer="",
                success=False,
                error=raw_result,
                latency_seconds=latency,
                sql_query=sql_query,
                raw_result=raw_result,
                intermediate_steps=2,
            )

        answer_prompt = get_result_synthesis_prompt()
        answer_response = llm.invoke([
            SystemMessage(content=answer_prompt),
            HumanMessage(
                content=(
                    f"Question: {question}\n"
                    f"SQL query: {sql_query}\n"
                    f"SQL result: {raw_result}"
                )
            ),
        ])
        latency = time.perf_counter() - start_time
        return AgentResult(
            agent_type="baseline",
            question=question,
            final_answer=answer_response.content.strip(),
            success=True,
            error=None,
            latency_seconds=latency,
            sql_query=sql_query,
            raw_result=str(raw_result),
            intermediate_steps=3,
        )
    except Exception as exc:
        latency = time.perf_counter() - start_time
        return AgentResult(
            agent_type="baseline",
            question=question,
            final_answer="",
            success=False,
            error=str(exc),
            latency_seconds=latency,
            sql_query=None,
            raw_result=None,
            intermediate_steps=0,
        )


def _extract_last_query_from_messages(messages: list) -> str | None:
    for message in reversed(messages):
        tool_calls = getattr(message, "tool_calls", None)
        if not tool_calls:
            continue
        for tool_call in reversed(tool_calls):
            if tool_call.get("name") == "sql_db_query":
                return tool_call.get("args", {}).get("query")
    return None


def _extract_last_tool_result(messages: list) -> str | None:
    for message in reversed(messages):
        if isinstance(message, ToolMessage) and getattr(message, "name", "") == "sql_db_query":
            return str(message.content)
    return None


def build_structured_agent(db, model_name: str, top_k: int = 5):
    llm = build_llm(model_name=model_name, temperature=0)
    tools = get_sql_tools(db=db, llm=llm)

    get_schema_tool = tools["sql_db_schema"]
    list_tables_tool = tools["sql_db_list_tables"]
    run_query_tool = tools["sql_db_query"]

    get_schema_node = ToolNode([get_schema_tool], name="get_schema")
    run_query_node = ToolNode([run_query_tool], name="run_query")

    schema_prompt = get_schema_selection_prompt()
    query_prompt = get_generate_query_prompt(dialect=db.dialect, top_k=top_k)
    query_check_prompt = get_query_check_prompt(dialect=db.dialect)

    def list_tables(state: MessagesState):
        tool_call = {
            "name": "sql_db_list_tables",
            "args": {},
            "id": f"list_tables_{uuid4().hex}",
            "type": "tool_call",
        }
        tool_call_message = AIMessage(content="", tool_calls=[tool_call])
        tool_message = list_tables_tool.invoke(tool_call)
        response = AIMessage(content=f"Available tables: {tool_message.content}")
        return {"messages": [tool_call_message, tool_message, response]}

    def call_get_schema(state: MessagesState):
        llm_with_tools = llm.bind_tools([get_schema_tool], tool_choice="any")
        response = llm_with_tools.invoke([
            SystemMessage(content=schema_prompt),
            *state["messages"],
        ])
        return {"messages": [response]}

    def generate_query(state: MessagesState):
        llm_with_tools = llm.bind_tools([run_query_tool])
        response = llm_with_tools.invoke([
            SystemMessage(content=query_prompt),
            *state["messages"],
        ])
        return {"messages": [response]}

    def check_query(state: MessagesState):
        tool_call = state["messages"][-1].tool_calls[0]
        query = tool_call["args"]["query"]
        llm_with_tools = llm.bind_tools([run_query_tool], tool_choice="any")
        response = llm_with_tools.invoke([
            SystemMessage(content=query_check_prompt),
            HumanMessage(content=query),
        ])
        response.id = state["messages"][-1].id
        return {"messages": [response]}

    def should_continue(state: MessagesState):
        last_message = state["messages"][-1]
        return "check_query" if getattr(last_message, "tool_calls", None) else END

    builder = StateGraph(MessagesState)
    builder.add_node("list_tables", list_tables)
    builder.add_node("call_get_schema", call_get_schema)
    builder.add_node("get_schema", get_schema_node)
    builder.add_node("generate_query", generate_query)
    builder.add_node("check_query", check_query)
    builder.add_node("run_query", run_query_node)

    builder.add_edge(START, "list_tables")
    builder.add_edge("list_tables", "call_get_schema")
    builder.add_edge("call_get_schema", "get_schema")
    builder.add_edge("get_schema", "generate_query")
    builder.add_conditional_edges("generate_query", should_continue)
    builder.add_edge("check_query", "run_query")
    builder.add_edge("run_query", "generate_query")

    return builder.compile()


def run_structured_agent(question: str, db, model_name: str, top_k: int = 5, compiled_agent=None) -> AgentResult:
    start_time = time.perf_counter()

    try:
        agent = compiled_agent or build_structured_agent(db=db, model_name=model_name, top_k=top_k)
        response = agent.invoke({"messages": [("user", question)]})
        messages = response["messages"]
        final_message = messages[-1]
        latency = time.perf_counter() - start_time
        return AgentResult(
            agent_type="structured",
            question=question,
            final_answer=getattr(final_message, "content", "").strip(),
            success=True,
            error=None,
            latency_seconds=latency,
            sql_query=_extract_last_query_from_messages(messages),
            raw_result=_extract_last_tool_result(messages),
            intermediate_steps=len(messages),
        )
    except Exception as exc:
        latency = time.perf_counter() - start_time
        return AgentResult(
            agent_type="structured",
            question=question,
            final_answer="",
            success=False,
            error=str(exc),
            latency_seconds=latency,
            sql_query=None,
            raw_result=None,
            intermediate_steps=0,
        )
