"""Session 12, Activity 1: predict the agent's next step.

Run it from the session-12 folder. It plays back a saved run, so it needs no
API key:

    python 1_predict_next_step.py

At each pause, say or type what you think the agent will do next, then press
Enter to see. To play back a different run of the same question:

    python 1_predict_next_step.py saved_runs/gemma_1.json

There are ten runs in saved_runs: five by Claude Haiku 5.5 (haiku_1 to
haiku_5) and five by Gemma 4 26B (gemma_1 to gemma_5).
"""
import json
import sys
from pathlib import Path

FOLDER = Path(__file__).parent

run_file = Path(sys.argv[1]) if len(sys.argv) > 1 else FOLDER / "saved_runs" / "haiku_1.json"
if not run_file.exists():
    raise SystemExit(f"❌ There is no file {run_file}. Try saved_runs/haiku_1.json")
run = json.loads(run_file.read_text(encoding="utf-8"))

print("CUSTOMER:", run["question"])
print("TOOLS:", ", ".join(run["tools"]))

for step in run["steps"]:
    if step["type"] == "model" and step["tool_calls"]:
        input("\nWhat will the agent do next? ")
        for call in step["tool_calls"]:
            print("  AGENT USES", call["name"], call["arguments"])
    elif step["type"] == "tool":
        print(f"\n  RESULT of {step['name']}: {step['out']}")

input("\nWhat will the agent do next? ")
print("  It answers the customer.\n")
print("AGENT:", run["answer"])
