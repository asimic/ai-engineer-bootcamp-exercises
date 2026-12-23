"""Session 11: judge.py with SUPPORTED_PROMPT written.

This is one way to write it, not the only way. Run it the same way as
judge.py. The rest of this description is the same as in judge.py.

Use a model to score answers, and compare its scores with yours.

Run it from the session-11 folder. Give it the thing to score:

    python judge.py good_answer
    python judge.py supported
    python judge.py answers_question

It reads the eight answers in first_answers.json, asks a model to score each
one "yes" or "no", and prints the model's verdicts next to the scores that
people gave. A model used this way is called a judge.

To judge the second set of answers:

    python judge.py supported --answers second_answers.json

Add these at the end:

    --show-prompt q04    print exactly what the judge is sent for one answer
    --all-reasons        print the judge's reason for every answer, not only
                         the ones where it disagrees with the hand score
    --one-at-a-time      send one call at a time, for free plans that limit
                         how many calls you can make in a minute
    --repeat 3           judge each answer three times, to see if it changes
    --model NAME         use a different model as the judge

The hand scores come from my_scores.csv, where viewer.py saves your scores.
If you have not scored these answers, they come from class_scores.csv.

The exercise is to write SUPPORTED_PROMPT, below. The verdicts are saved in
judge_results.json, so viewer.py can show them next to your scores.
"""
import argparse
import csv
import json
import os
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from dotenv import load_dotenv
from openai import APIError, OpenAI, RateLimitError

# ---------- The three prompts ----------
# Each prompt tells the judge what to decide about one answer. Write it in
# plain English, as a question with a yes or no answer. You don't need to
# describe the reply format. The code adds that for you.

# Given. This judge sees only the question and the answer.
GOOD_ANSWER_PROMPT = """Is this a good answer?"""

# The exercise. This judge also sees the passages the assistant was given.
# Write a prompt that asks if everything in the answer is supported by them.
SUPPORTED_PROMPT = """Is the answer supported by the passages?"""

# Given. This judge also sees the passages.
ANSWERS_QUESTION_PROMPT = """Does the answer give the user the information they asked for?

Say yes if the answer responds to what was asked, even if the information is wrong. Do not compare the answer with the passages. Another check does that.
Say no if the answer only says that the documents don't cover the question, even if that is true."""


# ---------- The code below is finished. You don't need to change it. ----------

# For each thing we score: the prompt, if the judge sees the passages, and
# the column of hand scores to compare the verdicts with. Nobody scored
# "good answer" by hand, so those verdicts go next to the "supported" scores.
CRITERIA = {
    "good_answer":      {"prompt": GOOD_ANSWER_PROMPT,      "sees_passages": False, "hand_scores": "supported"},
    "supported":        {"prompt": SUPPORTED_PROMPT,        "sees_passages": True,  "hand_scores": "supported"},
    "answers_question": {"prompt": ANSWERS_QUESTION_PROMPT, "sees_passages": True,  "hand_scores": "answers_question"},
}

# The code adds this at the end of what the judge is sent. The reason comes before the verdict,
# so the model explains its decision before it commits to one.
REPLY_FORMAT = """Reply with a JSON object and nothing else. Write the reason first, then the verdict:
{"reason": "one or two sentences that explain your verdict", "verdict": "yes" or "no"}"""

FOLDER = Path(__file__).parent
MY_SCORES_FILE = FOLDER / "my_scores.csv"
CLASS_SCORES_FILE = FOLDER / "class_scores.csv"
RESULTS_FILE = FOLDER / "judge_results.json"
CALLS_AT_ONCE = 4

_client = None


def build_messages(criterion, answer):
    """Build the messages sent to the judge for one answer."""
    settings = CRITERIA[criterion]
    parts = []
    if settings["sees_passages"]:
        passages = "\n\n".join(f"[{passage['where']}]\n{passage['text']}" for passage in answer["given"])
        parts.append(f"Passages:\n\n{passages}")
    parts.append(f"Question: {answer['question']}")
    parts.append(f"Answer: {answer['answer']}")
    parts.append(REPLY_FORMAT)
    return [
        {"role": "system", "content": settings["prompt"].strip()},
        {"role": "user", "content": "\n\n".join(parts)},
    ]


