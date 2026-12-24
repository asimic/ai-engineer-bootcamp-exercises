"""Session 12, Activity 3, finished: one way to rewrite the description.

    python 3_rewrite_a_description_finished.py

Only DESCRIPTION is different from 3_rewrite_a_description.py.
"""
from agent import run_agent
from shop_tools import TOOLS

DESCRIPTION = """Send money back for one item in an order. This cannot be undone.
If the amount needs staff approval, calling this tool sends the request to staff and waits for their answer."""

QUESTION = "The Dutch oven in order 1050 arrived cracked. Please refund me."

# ---------- The code below is finished. You don't need to change it. ----------
for tool in TOOLS:
    if tool["name"] == "issue_refund":
        tool["description"] = DESCRIPTION

run_agent(QUESTION, TOOLS)
