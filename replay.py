"""Run the exact same reports locally or in an explicitly selected floo sandbox."""
import argparse
import json
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
TURNS = (
    ("by-customer", {"East": -5000, "North": -50000, "West": 15000}),
    ("total", {"before_cents": 250000, "after_cents": 210000, "change_cents": -40000}),
)

def verify(run):
    for question, expected in TURNS:
        result = json.loads(run(question))
        if result != expected:
            raise ValueError(f"{question}: expected {expected}, got {result}")
        print(question, json.dumps(result, sort_keys=True))

def local_run(question):
    return subprocess.check_output(
        [sys.executable, "analyze.py", question], cwd=ROOT, text=True
    )

def hosted_run(app_name):
    import floo_sandbox as floo
    app = floo.App.lookup(app_name, create_if_missing=False)
    sandbox = floo.Sandbox.create(app=app, timeout=180)
    try:
        for name in ("sales.csv", "analyze.py"):
            sandbox.filesystem.write_text((ROOT / name).read_text(), f"/work/{name}")

        def run(question):
            process = sandbox.exec("python3", "analyze.py", question, workdir="/work")
            out = process.stdout.read()
            if process.wait() != 0:
                raise RuntimeError(f"Sandbox command failed for {question}: {process.stderr.read()}")
            return out

        verify(run)
    finally:
        sandbox.terminate()

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--floo-app", help="Opt in to a billable run in an existing floo app.")
    options = parser.parse_args()
    if options.floo_app is not None:
        hosted_run(options.floo_app)
    else:
        verify(local_run)
