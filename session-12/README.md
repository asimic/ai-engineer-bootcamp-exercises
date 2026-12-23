# Session 12: The Agent Loop, Tool Calling & Multi-Step Reasoning

Tonight's agent answers customers of Fernhill Home, a made-up online shop. It
has eight tools, such as looking up an order or sending a refund. The model
chooses which tool to use next, our code runs it, and the result goes back to
the model. That repeats until the model answers.

Nothing real happens. The shop, its customers and its refunds are all made up.

## Setup

1. Check that your key still works, and see which model you're using. From the
   top folder of this repository:

       python setup_check.py

   To use a different provider or model:

       python setup_check.py --switch

2. Move into this folder. Run every command below from here.

       cd session-12

There is nothing new to install. Activity 1 needs no key.

Activities 2 and 3 use the key, provider and model in your `.env`, so you can
use any model that supports tools. The first line they print is the model's
name. Different models do different things here, so your results may not match
your classmates' or the ones in `saved_results`. That is worth comparing.

## Activity 1: Predict the next step

    python 1_predict_next_step.py

This plays back a saved run and stops before each step. Say or type what you
think the agent will do next, then press Enter.

Then play back a different model answering the same question:

    python 1_predict_next_step.py saved_runs/gemma_1.json

What did it do differently? Is its answer right?

## Activity 2: Switch a tool off

    python 2_switch_a_tool_off.py

Run it once as it is. Then open the file, put `"track_package"` in
`SWITCHED_OFF`, save, and run it again.

- What does the customer no longer find out?
- Does the agent tell them that something is missing?

Then try switching off a different tool, or changing `QUESTION`. Maya's other
orders include 1042 and 1050.

## Activity 3: Rewrite a tool's description

    python 3_rewrite_a_description.py

Run it once as it is, and read what the agent says about the refund. The code
already asks a person to approve any refund over $100. Does the agent know
that?

Edit `DESCRIPTION`, save, and run it again. When the agent asks for approval,
you are the shop's staff: type `y` or `n`. Try both.

Some models ask for the refund with either description. If yours does, compare
what it tells the customer before and after your change, or try another model.

## The files

- `agent.py` holds the agent loop. `run_agent`, at the bottom, is the whole
  agent.
- `shop_tools.py` holds the eight tools: the functions, and the descriptions
  the model reads.
- `shop_data.py` and `returns_policy.md` hold the shop's records and its
  policy. The agent only sees them through its tools.
- `saved_runs` holds ten real runs for Activity 1, five from each of two
  models.
- `3_rewrite_a_description_finished.py` is Activity 3 with one way to write
  the description.
- `saved_results` holds the output of Activities 2 and 3, before and after the
  change, in case the model is slow or not available. These runs used Claude
  Haiku 5.5.
