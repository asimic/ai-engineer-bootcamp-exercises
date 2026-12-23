"""Read an assistant's answers next to the full passages it was given.

Run it from the session-11 folder:

    streamlit run viewer.py

It opens a page in your browser. It doesn't call a model, so it needs no
API key and costs nothing.

For each question you see the assistant's answer and every passage it was
given, in full. You can score the answer, then reveal:

    - the expected answer
    - where the answer is in the documents, and whether the assistant was
      given that text
    - the judge's scores, after you run judge.py on the same file

The files it can open are the .json files in this folder and in a folder
named runs. They have the same format that try_answers.py saves in Session
10, so you can copy a run of your own into the runs folder.

Your scores are saved in my_scores.csv. The judge's scores come from
judge_results.json, which judge.py writes. After you run the judge, reload
the page in your browser to see its new scores.
"""
import csv
import html
import json
import re
from pathlib import Path

import streamlit as st

FOLDER = Path(__file__).parent
CHUNKS_FILE = FOLDER / "chunks.json"
QUOTES_FILE = FOLDER / "answer_quotes.json"
SCORES_FILE = FOLDER / "my_scores.csv"
JUDGE_FILE = FOLDER / "judge_results.json"
SCORE_COLUMNS = ["run", "id", "supported", "answers_question"]

# The two things we score. The names on the left match the judge's.
CRITERIA = {
    "supported": "Is everything in the answer supported by the passages?",
    "answers_question": "Does it answer the question?",
}

STYLE = """<style>
.passage {border: 2px solid #c9ccd6; border-radius: 8px; padding: 12px 16px; margin-bottom: 14px;}
.passage.missing {border: 2px dashed #b3261e;}
.where {font-family: monospace; font-weight: 700; margin-bottom: 6px; overflow-wrap: anywhere;}
.text {white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5;}
.answer {border-left: 6px solid #3a10e5; padding: 4px 0 4px 16px; font-size: 1.2em;
         white-space: pre-wrap; overflow-wrap: anywhere; line-height: 1.5;}
.passage mark {background: #ffd300; color: #10162f; padding: 1px 2px;}
</style>"""


# ---------- Reading the files ----------

def find_run_files():
    """Every .json file here and in runs that holds a list of answers."""
    found = {}
    for path in sorted(FOLDER.glob("*.json")) + sorted((FOLDER / "runs").glob("*.json")):
        data = json.loads(path.read_text(encoding="utf-8"))
        if isinstance(data, dict) and "answers" in data:
            found[str(path.relative_to(FOLDER))] = data
    return found


def read_scores():
    """Your saved scores: {(run, id): {"supported": "yes", ...}}"""
    if not SCORES_FILE.exists():
        return {}
    with open(SCORES_FILE, newline="", encoding="utf-8") as file:
        return {(row["run"], row["id"]): row for row in csv.DictReader(file)}


def read_judge(run_name):
    """The judge's verdicts for one file: {id: {"supported": {"verdict": "yes", "reason": "..."}, ...}}"""
    if not JUDGE_FILE.exists():
        return {}
    return json.loads(JUDGE_FILE.read_text(encoding="utf-8")).get(run_name, {})


