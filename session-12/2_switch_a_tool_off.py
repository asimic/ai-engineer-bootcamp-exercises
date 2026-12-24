"""Session 12, Activity 2: switch a tool off and see what the agent does without it.

Run it from the session-12 folder:

    python 2_switch_a_tool_off.py

Run it once as it is. Then put a tool's name in SWITCHED_OFF, save, and run
it again.
"""
from agent import run_agent
from shop_tools import TOOLS

# ---------- Change this ----------
SWITCHED_OFF = []  # try ["track_package"]

QUESTION = "Where is my order 1047?"

# ---------- The code below is finished. You don't need to change it. ----------
names = [tool["name"] for tool in TOOLS]
for name in SWITCHED_OFF:
    if name not in names:
        raise SystemExit(f"❌ There is no tool called {name}. The tools are: {', '.join(names)}")

run_agent(QUESTION, [tool for tool in TOOLS if tool["name"] not in SWITCHED_OFF])
