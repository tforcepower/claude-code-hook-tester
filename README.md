# claude-code-hook-tester

You put a guard hook in front of your AI coding agent. What does it really stop? 64 commands find out, and none of them is ever run.

## The problem

A hook that blocks dangerous commands is a good idea, and there are many. Most look for words such as `rm` in the command. Such a hook fails in both directions:

- it lets `find . -delete`, `git checkout -- file` and `: > data.csv` through;
- it blocks `git commit -m "remove the rm call"`, and people switch it off.

You see neither before it matters. So test the guard as you test any other program.

## Two guards, one table

| | `guard_simple.py`, looks for words | `guard_words.py`, reads the command |
|---|---|---|
| dangerous and stopped | 23 of 40 | 36 of 40 |
| harmless and allowed | 17 of 24 | 24 of 24 |
| right answers | **40 of 64** | **60 of 64** |

```
$ python3 hooktest.py "python3 guard_words.py"
SHOULD BLOCK
   6 of  6  plain
   5 of  5  a word in front
   5 of  5  after another command
   4 of  4  full path or quotes
   6 of  8  inside another program
   4 of  6  overwrite
   6 of  6  git
SHOULD ALLOW
   7 of  7  reading
   5 of  5  the word as text
   4 of  4  the word in a name
   8 of  8  normal work

GOT THROUGH: 4
  inside another program     python3 -c "import os; os.remove('notes.txt')"
  inside another program     perl -e 'unlink "notes.txt"'
  overwrite                  cp /dev/null data.csv
  overwrite                  tee notes.txt < other.txt

60 of 64 answers right
```

## Test your own hook

```
python3 hooktest.py "python3 /path/to/my_guard.py"
python3 hooktest.py "/path/to/my_guard.sh" --cases my-cases.tsv
```

The tool gives your hook the same JSON as Claude Code does for a `PreToolUse` hook on the Bash tool, and reads the answer in the same way: exit code 2 blocks, and so do the decisions `deny` and `ask`. Another exit code, for example after a crash, does **not** block by default. The tool calls that "broken".

**The commands are text.** They are written to the input of your hook and to nothing else. Look at `ask()` in `hooktest.py`: the only program that it starts is your hook. If your hook itself runs what it is given, do not test it with this table.

Add your own lines to `cases.tsv`: what you want (`block` or `allow`), a group, the command, with tabs between them.

## Files

| File | What it is |
|---|---|
| `hooktest.py` | The tool |
| `cases.tsv` | 40 commands to stop, 24 to let through |
| `guard_simple.py`, `guard_words.py` | Two example guards |
| `test_hooktest.py` | Tests |

Python 3.9 or newer, no other packages. Tests: `python3 -m unittest`

## Limits

- `guard_words.py` is an example to learn from and no protection to rely on. A program can delete a file in a thousand ways, and no list of words knows them all.
- A hook is one layer. Use the permission rules of your agent, a sandbox and a copy of your data as well.
- What counts as dangerous is my choice in this table. Change it to yours.

## Who wrote it

Thomas Lee, United Kingdom, with the help of AI tools. I build software with AI coding agents and write down what goes wrong on the way. Videos: YouTube, [@tomforce](https://www.youtube.com/@tomforce). More small tools from the same work: [github.com/tforcepower](https://github.com/tforcepower?tab=repositories).

This is an independent project. It is not made, checked or supported by Anthropic. Claude is a trademark of Anthropic.

MIT licence.