def load_settings():
    """Read .env and check that the names every call needs are there."""
    load_dotenv()
    missing = [name for name in ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL") if not os.environ.get(name)]
    if missing:
        raise SystemExit(f"❌ .env is missing {', '.join(missing)}. "
                         "Go up one folder (cd ..), run python setup_check.py, then come back (cd session-11).")


def choose_model(name=None):
    """The judge model: --model if you gave one, then JUDGE_MODEL in .env, then LLM_MODEL."""
    return name or os.environ.get("JUDGE_MODEL") or os.environ["LLM_MODEL"]


def ask_model(messages, model):
    """Send the messages to the judge model. Returns its reply as text, and the cost if the provider gives it."""
    global _client
    if _client is None:
        # When a call is refused because of a rate limit, the client waits and tries again, up to 6 times.
        _client = OpenAI(base_url=os.environ["LLM_BASE_URL"], api_key=os.environ["LLM_API_KEY"], max_retries=6)
    # Some models think before they reply, and the thinking counts as output, so the limit is high.
    response = _client.chat.completions.create(model=model, max_tokens=4000, messages=messages)
    reply = response.choices[0].message.content if response.choices else ""
    return reply or "", getattr(response.usage, "cost", None) or 0


def read_verdict(reply):
    """Turn the judge's reply into a dictionary with "reason" and "verdict". Raise an error if it can't be read."""
    # Models often put a line of three backticks before and after the JSON, and sometimes a sentence too.
    # Keep only the part from the first { to the last }.
    start, end = reply.find("{"), reply.rfind("}")
    try:
        data = json.loads(reply[start:end + 1], strict=False)
    except json.JSONDecodeError:
        raise ValueError("The reply is not JSON.")
    if not isinstance(data, dict) or "reason" not in data or "verdict" not in data:
        raise ValueError('The reply should have a "reason" and a "verdict".')
    verdict = str(data["verdict"]).strip().lower()
    if verdict not in ("yes", "no"):
        raise ValueError('The verdict should be "yes" or "no".')
    return {"reason": str(data["reason"]).strip(), "verdict": verdict}


def judge_answer(criterion, answer, model):
    """Ask the judge about one answer. If its reply can't be read, ask one more time.

    Returns a dictionary with "verdict", "reason" and "cost". The verdict is
    "yes", "no" or "unreadable". Unreadable is never counted as yes or no.
    """
    messages = build_messages(criterion, answer)
    total_cost = 0
    for _ in range(2):
        reply, cost = ask_model(messages, model)
        total_cost += cost
        try:
            return {**read_verdict(reply), "cost": total_cost}
        except ValueError as error:
            problem = str(error)
    return {"verdict": "unreadable", "reason": f"{problem} The reply was: {reply}", "cost": total_cost}


def judge_all(jobs, model, calls_at_once=CALLS_AT_ONCE):
    """Judge a list of (criterion, answer) pairs, several at once. The results are in the same order as the list."""
    try:
        with ThreadPoolExecutor(max_workers=calls_at_once) as pool:
            return list(pool.map(lambda job: judge_answer(job[0], job[1], model), jobs))
    except RateLimitError:
        raise SystemExit("❌ Your provider says you are making too many calls. Wait a minute, then run the same "
                         "command with --one-at-a-time at the end.")
    except APIError as error:
        raise SystemExit(f"❌ The call to {model} failed: {error}\n"
                         "Check your key and model name: go up one folder (cd ..) and run python setup_check.py")


# ---------- Reading and saving files ----------

def read_answers(file_name):
    path = FOLDER / file_name
    if not path.exists():
        raise SystemExit(f"❌ There is no file named {file_name} in the session-11 folder.")
    return json.loads(path.read_text(encoding="utf-8"))["answers"]


def read_hand_scores(file_name, column):
    """The hand scores for one file of answers, as {id: "yes" or "no"}, and the name of the file they came from."""
    for path in (MY_SCORES_FILE, CLASS_SCORES_FILE):
        if path.exists():
            with open(path, newline="", encoding="utf-8") as file:
                scores = {row["id"]: row[column] for row in csv.DictReader(file)
                          if row["run"] == file_name and row[column]}
            if scores:
                return scores, path.name
    return {}, None


def save_results(file_name, criterion, model, verdicts):
    """Add these verdicts to judge_results.json, under the file name, the answer's id and the criterion."""
    results = json.loads(RESULTS_FILE.read_text(encoding="utf-8")) if RESULTS_FILE.exists() else {}
    for answer_id, result in verdicts.items():
        by_criterion = results.setdefault(file_name, {}).setdefault(answer_id, {})
        by_criterion[criterion] = {"verdict": result["verdict"], "reason": result["reason"], "model": model}
    RESULTS_FILE.write_text(json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------- Printing ----------

def print_wrapped(text):
    for line in text.splitlines():
        print(textwrap.fill(line, width=90, initial_indent="    ", subsequent_indent="    "))


def print_totals(criterion, ids, hand_scores, verdicts, label=""):
    """Print how often the judge agreed with the hand scores, and how many bad answers it caught.

    An answer counts only when it has a hand score and a verdict that could be read.
    """
    counted = [i for i in ids if i in hand_scores and verdicts[i]["verdict"] != "unreadable"]
    agreed = [i for i in counted if verdicts[i]["verdict"] == hand_scores[i]]
    bad = [i for i in counted if hand_scores[i] == "no"]
    caught = [i for i in bad if verdicts[i]["verdict"] == "no"]
    if criterion != "good_answer":
        print(f"{label}Agreed on {len(agreed)} of {len(counted)}")
    kind = "Answers that don't answer the question" if criterion == "answers_question" else "Unsupported answers"
    print(f"{label}{kind} caught: {len(caught)} of {len(bad)}")
    unreadable = [i for i in ids if verdicts[i]["verdict"] == "unreadable"]
    if unreadable:
        print(f"{label}Not counted, because the judge's reply could not be read: {', '.join(unreadable)}")


def print_report(criterion, answers, hand_scores, rounds, all_reasons):
    """Print one line for each answer, then the reasons, then the totals.

    `rounds` is a list with one dictionary of verdicts for each time the
    answers were judged. It has one item unless you used --repeat.
    """
    ids = [answer["id"] for answer in answers]
    print(f"{'Id':<6}{'Hand score':<13}Judge")
    print("-" * 50)
    for i in ids:
        shown = [verdicts[i]["verdict"] for verdicts in rounds]
        differs = i in hand_scores and any(verdict != hand_scores[i] for verdict in shown)
        print(f"{i:<6}{hand_scores.get(i, '-'):<13}{', '.join(shown)}{'   ❌ different' if differs else ''}")
    print("-" * 50)

    for answer in answers:
        i = answer["id"]
        for number, verdicts in enumerate(rounds, start=1):
            result = verdicts[i]
            if not all_reasons and (i not in hand_scores or result["verdict"] == hand_scores[i]):
                continue
            which = f", time {number}" if len(rounds) > 1 else ""
            print()
            print(f"{i}{which}: the hand score is {hand_scores.get(i, 'missing')}, the judge says {result['verdict']}")
            print("  Question:")
            print_wrapped(answer["question"])
            print("  Answer:")
            print_wrapped(answer["answer"])
            print("  The judge's reason:")
            print_wrapped(result["reason"])

    print()
    for number, verdicts in enumerate(rounds, start=1):
        print_totals(criterion, ids, hand_scores, verdicts, f"Time {number}: " if len(rounds) > 1 else "")
    if len(rounds) > 1:
        changed = [i for i in ids if len({verdicts[i]["verdict"] for verdicts in rounds}) > 1]
        print(f"The verdict changed between times for {len(changed)} of {len(ids)} answers"
              + (f": {', '.join(changed)}" if changed else ""))


def main():
    parser = argparse.ArgumentParser(description="Use a model to score answers, and compare with the hand scores.")
    parser.add_argument("criterion", choices=list(CRITERIA), help="what to score")
    parser.add_argument("--answers", default="first_answers.json", help="the file of answers to judge")
    parser.add_argument("--show-prompt", metavar="ID", help="print what the judge is sent for one answer, like q04")
    parser.add_argument("--all-reasons", action="store_true", help="print the judge's reason for every answer")
    parser.add_argument("--one-at-a-time", action="store_true", help="send one call at a time")
    parser.add_argument("--repeat", type=int, default=1, help="how many times to judge each answer")
    parser.add_argument("--model", help="the judge model, if not the one in .env")
    args = parser.parse_args()

    if not CRITERIA[args.criterion]["prompt"].strip():
        raise SystemExit("SUPPORTED_PROMPT is empty, so the judge doesn't know what to look for.\n"
                         "Open judge.py, find SUPPORTED_PROMPT near the top, and write your instructions between\n"
                         "the two sets of three quotation marks. Save the file, then run this command again.")

    answers = read_answers(args.answers)
    if args.show_prompt:
        matches = [answer for answer in answers if answer["id"] == args.show_prompt]
        if not matches:
            raise SystemExit(f"❌ {args.show_prompt} is not in {args.answers}. "
                             f"It has: {', '.join(answer['id'] for answer in answers)}")
        for message in build_messages(args.criterion, matches[0]):
            print(f"========== What the judge is sent: {message['role']} ==========")
            print(message["content"])
            print()
        return

    load_settings()
    model = choose_model(args.model)
    hand_scores, scores_file = read_hand_scores(args.answers, CRITERIA[args.criterion]["hand_scores"])
    print(f"Judging:     {args.criterion}, {len(answers)} answers from {args.answers}")
    print(f"Judge model: {model}")
    print(f"Hand scores: {scores_file or 'none found for this file'}"
          + (f", the \"{CRITERIA[args.criterion]['hand_scores']}\" column" if scores_file else ""))
    if not CRITERIA[args.criterion]["sees_passages"]:
        print("The judge sees the question and the answer. It does not see the passages.")
    print()

    started = time.time()
    jobs = [(args.criterion, answer) for _ in range(args.repeat) for answer in answers]
    results = judge_all(jobs, model, 1 if args.one_at_a_time else CALLS_AT_ONCE)
    seconds = time.time() - started

    # Cut the list of results into one dictionary for each time the answers were judged.
    rounds = []
    for start in range(0, len(results), len(answers)):
        verdicts = results[start:start + len(answers)]
        rounds.append({answer["id"]: result for answer, result in zip(answers, verdicts)})

    print_report(args.criterion, answers, hand_scores, rounds, args.all_reasons)
    save_results(args.answers, args.criterion, model, rounds[0])
    cost = sum(result["cost"] for result in results)
    print()
    print(f"This took {seconds:.0f} seconds" + (f" and cost ${cost:.5f}." if cost else "."))


if __name__ == "__main__":
    main()
