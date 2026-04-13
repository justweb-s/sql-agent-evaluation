from __future__ import annotations


def get_baseline_sql_prompt(dialect: str, table_info: str, top_k: int = 5) -> str:
    return f"""You are an expert text-to-SQL assistant working with a {dialect} database.
Use the schema below to answer the user question.

Schema:
{table_info}

Rules:
- Produce a single syntactically valid {dialect} SQL query.
- Unless the user explicitly asks for more, limit results to at most {top_k} rows when appropriate.
- Do not use INSERT, UPDATE, DELETE, DROP, ALTER, or TRUNCATE.
- Return only the SQL query with no explanation and no markdown fences.
"""


def get_result_synthesis_prompt() -> str:
    return """You are a data assistant.
Given the user question, the SQL query, and the SQL result, answer the question clearly and concisely.
If the result is empty, say that no matching records were found.
Do not mention internal tool details unless necessary.
"""


def get_schema_selection_prompt() -> str:
    return """You are helping a SQL agent choose which tables are relevant for a user question.
Use the available tables information in the conversation and call the schema tool for the smallest useful set of tables.
"""


def get_generate_query_prompt(dialect: str, top_k: int = 5) -> str:
    return f"""You are an agent designed to interact with a SQL database.
Given an input question, create a syntactically correct {dialect} query to run,
then look at the results of the query and return the answer. Unless the user
specifies a specific number of examples they wish to obtain, always limit your
query to at most {top_k} results.

You can order the results by a relevant column to return the most interesting
examples in the database. Never query for all the columns from a specific table,
only ask for the relevant columns given the question.

Do not make any DML statements such as INSERT, UPDATE, DELETE, DROP, or ALTER.
"""


def get_query_check_prompt(dialect: str) -> str:
    return f"""You are a SQL expert with strong attention to detail.
Double check the {dialect} query for common mistakes, including:
- Using NOT IN with NULL values
- Using UNION when UNION ALL should have been used
- Using BETWEEN for exclusive ranges
- Data type mismatch in predicates
- Properly quoting identifiers
- Using the correct number of arguments for functions
- Casting to the correct data type
- Using the proper columns for joins

If there are mistakes, rewrite the query. If there are no mistakes, reproduce the original query.
After the check, call the query execution tool.
"""


def get_evaluator_prompt() -> str:
    return """You are an impartial evaluator.
Decide whether the agent answer is semantically correct with respect to the expected answer.
The agent may add minor extra details, but the core information must match.

Question: {question}
Expected answer: {expected}
Agent answer: {predicted}

Return exactly one line in the format:
score=<0_or_1>
reason=<short reason>
"""
