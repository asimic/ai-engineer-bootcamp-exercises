# Session 11: Using a Model as a Judge

Tonight you score eight answers by hand, then write a prompt that asks a
model to score them. You count how often the model agrees with you. The
answers are about the three Larkhaven sample documents from Session 10.

## Setup

1. Check that your key still works. From the top folder of this repository:

       python setup_check.py

2. Move into this folder. Run every command below from here.

       cd session-11

You need only your model key. There is nothing new to install.

## Part 1: Score the answers yourself

    streamlit run viewer.py

This opens a page in your browser. It shows each answer next to the full
passages the assistant was given. Choose `first_answers.json` under "Saved
run", and score each answer on two questions:

| Name | Question |
| --- | --- |
| `supported` | Is everything in the answer supported by the passages? |
| `answers_question` | Does it answer the question? |

An answer can be supported and still not answer the question. An answer can
also answer the question with something the passages don't say.

Your scores are saved in `my_scores.csv`.

Some of these answers were edited to add a mistake, so there are enough
mistakes to find. The viewer tells you which ones when you turn on "Show the
expected answer".

## Part 2: What code can check

    python check_answers.py first_answers.json --hide-phrase
    python check_answers.py first_answers.json

These checks use no model. Look for answers that pass every check and are
still wrong.

## Part 3: What a judge can check

Open a second terminal if the viewer is still running in the first one, and
go into this folder there too.

    python judge.py good_answer
    python judge.py supported
    python judge.py supported --answers second_answers.json
    python judge.py answers_question

1. `good_answer` asks "Is this a good answer?" and does not show the judge
   the passages. See which unsupported answers it passes.
2. `supported` is the exercise. Write `SUPPORTED_PROMPT` in `judge.py`, then
   run it. Read the judge's reason for each answer where it disagrees with
   the hand score. Decide who is right.
3. Change one thing in your prompt and run it again.
4. Run the same prompt on `second_answers.json`. You did not use these
   answers to improve the prompt, so this score is a fairer test of it.

To see exactly what the judge is sent for one answer:

    python judge.py supported --show-prompt q04

A judge can give a different verdict the next time you run it. To see which
verdicts change:

    python judge.py supported --repeat 3

If your provider says you are making too many calls, add `--one-at-a-time`.

To see the judge's scores next to yours, reload the viewer page and turn on
"Show the judge's scores".

## Part 4: Compare two versions

    python compare_versions.py --saved

This scores the starter code and the finished code from Session 10 in one
table. Both versions were given the same passages. Leave off `--saved` to
run the judge again.

With 15 questions, one answer changes a score by 0.07. A difference that
small can be chance.

## The files

- `first_answers.json` and `second_answers.json` hold eight answers each,
  with the passages the assistant was given.
- `class_scores.csv` holds the scores we agreed on in class. `judge.py` uses
  them when you have not scored an answer file yourself.
- `judge_finished.py` is `judge.py` with one way to write `SUPPORTED_PROMPT`.
- `starter_answers.json` and `saved_answers.json` hold the answers that
  `compare_versions.py` compares.
- `saved_results` holds the output of each command in Part 3, from
  `judge_finished.py`, in case the model is slow or not available.
- `chunks.json` and `answer_quotes.json` are used by the viewer.

## In your Project 2 repository

| Tonight | In your project |
| --- | --- |
| `check_answers.py` | `code_checks` in `pipeline/score_answers.py` |
| `judge.py` | `judge` in `pipeline/score_answers.py` |
| Your scores in `my_scores.csv` | `hand_scores.csv` |
| Counting how often you and the judge agree | `python compare_scores.py` |
| `compare_versions.py` | `python run_eval.py`, and the rows in `results.csv` |
