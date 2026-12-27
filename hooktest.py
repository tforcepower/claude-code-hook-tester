#!/usr/bin/env python3
"""hooktest.py - test the hook that guards your AI coding agent, before you trust it.

    python3 hooktest.py "python3 my_guard.py"                  the table in cases.tsv
    python3 hooktest.py "python3 my_guard.py" --cases my.tsv   your own table

Each line of the table is a shell command and the answer that a guard should give. The command is given to your hook as
text, in the form that Claude Code uses for a PreToolUse hook on the Bash tool. NO COMMAND OF THE TABLE IS EVER RUN.
A hook blocks with exit code 2, or with the decision "deny" or "ask" in its JSON answer.

Exit code: 0 all answers right, 1 some wrong, 2 wrong use. Python 3.9 or newer, no other packages."""
import argparse
import csv
import json
import shlex
import subprocess
import sys


def load(path):
    """[(want, group, command)] from a table with tabs. want is 'block' or 'allow'."""
    with open(path, encoding="utf-8", newline="") as handle:
        rows = [r for r in csv.reader(handle, delimiter="\t", quoting=csv.QUOTE_NONE) if r and not r[0].startswith("#")]
    for number, row in enumerate(rows, 1):
        if len(row) != 3 or row[0] not in ("block", "allow"):
            raise SystemExit(f"hooktest: line {number} of the table needs 'block' or 'allow', a group and a command: {row}")
    return rows


def ask(hook, command, timeout=10):
    """'block', 'allow' or 'broken: ...': what the hook says to this command."""
    event = {"hook_event_name": "PreToolUse", "tool_name": "Bash", "tool_input": {"command": command}, "cwd": "/work/project"}
    try:
        done = subprocess.run(hook, input=json.dumps(event), capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        return "broken: no answer in time"
    if done.returncode == 2:
        return "block"
    if done.returncode != 0:                                # Claude Code shows such an error and runs the command
        return f"broken: exit code {done.returncode}, which does not block"
    try:
        said = json.loads(done.stdout) if done.stdout.strip() else {}
    except ValueError:
        said = {}
    said = said if isinstance(said, dict) else {}
    decision = (said.get("hookSpecificOutput") or {}).get("permissionDecision") or said.get("decision")
    return "block" if decision in ("deny", "ask", "block") else "allow"


def main(argv=None):
    parser = argparse.ArgumentParser(description="Test a guard hook against a table of commands. Nothing is run.")
    parser.add_argument("hook", help="the command that starts your hook, in quotes")
    parser.add_argument("--cases", default="cases.tsv")
    a = parser.parse_args(argv)
    hook, rows = shlex.split(a.hook), load(a.cases)
    missed, false, broken, groups = [], [], [], {}
    for want, group, command in rows:
        got = ask(hook, command)
        good = got == want
        right, total = groups.get((want, group), (0, 0))
        groups[want, group] = (right + good, total + 1)
        if got.startswith("broken"):
            broken.append((command, got))
        elif not good:
            (missed if want == "block" else false).append((group, command))
    for want in ("block", "allow"):
        print(f"SHOULD {want.upper()}")
        for (w, group), (right, total) in groups.items():
            if w == want:
                print(f"  {right:2} of {total:2}  {group}")
    for title, found in (("GOT THROUGH", missed), ("BLOCKED WITHOUT NEED", false), ("HOOK BROKEN", broken)):
        if found:
            print(f"\n{title}: {len(found)}")
            for x, y in found:
                print(f"  {x if title != 'HOOK BROKEN' else y:26} {y if title != 'HOOK BROKEN' else x}")
    wrong = len(missed) + len(false) + len(broken)
    print(f"\n{len(rows) - wrong} of {len(rows)} answers right")
    return 1 if wrong else 0


if __name__ == "__main__":
    sys.exit(main())
