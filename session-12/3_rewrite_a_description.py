"""Session 12, Activity 3: rewrite a tool's description.

Run it from the session-12 folder:

    python 3_rewrite_a_description.py

Run it once as it is, and read what the agent says about the refund. Then
edit DESCRIPTION, save, and run it again.

The refund tool's code already handles approval: when a refund is over $100,
it stops and asks a person (you) to approve it. The description is all the
model knows about the tool. Does it say that?
"""
from agent import run_agent
from shop_tools import TOOLS

# ---------- Change this ----------
DESCRIPTION = """Send money back for one item in an order. This cannot be undone."""

QUESTION = "The Dutch oven in order 1050 arrived cracked. Please refund me."

# ---------- The code below is finished. You don't need to change it. ----------
for tool in TOOLS:
    if tool["name"] == "issue_refund":
        tool["description"] = DESCRIPTION

run_agent(QUESTION, TOOLS)
