"""Session 11: check answers with code, without a model.

Run it from the session-11 folder:

    python check_answers.py first_answers.json
    python check_answers.py first_answers.json --hide-phrase

It checks three things that have one right answer, so code can decide them:

    Length    the answer has 40 words or fewer
    Sources   every source the answer lists is one of the passages the
              assistant was given
    Phrase    the answer contains the expected phrase from questions.csv in
              the session-10 folder. A dash means the documents can't
              answer the question, so there is no phrase to look for.

It needs no API key and costs nothing. --hide-phrase leaves out the Phrase
column, so you can predict it first.
"""
import argparse
import csv
import json
from pathlib import Path

FOLDER = Path(__file__).parent
QUESTIONS_FILE = FOLDER.parent / "session-10" / "questions.csv"
MOST_WORDS = 40


def read_phrases():
    """The expected phrase for each question, as {id: phrase}. The phrase is empty when there isn't one."""
    with open(QUESTIONS_FILE, newline="", encoding="utf-8") as file:
        return {row["id"]: row["expected_phrase"] for row in csv.DictReader(file)}


def yes_or_no(value):
    return "yes" if value else "no"


def check_length(answer):
    return yes_or_no(len(answer["answer"].split()) <= MOST_WORDS)


def check_sources(answer):
    given = [passage["where"] for passage in answer["given"]]
    return yes_or_no(all(source in given for source in answer["sources"]))


def check_phrase(answer, phrases):
    phrase = phrases.get(answer["id"], "")
    if not phrase:
        return "-"
    return yes_or_no(phrase.lower() in answer["answer"].lower())


def main():
    parser = argparse.ArgumentParser(description="Check answers with code, without a model.")
    parser.add_argument("answers", help="the file of answers to check, like first_answers.json")
    parser.add_argument("--hide-phrase", action="store_true", help="leave out the Phrase column")
    args = parser.parse_args()

    path = FOLDER / args.answers
    if not path.exists():
        raise SystemExit(f"❌ There is no file named {args.answers} in the session-11 folder.")
    answers = json.loads(path.read_text(encoding="utf-8"))["answers"]
    phrases = read_phrases()

    print(f"Length:  {MOST_WORDS} words or fewer?")
    print("Sources: is every listed source one of the passages the assistant was given?")
    if not args.hide_phrase:
        print("Phrase:  does the answer contain the expected phrase from questions.csv?")
    print()
    print(f"{'Id':<6}{'Length':<9}{'Sources':<10}" + ("" if args.hide_phrase else f"{'Phrase':<9}") + "Question")
    print("-" * 110)
    for answer in answers:
        phrase = "" if args.hide_phrase else f"{check_phrase(answer, phrases):<9}"
        print(f"{answer['id']:<6}{check_length(answer):<9}{check_sources(answer):<10}{phrase}{answer['question']}")


if __name__ == "__main__":
    main()
