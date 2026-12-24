"""Session 12: the agent loop.

The activity scripts use this file. You don't need to change it, but it is
worth reading: run_agent, at the bottom, is the whole agent.

    1. Send the model the conversation and the list of tools.
    2. If it asks for tools, run them and add the results to the conversation.
    3. Go back to 1. Stop when the model answers without asking for a tool.
"""
import json
import os

from dotenv import load_dotenv
from openai import APIError, APIStatusError, OpenAI

from shop_tools import SYSTEM_PROMPT, needs_approval

MAX_STEPS = 12  # the most times we call the model for one question

_client = None


def call_model(messages, tools):
    """Send the conversation and the tools to the model, and return its reply.

    The key, the provider's address and the model all come from the .env file
    at the top of the repository.
    """
    global _client
    if _client is None:
        load_dotenv()
        missing = [name for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL") if not os.environ.get(name)]
        if missing:
            raise SystemExit(f"❌ .env is missing {', '.join(missing)}. "
                             "Go up one folder (cd ..), run python setup_check.py, then come back (cd session-12).")
        _client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"], timeout=60)
        print("MODEL:", os.environ["LLM_MODEL"])
    model = os.environ["LLM_MODEL"]

    # What the model sees of each tool. It never sees the function's code.
    options = {}
    if tools:
        options["tools"] = [{"type": "function", "function": {
            "name": tool["name"], "description": tool["description"], "parameters": tool["parameters"],
        }} for tool in tools]
    try:
        response = _client.chat.completions.create(model=model, messages=messages, max_tokens=3000, **options)
    except APIStatusError as error:
        cant_use_tools = ""
        if tools and error.status_code in (400, 404, 422):
            cant_use_tools = ("Some models can't use tools. If setup_check.py works but this doesn't, try another model:\n"
                              "go up one folder (cd ..) and run python setup_check.py --switch.\n")
        raise SystemExit(f"❌ The provider returned error {error.status_code} for the model {model}.\n"
                         f"{cant_use_tools}"
                         "To check your key, go up one folder (cd ..) and run python setup_check.py.\n"
                         f"Details: {error}")
    except APIError as error:
        raise SystemExit(f"❌ Couldn't get a reply from the model. Wait a minute and try again.\nDetails: {error}")
    if not response.choices:
        raise SystemExit("❌ The provider sent back an empty reply. Try again.")
    return response.choices[0].message


def person_approves(name, arguments):
    print(f"\n  APPROVAL NEEDED: {name} {json.dumps(arguments)}")
    return input("  You are the shop's staff. Approve this? (y/n) ").strip().lower() in ("y", "yes")


def run_tool(name, arguments_text, tools):
    """Run the tool the model asked for, and return the result as text.

    If something goes wrong, the error is returned as text too, so the model
    can read it and decide what to do.
    """
    functions = {tool["name"]: tool["function"] for tool in tools}
    if name not in functions:
        return f"Error: there is no tool called {name}"
    try:
        arguments = json.loads(arguments_text or "{}")
        if needs_approval(name, arguments) and not person_approves(name, arguments):
            return "NOT DONE: a person looked at this action and said no."
        result = functions[name](**arguments)
    except Exception as error:
        return f"Error: {error}"
    return result if isinstance(result, str) else json.dumps(result)


def shorten(text, limit=1000):
    return text if len(text) <= limit else text[:limit] + " ..."


def run_agent(question, tools):
    """Answer one question, printing each step. Returns the answer, or None if it hit the step limit."""
    print("CUSTOMER:", question)
    print("TOOLS:", ", ".join(tool["name"] for tool in tools) or "none")
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": question},
    ]
    for _ in range(MAX_STEPS):
        reply = call_model(messages, tools)
        messages.append(reply.model_dump(exclude_none=True))

        if not reply.tool_calls:
            print("\nAGENT:", reply.content)
            return reply.content

        if reply.content:
            print("\nAGENT:", reply.content.strip())
        for call in reply.tool_calls:
            print("\n  AGENT USES", call.function.name, call.function.arguments)
            result = run_tool(call.function.name, call.function.arguments, tools)
            print("  RESULT", shorten(result))
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    print(f"\nStopped: the agent used all {MAX_STEPS} steps without answering.")
    return None
