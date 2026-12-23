"""Session 11: score two versions of the assistant, and compare them in one table.

Run it from the session-11 folder:

    python compare_versions.py --saved
    python compare_versions.py

The first command shows saved results, with no calls to a model. The second
scores all the answers again: about 72 calls, which takes under a minute.

It compares starter_answers.json, made with the starter code from Session
10, and saved_answers.json, made with the finished code. To compare two runs
of your own, give it their file names:

    python compare_versions.py ../session-10/runs/first.json ../session-10/runs/second.json

The columns:

    Phrase match       the answer contains the expected phrase
    Supported          the judge says the passages support the answer
    Answers question   the judge says it answers the question
    Average words      how long the answers are

Phrase match and Answers question use only the questions that the documents
can answer. Supported and Average words use all of them. An empty answer
scores "no" in every column, and the judge isn't asked about it.

The judge uses the prompts in judge_finished.py. To use your own prompts,
add --file judge.py at the end.

A comparison is fair only when both versions were given the same passages.
The script checks this first, and tells you when they were not.
"""
import argparse
import importlib
import json
from pathlib import Path

from check_answers import check_phrase, read_phrases

FOLDER = Path(__file__).parent
RESULTS_FILE = FOLDER / "compare_results.json"
SAVED_RESULTS_FILE = FOLDER / "saved_results" / "compare_results.json"
JUDGED = ["supported", "answers_question"]
COLUMNS = {"phrase_match": "Phrase match", "supported": "Supported", "answers_question": "Answers question"}


def read_run(file_name):
    path = FOLDER / file_name
    if not path.exists():
        raise SystemExit(f"❌ There is no file at {file_name}.")
    return json.loads(path.read_text(encoding="utf-8"))


def find_differences(first, second):
    """Reasons why comparing these two runs is not fair. The list is empty when it is fair."""
    problems = []
    if first["search"] != second["search"]:
        problems.append(f"They used different searches: {first['search']} and {second['search']}.")
    if first["k"] != second["k"]:
        problems.append(f"They were given a different number of passages: {first['k']} and {second['k']}.")
    first_given = {a["id"]: [passage["id"] for passage in a["given"]] for a in first["answers"]}
    second_given = {a["id"]: [passage["id"] for passage in a["given"]] for a in second["answers"]}
    if set(first_given) != set(second_given):
        problems.append("They don't have the same questions.")
    both = [i for i in first_given if i in second_given]
    different = [i for i in both if first_given[i] != second_given[i]]
    if different:
        problems.append(f"The passages were different for {len(different)} of {len(both)} questions.")
    return problems


def score_run(run, judge_file, model, calls_at_once):
    """Score every answer in one run. Returns one dictionary for each answer."""
    phrases = read_phrases()
    scored = [{"id": answer["id"], "can_be_answered": bool(phrases.get(answer["id"])),
               "words": len(answer["answer"].split()), "phrase_match": check_phrase(answer, phrases),
               "supported": "no", "answers_question": "no", "reasons": {}}
              for answer in run["answers"]]
    jobs = [(row, criterion, answer) for row, answer in zip(scored, run["answers"]) if answer["answer"].strip()
            for criterion in JUDGED]
    results = judge_file.judge_all([(criterion, answer) for _, criterion, answer in jobs], model, calls_at_once)
    for (row, criterion, _), result in zip(jobs, results):
        row[criterion] = result["verdict"]
        row["reasons"][criterion] = result["reason"]
    return scored


def rows_for(scored, column):
    """The answers that count for one column. A verdict that could not be read never counts."""
    return [row for row in scored
            if (column == "supported" or row["can_be_answered"]) and row[column] in ("yes", "no")]


def print_table(saved):
    for problem in saved["problems"]:
        print(f"⚠️  {problem}")
    if saved["problems"]:
        print("⚠️  So this comparison is not fair: a difference in the scores can come from the search.")
        print()
    print(f"Judge model: {saved['model']}")
    print()
    width = max(len(version["name"]) for version in saved["versions"]) + 2
    print(f"{'Version':<{width}}" + "".join(f"{title:<20}" for title in COLUMNS.values()) + "Average words")
    print("-" * (width + 73))
    for version in saved["versions"]:
        cells = ""
        for column in COLUMNS:
            rows = rows_for(version["scored"], column)
            passed = sum(1 for row in rows if row[column] == "yes")
            score = f"{passed / len(rows):.2f} ({passed} of {len(rows)})" if rows else "-"
            cells += f"{score:<20}"
        words = sum(row["words"] for row in version["scored"]) / len(version["scored"])
        print(f"{version['name']:<{width}}{cells}{words:.0f}")
    print()

    print("Answers that scored differently in the two versions:")
    first, second = ({row["id"]: row for row in version["scored"]} for version in saved["versions"])
    for column, title in COLUMNS.items():
        counted = [{row["id"] for row in rows_for(version["scored"], column)} for version in saved["versions"]]
        both = [i for i in first if i in counted[0] and i in counted[1]]
        better = [i for i in both if (first[i][column], second[i][column]) == ("no", "yes")]
        worse = [i for i in both if (first[i][column], second[i][column]) == ("yes", "no")]
        print(f"    {title + ':':<18} no to yes: {', '.join(better) or 'none'}   yes to no: {', '.join(worse) or 'none'}")
    unreadable = [f"{version['name']} {row['id']} ({column})" for version in saved["versions"]
                  for row in version["scored"] for column in JUDGED if row[column] == "unreadable"]
    if unreadable:
        print(f"Not counted, because the judge's reply could not be read: {', '.join(unreadable)}")


def main():
    parser = argparse.ArgumentParser(description="Score two versions of the assistant and compare them.")
    parser.add_argument("runs", nargs="*", help="two files of answers (starter_answers.json and saved_answers.json)")
    parser.add_argument("--saved", action="store_true", help="show the last results again, with no calls to a model")
    parser.add_argument("--file", default="judge_finished.py", help="the file that holds the judge's prompts")
    parser.add_argument("--model", help="the judge model, if not the one in .env")
    parser.add_argument("--one-at-a-time", action="store_true", help="send one call at a time")
    args = parser.parse_args()

    if args.saved:
        path = RESULTS_FILE if RESULTS_FILE.exists() else SAVED_RESULTS_FILE
        if not path.exists():
            raise SystemExit("❌ There are no saved results yet. Run python compare_versions.py first.")
        print_table(json.loads(path.read_text(encoding="utf-8")))
        return

    names = args.runs or ["starter_answers.json", "saved_answers.json"]
    if len(names) != 2:
        raise SystemExit("❌ Give two files of answers to compare, or none to use the two that come with the class.")
    judge_file = importlib.import_module(Path(args.file).stem)
    if not judge_file.SUPPORTED_PROMPT.strip():
        raise SystemExit(f"SUPPORTED_PROMPT is empty in {args.file}. Write it first, then run this command again.")
    judge_file.load_settings()
    model = judge_file.choose_model(args.model)
    runs = [read_run(name) for name in names]
    calls_at_once = 1 if args.one_at_a_time else judge_file.CALLS_AT_ONCE

    print("Asking the judge to score every answer in both files...")
    print()
    versions = [{"name": Path(name).stem, "scored": score_run(run, judge_file, model, calls_at_once)}
                for name, run in zip(names, runs)]
    saved = {"model": model, "problems": find_differences(*runs), "versions": versions}
    RESULTS_FILE.write_text(json.dumps(saved, indent=2, ensure_ascii=False), encoding="utf-8")
    print_table(saved)
    print()
    print("Saved in compare_results.json. To see this table again without new calls, add --saved.")


if __name__ == "__main__":
    main()
