# Ask a second question about a CSV in a sandbox

Which customer drove a month-over-month sales decline? Why did total sales drop by less than that customer did?

This synthetic example writes one CSV, then runs two independent Python processes against it. North declined by $500, East declined by $50, and West gained $150. The second process opens the same file and verifies that total sales fell by $400, from $2,500 to $2,100. Amounts are stored as integer cents.

## Run locally

Python 3.10+ is enough. No third-party packages, model key, or floo account.

```sh
git clone https://github.com/getfloo/sandbox-csv-followup-example.git
cd sandbox-csv-followup-example
python3 replay.py
```

Expected:

```text
by-customer {"East": -5000, "North": -50000, "West": 15000}
total {"after_cents": 210000, "before_cents": 250000, "change_cents": -40000}
```

The replay exits nonzero if either answer differs.

## Run the same checks on floo

The hosted path needs an existing floo app with sandbox access and a `FLOO_API_KEY` in your environment. Set `FLOO_ORG_ID` if you need to select an org. Install the SDK in a clean Python environment, then pass the app name explicitly:

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install floo-sandbox==0.2.0
python replay.py --floo-app YOUR_EXISTING_APP_NAME
```

The program uploads only the checked-in synthetic CSV and analysis script. It starts a sandbox with a 180-second timeout, runs both commands, and calls terminate even if the assertions fail. Running it can incur [sandbox usage charges](https://getfloo.com/pricing). See the [sandbox guide](https://getfloo.com/docs/guides/sandboxes) for authentication, limits, and cleanup.

The local replay was verified. The hosted path uses the documented SDK but was not run for this release. This example checks reuse of a file across commands. It does not test VM shutdown, keeping Python variables in memory, latency, or provider cost.

For an extended example with a chart, see [Build an agent that analyzes an uploaded CSV](https://getfloo.com/blog/build-a-csv-analysis-agent).
