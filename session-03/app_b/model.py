"""Everything that talks to the language model."""

import os

from dotenv import load_dotenv
from openai import OpenAI, APIError


class ModelError(Exception):
    """The model call failed; the message is a plain reason you can show the user."""


def create_client():
    """Connect to the provider using the address and key saved in .env."""
    load_dotenv()
    return OpenAI(
        base_url=os.environ["LLM_BASE_URL"],
        api_key=os.environ["LLM_API_KEY"],
    )


def build_system_prompt(settings):
    """Turn the persona settings into the system prompt."""
    assistant = settings["assistant"]
    persona = assistant["persona"]

    prompt = f"You are {assistant['name']}, {persona['role']}. "
    prompt += f"Your tone is {persona['tone']}.\n"
    prompt += "Always follow these rules:\n"
    for rule in persona["rules"]:
        prompt += f"- {rule}\n"
    return prompt


# def build_messages(settings, history):
#     """Put the system prompt in front of the conversation so far."""
#     system_message = {"role": "system", "content": build_system_prompt(settings)}
#     return [system_message] + history

def build_messages(settings, history):
    """Put the system prompt in front of the conversation so far."""
    system_message = {"role": "system", "content": build_system_prompt(settings)}
    max_turns = settings["history"]["max_turns"]
    recent_history = history[-max_turns * 2:] if max_turns else history
    return [system_message] + recent_history


def ask_model(client, settings, history):
    """Send the conversation to the model. Returns the reply and stats,
    or raises ModelError with a plain-words reason so the caller can report it."""
    try:
        messages = build_messages(settings, history)
        response = client.chat.completions.create(
            model=settings["model"]["name"],
            messages=messages,
            max_tokens=settings["model"].get("max_tokens", 200),
            temperature=settings["model"].get("temperature", 0.7),
        )
    except APIError as err:
        # Connection, rate limit, or a rejected request.
        raise ModelError(f"the model didn't answer: {err}") from err
    except KeyError as err:
        # A value we need is missing from settings.json (a typo'd key, etc.).
        raise ModelError(f"settings.json is missing {err}") from err

    return {
        "reply": response.choices[0].message.content,
        "messages_sent": len(messages),
        "tokens_in": response.usage.prompt_tokens,
        "tokens_out": response.usage.completion_tokens,
    }
