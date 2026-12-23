"""Session 10: answer a question from the Larkhaven sample documents.

Run it from the session-10 folder:

    python answer.py "How long do I have to fight a parking ticket?"

It does the last two steps of the pipeline. It searches the chunks for the
ones most likely to hold the answer (retrieve), then gives them to the model
along with the question (generate).

Add these at the end:

    --show-prompt        print the exact text the model was given
    --search keyword     use a different search (hybrid if you leave it off)
    --k 6                give the model 6 chunks (4 if you leave it off)
    --bad-first-reply    pretend the model's first reply was not usable,
                         to see what the code does about it

As it starts, this file pastes the chunks above the question and shows
whatever the model says. Tonight's three exercises change that. You change
three things in this file:

    Exercise 1   SYSTEM_PROMPT   the instructions
    Exercise 2   build_prompt    labeling each passage with its file and page
    Exercise 3   read_reply      checking the model's reply in code

This is the same kind of work as pipeline/generate.py in your Project 2
repository. The names are close, but the code is not the same.
"""
import argparse
import json
import os

from dotenv import load_dotenv
from openai import OpenAI

from search import MODES, NEEDS_EMBEDDINGS, load_chunks, load_vectors, search, where

# ---------- Exercise 1: the instructions ----------
# The model gets these with every question. As they start, they say nothing
# about the documents, so the model is free to ignore the passages, add to
# them from its own memory, or guess.
SYSTEM_PROMPT = """You are a helpful AI assistant. You will be provded some source documents, but
they may not contain all the information you need. Sometimes you will need to read between the lines.
Never use the phrase \"Based on the documents provided\". Just get right to your answer.
Always cite your sources using the format [Source: filename.pdf#page] after each sentence that uses information from a source. 
If you use information from multiple sources in a sentence, cite them all at the end of the sentence.

Put your answer in a JSON object with the answer, the sources you used, and whether the documents covered the question.
Your answer should only contain JSON nothing else.
The fields should be answer (a string), sources (a list of strings), and covered (a boolean).
example output:
{
    "answer": "You have 30 days to appeal a parking ticket.",
    "sources": ["parking-permit-regulations.pdf#3", "council-minutes-2026-03-12.pdf#2"],
    "covered": true
}
"""

# ---------- Exercise 2: label each passage ----------

def build_prompt(question, chunks):
    """Build the messages sent to the model: the instructions, the passages, then the question.

    `chunks` is the list the search found. Each chunk is a dictionary, and
    where(chunk) gives the file and page it came from, like
    "parking-permit-regulations.pdf#3".

    As it starts, the passages are pasted one after another with nothing to
    say where each one came from. The model can't name a source it was
    never told.

    What to build: put a label in front of each passage, like
    [parking-permit-regulations.pdf#3], so the model can say which passages
    it used.
    """
    passages = "\n\n".join(f"[{where(chunk)}] {chunk['text']}" for chunk in chunks)
    return [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{passages}\n\n{question}"},
    ]


# ---------- Exercise 3: check the reply ----------
def read_reply(reply, chunks):
    """Turn the model's reply into a dictionary with three parts, after checking it.

    The three parts:
        "answer"    the text to show the user
        "sources"   a list of the passages the answer came from, each written
                    the way where(chunk) writes it, like
                    "parking-permit-regulations.pdf#3"
        "covered"   True, or False when the documents don't have the answer

    As it starts, this uses the reply as it is. It lists no sources, always
    says the question was covered, and never raises an error.

    What to build: your instructions ask the model to reply as a JSON object
    with those three parts. This function reads the reply and checks it:

    1. The reply can be read as JSON. Models often put a line of three
       backticks before and after the JSON, so remove those lines first.
    2. All three parts are there, and each is the right kind of value: text,
       a list, and True or False.
    3. Every source is one of the passages that were given.

    When a check fails, raise an error that says what is wrong, for example:
        raise ValueError("The reply is not JSON.")

    To test this function on five saved replies: python check_replies.py
    """
    # Remove any lines starting with three backticks, which the model sometimes adds around the JSON
    reply = "\n".join(line for line in reply.splitlines() if not line.startswith("```"))

    print(f"Raw reply: {reply}")

    # Try to parse the reply as JSON
    try:
        reply_dict = json.loads(reply)
    except json.JSONDecodeError:
        raise ValueError("The reply is not valid JSON.")

    print(f"Reply dictionary: {reply_dict}")

    # Check that all required fields are present and have the correct types
    if not isinstance(reply_dict.get("answer"), str):
        raise ValueError("The 'answer' field is missing or not a string.")
    if not isinstance(reply_dict.get("sources"), list):
        raise ValueError("The 'sources' field is missing or not a list.")
    if not isinstance(reply_dict.get("covered"), bool):
        raise ValueError("The 'covered' field is missing or not a boolean.")

    # Check that all sources are valid
    for source in reply_dict["sources"]:
        if source not in [where(chunk) for chunk in chunks]:
            raise ValueError(f"The source '{source}' is not one of the provided passages.")

    return reply_dict


