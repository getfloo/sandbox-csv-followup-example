"""Run locally by default. Only --floo-app opts into a hosted run."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parent
SOURCE = "9099ad549d70ec614fd8cf724d2749d226496c3384de8dd5639c67623215acfb"
REPORT = b"excluded,other_change_cents\nNorth,10000\n"
TURNS = (
    ("by-customer", {"East": -5000, "North": -50000, "West": 15000}),
    ("total", {"before_cents": 250000, "after_cents": 210000, "change_cents": -40000}),
    ("without", {"excluded": "North", "other_change_cents": 10000}),
)


def verify(write, run, read, wait, three):
    for name in ("sales.csv", "analyze.py"):
        write(name, (ROOT / name).read_bytes())
    for index, (question, expected) in enumerate(TURNS[:3 if three else 2]):
        if index and three:
            wait(60)
        args = [question, "--sha256", SOURCE]
        if question == "without":
            args += ["--customer", selected]
        result = json.loads(run(*args))
        if json.dumps(result, sort_keys=True) != json.dumps(expected, sort_keys=True):
            raise ValueError(f"{question}: unexpected result")
        if question == "by-customer":
            selected = min(result, key=result.get)
        print(question, json.dumps(result, sort_keys=True))
    if three:
        data = read("remaining.csv")
        if data != REPORT:
            raise ValueError("invalid CSV output")
        return data


def local_run(three, wait=lambda seconds: None):
    with TemporaryDirectory() as tmp:
        root = Path(tmp)

        def run(*args):
            return subprocess.check_output(
                [sys.executable, "-IB", "analyze.py", *args], cwd=root, text=True
            )

        return verify(lambda name, data: (root / name).write_bytes(data), run,
                      lambda name: (root / name).read_bytes(), wait, three)


def hosted_run(app_name, three):
    import floo_sandbox as floo
    app = floo.App.lookup(app_name, create_if_missing=False)
    sandbox = floo.Sandbox.create(app=app, timeout=300, block_network=True)
    try:
        def run(*args):
            process = sandbox.exec("python3", "-IB", "analyze.py", *args,
                                   workdir="/work", timeout=30)
            out = process.stdout.read()
            if process.wait() != 0:
                raise RuntimeError("analysis failed")
            return out

        fs = sandbox.filesystem
        return verify(lambda name, data: fs.write_bytes(data, "/work/" + name), run,
                      lambda name: fs.read_bytes("/work/" + name), time.sleep, three)
    finally:
        sandbox.terminate(wait=True)


def save(data, dest):
    if data != REPORT:
        raise ValueError("invalid CSV output")
    # Exclusive creation keeps an earlier export intact.
    with dest.open("xb") as out:
        out.write(data)
    if dest.read_bytes() != REPORT:
        raise OSError("export readback failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--floo-app", help="Opt in to a billable run in an existing Floo app.")
    parser.add_argument("--three-turns", action="store_true")
    parser.add_argument("--save", type=Path, help="New CSV path for the third result.")
    opts = parser.parse_args()
    if opts.save and (not opts.three_turns or opts.save.exists() or not opts.save.parent.is_dir()):
        parser.error("--save requires --three-turns and an unused filename in an existing directory")
    if opts.floo_app is None:
        report = local_run(opts.three_turns)
    else:
        report = hosted_run(opts.floo_app, opts.three_turns)
    if opts.three_turns:
        if opts.save:
            save(report, opts.save)
        print("sales.csv sha256", SOURCE)
        print("remaining.csv sha256", sha256(report).hexdigest())
