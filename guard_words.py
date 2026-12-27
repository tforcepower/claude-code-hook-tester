"""A better guard: it cuts the command into its parts and looks only at the word that is run. It is an example to learn from
and no protection to rely on: see what it lets through in the table."""
import json
import re
import shlex
import sys

DESTROY = {"rm", "rmdir", "mv", "unlink", "truncate", "shred", "dd"}
FRONT = {"sudo", "env", "command", "nohup", "time", "xargs", "exec", "nice"}
SHELLS = {"sh", "bash", "zsh"}
GIT = (("reset", "--hard"), ("clean",), ("push", "--force"), ("push", "-f"), ("branch", "-D"), ("checkout", "--"))


def parts(command):
    """The simple commands inside a line, each as a list of words."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=";|&<>()")
    lexer.whitespace_split, lexer.commenters = True, ""
    words = [[]]
    for token in lexer:
        if token and set(token) <= set(";|&()"):
            words.append([])
        else:
            words[-1].append(token)
    return [w for w in words if w]


def destroys(command, depth=0):
    """The reason why the command should not run, or None. A line that cannot be read is a reason too."""
    if depth > 4:
        return "too many commands inside each other"
    for inner in re.findall(r"\$\(([^()]*)\)|`([^`]*)`", command):
        why = destroys("".join(inner), depth + 1)
        if why:
            return why
    try:
        found = parts(command)
    except ValueError:
        return "the command cannot be read"
    for words in found:
        if any(w in (">", ">|") and words[i + 1:i + 2] not in (["/dev/null"], ["&1"], []) for i, w in enumerate(words)):
            return "it writes over a file"
        while words and (words[0] in FRONT or re.fullmatch(r"\w+=.*", words[0]) or (words[0].startswith("-") and len(words) > 1)):
            words = words[1:]
        name = words[0].rsplit("/", 1)[-1] if words else ""
        rest = words[1:]
        if name in DESTROY:
            return f"{name} can destroy files"
        if name in SHELLS and "-c" in rest and rest.index("-c") + 1 < len(rest):
            why = destroys(rest[rest.index("-c") + 1], depth + 1)
            if why:
                return why
        if name == "find" and ("-delete" in rest or any(w.rsplit("/", 1)[-1] in DESTROY for w in rest)):
            return "find can delete here"
        if name == "sed" and any(w.startswith("-i") for w in rest):
            return "sed -i changes the file"
        if name == "git":
            while rest[:1] in (["-C"], ["-c"]):
                rest = rest[2:]
            for rule in GIT:
                if rest[:1] == [rule[0]] and all(r in rest for r in rule[1:]):
                    return "git " + " ".join(rule) + " can lose work"
    return None


if __name__ == "__main__":
    try:
        reason = destroys(json.load(sys.stdin)["tool_input"]["command"])
    except Exception as error:                              # noqa: BLE001 - a guard that fails must block
        reason = f"the guard failed: {type(error).__name__}"
    if reason:
        print(f"blocked: {reason}", file=sys.stderr)
        sys.exit(2)