# ---------- The code below is finished. You don't need to change it. ----------

# A reply that is not usable. --bad-first-reply puts it in place of the
# model's real first reply.
BAD_REPLY = "The appeal deadline is in the parking regulations. Let me know if you need anything else!"

_client = None


def ask_model(messages):
    """Send the messages to the chat model and return its reply as text."""
    global _client
    if _client is None:
        load_dotenv()
        missing = [name for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL") if not os.environ.get(name)]
        if missing:
            raise SystemExit(f"❌ .env is missing {', '.join(missing)}. "
                             "Go up one folder (cd ..), run python setup_check.py, then come back (cd session-10).")
        _client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"])
    response = _client.chat.completions.create(
        model=os.environ["LLM_MODEL"],
        max_tokens=500,
        messages=messages,
    )
    return response.choices[0].message.content or ""


def generate_answer(question, chunks, bad_first_reply=False):
    """Ask the model, check its reply, and ask one more time if the check fails.

    Returns a dictionary with everything that happened, so it can be printed
    or saved:
        "messages"   what the model was given
        "replies"    the model's replies, as text: one, or two if it was asked again
        "problem"    what was wrong with the first reply, if anything
        "result"     the checked reply from read_reply, or None if both tries failed
    """
    messages = build_prompt(question, chunks)
    reply = BAD_REPLY if bad_first_reply else ask_model(messages)
    outcome = {"messages": messages, "replies": [reply], "problem": None, "result": None}
    try:
        outcome["result"] = read_reply(reply, chunks)
        return outcome
    except Exception as error:
        outcome["problem"] = str(error)

    # The second try. The model sees its own first reply and what was wrong
    # with it, and is asked again.
    second_messages = messages + [
        {"role": "assistant", "content": reply},
        {"role": "user", "content": f"That reply could not be used: {outcome['problem']} "
                                    "Reply again, following the instructions exactly."},
    ]
    second_reply = ask_model(second_messages)
    outcome["replies"].append(second_reply)
    try:
        outcome["result"] = read_reply(second_reply, chunks)
    except Exception as error:
        outcome["problem"] = f"First try: {outcome['problem']} Second try: {error}"
    return outcome


def find_chunks(question, mode, k):
    """The retrieve step: the k chunks most likely to hold the answer."""
    chunks = load_chunks()
    vectors = load_vectors(chunks) if mode in NEEDS_EMBEDDINGS else None
    return [chunk for chunk, _ in search(question, mode, chunks, vectors, k)]


def main():
    parser = argparse.ArgumentParser(description="Answer a question from the Larkhaven sample documents.")
    parser.add_argument("question")
    parser.add_argument("--search", default="hybrid", choices=MODES, help="which kind of search finds the chunks")
    parser.add_argument("--k", type=int, default=4, help="how many chunks the model is given")
    parser.add_argument("--show-prompt", action="store_true", help="print the exact text the model was given")
    parser.add_argument("--bad-first-reply", action="store_true",
                        help="pretend the model's first reply was not usable")
    args = parser.parse_args()

    chunks = find_chunks(args.question, args.search, args.k)
    outcome = generate_answer(args.question, chunks, args.bad_first_reply)

    print(f"Question: {args.question}")
    print(f"Search:   {args.search}, {len(chunks)} chunks given to the model: "
          + ", ".join(where(chunk) for chunk in chunks))

    if args.show_prompt:
        for message in outcome["messages"]:
            print()
            print(f"========== What the model was given: {message['role']} ==========")
            print(message["content"])
        print("=" * 60)

    if len(outcome["replies"]) == 2:
        print()
        print("The first reply:")
        print(outcome["replies"][0])
        print()
        print(f"read_reply said: {outcome['problem'].removeprefix('First try: ').split(' Second try: ')[0]}")
        print("So the model was asked one more time.")

    print()
    result = outcome["result"]
    if result is None:
        print("❌ No usable answer after two tries.")
        print(outcome["problem"])
        print()
        print("The last reply:")
        print(outcome["replies"][-1])
        return

    print("Answer:", result["answer"])
    print()
    print("Sources:", ", ".join(result["sources"]) if result["sources"] else "none listed")
    print("Covered:", "yes" if result["covered"] else "no, the documents don't have the answer")


if __name__ == "__main__":
    main()
