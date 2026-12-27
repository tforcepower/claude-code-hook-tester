"""The guard that people write first: it looks for the dangerous words anywhere in the command."""
import json
import re
import sys

command = json.load(sys.stdin).get("tool_input", {}).get("command", "")
if re.search(r"\brm\b|\bmv\b|git reset --hard|git clean", command):
    print("this command could destroy something", file=sys.stderr)
    sys.exit(2)
