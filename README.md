# Ask three questions about one CSV in a Python sandbox

Choose a Floo Agent Computer when an agent can reopen the saved CSV for each answer. A model can take a minute to ask the next question without needing a live Python process. If a follow-up needs a variable that exists only in a notebook kernel, use a stateful interpreter or explicitly preserve that process.

## Run locally

From this repository with Python 3.10 or later, choose a new filename for the export.

```bash
python3 replay.py --three-turns --save answer.csv
python3 -m unittest -v
```

The original `python3 replay.py` command still runs the first two calculations. The third uses the customer selected in the first reply. The controller copies the checked-in CSV into a temporary workspace once. It runs three fresh Python processes, skipping two 60-second waits locally. Every process checks the input digest before parsing those same bytes.

| Question | Verified result |
|---|---|
| Which customer lost the most sales? | North fell $500. East fell $50 and West gained $150. |
| What changed overall? | Sales went from $2,500 to $2,100, a $400 decline. |
| Excluding the customer selected first, how did the others do? | The rest gained $100. |

The export uses integer cents and LF line endings. After the workspace closes, open `answer.csv` to find these bytes.

```text
excluded,other_change_cents
North,10000
```

SHA-256 values:

```text
sales.csv sha256 9099ad549d70ec614fd8cf724d2749d226496c3384de8dd5639c67623215acfb
remaining.csv sha256 ee16ffb8a9d4e4ca5c6d9e0e9e7d77bf6f1932c46bc5ee67719b0aaddbbe523f
```

Six tests include a same-length input change between questions, a truncated export and an existing output path. The expected values are specific to the synthetic data in this repository.

## Optional hosted run on Floo

This spends credits. Use an existing app, set `FLOO_SANDBOX_APP` to its name and provide `FLOO_API_KEY` to the caller. Set `FLOO_ORG_ID` if needed. Use a fresh directory for the export.

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install floo-sandbox==0.7.0
python replay.py --three-turns --floo-app "${FLOO_SANDBOX_APP:?set an existing app name}" --save hosted-answer.csv
```

This path requests one small Agent Computer with outbound networking blocked, a 300-second lifetime and 30 seconds per command. It writes the CSV and script once each, waits 60 seconds twice on the caller, reads the verified result through the file API and calls `terminate(wait=True)` in `finally`. A missing cleanup response needs a separate status check.

Local tests verify file reuse and exact output. They cannot prove hosted network isolation, VM detachment, billing or memory continuity. [Check attachment separately](https://getfloo.com/docs/guides/coding-agent-sandbox-setup#check-the-vm-state-on-floo) and [compare a stateful kernel](https://e2b.dev/resources/how-to-add-a-code-interpreter-to-your-app). For a chart, see [Build a CSV analysis agent](https://getfloo.com/blog/build-a-csv-analysis-agent).

Agent prompt: Verify the three answers and both digests. Explain why the $500 drop in North's sales produced a $400 total drop and what the caller must remember when Python exits.

## Can a new process return the report to its owner?

From this directory, run these two offline commands with Python 3.10 or later.

```bash
python3 recovery.py
python3 -m unittest -v recovery_checks
```

The analysis processes exit before the download. The controller saves the small export in SQLite. The eight tests include a separate Python reader with no original variables. Both synthetic customers have the same report bytes. The controller still refuses the other customer's request, an expired session, a revoked grant and stale or damaged output.

The fixture creates synthetic sessions. In an app, authenticate the caller on the server, use the server clock, and check membership, project, current revision and input digest on every download. Keep the job away from session records. The output digest detects a changed file. It cannot decide who may read it.

The authorization decision covers one read at the database snapshot. Revocation cannot retract bytes already returned. The replay uses no hosted identity provider, real credentials or network requests.
