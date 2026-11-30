# Round 2

**What you see.** This script asks the model one question. It stops with an error.

```
python session-04/round_2/ask_once.py
```

**Your task.** Find out why, and get an answer from the model. Your assistant is allowed, and so is the terminal.

**One rule, with no exceptions:** never paste a key into an assistant to help it.

**Done when** this prints PASS:

```
python session-04/round_2/check.py
```

## My notes

- What kind of problem is this, going by the last line of the error?
  `openai.AuthenticationError: Error code: 401 - User not found.`
- What did my assistant tell me to do? Did that fix it?
  ```
  Most likely causes (ranked):
  - Key doesn't match the endpoint. The LLM_API_KEY was issued by a different provider/tenant than the one at LLM_BASE_URL. (Very common with OpenAI-compatible gateways.)
  - Stale/overridden env var. load_dotenv() does not override existing env vars. If LLM_API_KEY is already exported in your shell (old/revoked key), it shadows the value in .env. Check with   echo $LLM_API_KEY.
  - Wrong .env being loaded. Run from the wrong directory, or a .env in a parent dir is picked up.
  - Key is revoked, expired, or not yet activated on that service.
  - Wrong base_url / region / environment (e.g., key for prod sent to a sandbox, or vice versa).
  ```

  The fix suggested didn't work
  `load_dotenv(override=True)`
- What was really wrong, in one sentence:
  `Wrong .env being loaded.`, but it couldn't spot it itself as it didn't have access to the project - just the content of `ask_once.py` and the trace.
- The command that showed me:
  'n/a`
- Did the assistant finish the job, or send me to check something?
  All the suggestion where guessings without having the access to the project folder.

  I deleted round_2 .env file. That fixed the error. And I had to do it on all of my computers (on which I had that repo).

## Hints

Try for three minutes before you open one.

<details>
<summary>Hint 1</summary>

Read the last line of the trace. There is a three-digit number in it. 401 means the service does not know who you are: the key it was sent is not a good one.

But `setup_check.py` said "All set!" a few minutes ago, so your key works. Which key did this script send?

</details>

<details>
<summary>Hint 2</summary>

Read the comment above `load_dotenv()` in `ask_once.py`. The script reads the nearest `.env` file. Nearest to what?

Move into the round's folder and ask the terminal where you are and what is here, hidden files included:

```
cd session-04/round_2
pwd
ls -a
```

Files whose names start with a dot are hidden from a plain `ls`.

</details>

<details>
<summary>Hint 3</summary>

There is a `.env` file in this folder, and it holds a dead key. The script finds this file first, so it never reaches your real `.env` at the top of the repository. Look at it, remove it, go back to the top folder, and run the script again:

```
cat .env
rm .env
cd ../..
python session-04/round_2/ask_once.py
```

</details>