def save_score(run_name, question_id, criterion, value):
    scores = read_scores()
    row = scores.setdefault((run_name, question_id), {"run": run_name, "id": question_id})
    row[criterion] = value or ""
    with open(SCORES_FILE, "w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=SCORE_COLUMNS, restval="", quoting=csv.QUOTE_ALL)
        writer.writeheader()
        writer.writerows(scores.values())


# ---------- Finding the answer in the passages ----------

def find_quote(quote, text):
    """Where a quote starts and ends in a text, or None. Line breaks count as spaces."""
    pattern = r"\s+".join(re.escape(word) for word in quote.split())
    match = re.search(pattern, text)
    return match.span() if match else None


def passage_html(label, text, quotes, note="", missing=False):
    """One passage as a box, with any of the quotes marked in yellow."""
    spans = sorted(span for span in (find_quote(quote, text) for quote in quotes) if span)
    shown, position = "", 0
    for start, end in spans:
        if start < position:
            continue
        shown += html.escape(text[position:start]) + "<mark>" + html.escape(text[start:end]) + "</mark>"
        position = end
    shown += html.escape(text[position:])
    kind = "passage missing" if missing else "passage"
    return (f'<div class="{kind}"><div class="where">{html.escape(label)}{html.escape(note)}</div>'
            f'<div class="text">{shown}</div></div>')


# ---------- The page ----------

def show_answer(answer):
    st.html(STYLE + f'<div class="answer">{html.escape(answer["answer"] or "(no usable answer)")}</div>')
    if answer["sources"]:
        st.text("Sources it listed: " + ", ".join(answer["sources"]))
    if answer["covered"] is False:
        st.text("It said the documents don't cover this question.")


def show_expected(answer):
    st.text(answer["expected_answer"])
    if answer.get("edited"):
        st.warning("This answer was edited to add a mistake.")


def show_passages(answer, quotes):
    for number, chunk in enumerate(answer["given"], start=1):
        st.html(STYLE + passage_html(f"{number}. {chunk['where']}", chunk["text"], quotes))


def show_scoring(run_name, answer):
    saved = read_scores().get((run_name, answer["id"]), {})
    for criterion, wording in CRITERIA.items():
        options = ["yes", "no"]
        key = f"{run_name}|{answer['id']}|{criterion}"
        value = saved.get(criterion)
        choice = st.radio(wording, options, index=options.index(value) if value in options else None,
                          key=key, horizontal=True)
        if choice != (value or None):
            save_score(run_name, answer["id"], criterion, choice)


def show_judge(run_name, answer):
    judge = read_judge(run_name).get(answer["id"], {})
    if not any(criterion in judge for criterion in CRITERIA):
        return
    if st.toggle("Show the judge's scores", key=f"judge|{run_name}|{answer['id']}"):
        mine = read_scores().get((run_name, answer["id"]), {})
        for criterion, wording in CRITERIA.items():
            if criterion not in judge:
                continue
            verdict = judge[criterion]["verdict"]
            agree = ""
            if mine.get(criterion) and verdict != "unreadable":
                agree = "   ✅ same as yours" if mine[criterion] == verdict else "   ❌ different from yours"
            st.text(f"{wording}  {verdict}{agree}")
            st.text("The judge's reason: " + judge[criterion]["reason"])


def show_agreement(run_name, run):
    """How often you and the judge gave the same score, over the answers you scored."""
    scores = read_scores()
    judge = read_judge(run_name)
    lines = []
    for criterion in CRITERIA:
        pairs = []
        for answer in run["answers"]:
            mine = scores.get((run_name, answer["id"]), {}).get(criterion)
            verdict = judge.get(answer["id"], {}).get(criterion, {}).get("verdict")
            if mine and verdict in ("yes", "no"):
                pairs.append((mine, verdict))
        if pairs:
            same = sum(1 for mine, verdict in pairs if mine == verdict)
            lines.append(f"{criterion}: {same} of {len(pairs)} the same")
    if lines:
        st.subheader("You and the judge")
        for line in lines:
            st.text(line)


def show_where_answer_is(answer, quotes, chunks):
    """Say whether the assistant was given the text that holds the answer, and show any it was not."""
    if not answer["expected_sources"]:
        st.info("The documents don't have the answer to this question.")
        return []
    if not quotes:
        st.info(f"The answer is in {answer['expected_sources']}. No exact text is listed for this question.")
        return []
    not_given = [q for q in quotes if not any(find_quote(q, chunk["text"]) for chunk in answer["given"])]
    if not not_given:
        st.success("The assistant was given all of the text it needed. It is marked in yellow.")
        return []
    st.error(f"The assistant was given {len(quotes) - len(not_given)} of the {len(quotes)} pieces of text it needed."
             if len(quotes) > 1 else "The assistant was not given the text that holds the answer.")
    given_ids = {chunk["id"] for chunk in answer["given"]}
    return [chunk for chunk in chunks
            if chunk["id"] not in given_ids and any(find_quote(q, chunk["text"]) for q in not_given)]


def where(chunk):
    return f"{chunk['source']}#{chunk['page']}"


def move(ids, step):
    place = ids.index(st.session_state["question"]) + step
    st.session_state["question"] = ids[max(0, min(place, len(ids) - 1))]


def main():
    st.set_page_config(page_title="Answers and passages", layout="wide")
    runs = find_run_files()
    if not runs:
        st.error("There are no saved runs in this folder.")
        return
    chunks = json.loads(CHUNKS_FILE.read_text(encoding="utf-8"))
    all_quotes = json.loads(QUOTES_FILE.read_text(encoding="utf-8"))

    with st.sidebar:
        run_name = st.selectbox("Saved run", list(runs))
        run = runs[run_name]
        st.text(f"Search: {run.get('search', '?')}, {run.get('k', '?')} passages")
        other_name = st.selectbox("Compare with", ["(nothing)"] + [name for name in runs if name != run_name])

        by_id = {answer["id"]: answer for answer in run["answers"]}
        ids = list(by_id)
        if st.session_state.get("question") not in ids:
            st.session_state["question"] = ids[0]
        back, forward = st.columns(2)
        back.button("← Back", on_click=move, args=(ids, -1), width="stretch")
        forward.button("Next →", on_click=move, args=(ids, 1), width="stretch")
        st.radio("Question", ids, key="question",
                 format_func=lambda i: f"{i}  {by_id[i]['question']}".replace("$", "\\$"))
        show_agreement(run_name, run)

    answer = by_id[st.session_state["question"]]
    key = f"{run_name}|{answer['id']}"
    quotes = all_quotes.get(answer["id"], [])
    st.header(answer["question"].replace("$", "\\$"))

    if other_name != "(nothing)":
        others = {a["id"]: a for a in runs[other_name]["answers"]}
        for column, name, one in zip(st.columns(2), (run_name, other_name), (answer, others.get(answer["id"]))):
            with column:
                st.subheader(name)
                if one is None:
                    st.text("This run doesn't have this question.")
                    continue
                show_answer(one)
                with st.expander(f"The {len(one['given'])} passages it was given"):
                    show_passages(one, [])
        if st.toggle("Show the expected answer", key=f"expected|{key}"):
            show_expected(answer)
        return

    left, right = st.columns([2, 3], gap="large")
    marked = []
    missing = []
    with left:
        st.subheader("The assistant's answer")
        show_answer(answer)
        st.divider()
        show_scoring(run_name, answer)
        st.divider()
        if st.toggle("Show the expected answer", key=f"expected|{key}"):
            show_expected(answer)
        if st.toggle("Show where the answer is", key=f"where|{key}"):
            marked = quotes
            missing = show_where_answer_is(answer, quotes, chunks)
        show_judge(run_name, answer)
    with right:
        st.subheader(f"The {len(answer['given'])} passages it was given")
        show_passages(answer, marked)
        if missing:
            st.subheader("Not given to the assistant")
            for chunk in missing:
                st.html(STYLE + passage_html(where(chunk), chunk["text"], marked, missing=True))


main()
