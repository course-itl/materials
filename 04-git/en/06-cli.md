# 6. The command line

[Contents](README.md) · [Previous: a package called mygit](05-packages.md) · [Next: check the whole program](07-self-check.md) · [Русская версия](../ru/06-cli.md)

A fixed call to stage `sandbox/example.txt` was useful while we were reorganizing the code. A usable command needs to accept the repository directory and the filenames from the person running it. We will add that interface now without moving file storage or index updates into the argument parser.

The final spelling will be `python3 -m mygit --repo sandbox add example.txt other.txt`. Only the `add` subcommand exists. We will not register a pretend `commit` command or call a function that we have not implemented.

## See the arguments Python receives

In C++, a program can receive `argc` and `argv`. Python exposes its argument list as `sys.argv`. The shell has already split the command line and processed quoting before Python receives the strings.

Try this tiny experiment. It does not create a source file or modify the package.

```bash
python3 -c 'import sys; print(sys.argv)' add example.txt "two words.txt"
```

The result is a list containing `'-c'`, `'add'`, `'example.txt'`, and `'two words.txt'`. The first item describes how the program was invoked; the remaining items are the supplied arguments. The quotes around `two words.txt` kept the space inside one argument, and the shell removed those quotes themselves.

You could read positions from this list manually, but you would soon need to handle missing arguments, options, help text, and error messages. Python's standard-library `argparse` module already does that work.

## Start with one parser

Before introducing a subcommand, look at a parser that accepts only filenames. Run this self-contained experiment from your student directory. The `-` tells Python to read the program from standard input; `first.txt` and `second.txt` are arguments to that program, not files it will open.

```bash
python3 - first.txt second.txt <<'PY'
import argparse

parser = argparse.ArgumentParser(description="Inspect filename arguments.")
parser.add_argument("files", nargs="+")
args = parser.parse_args()
assert args.files == ["first.txt", "second.txt"]
print(args.files)
print("OK one or more filename arguments")
PY
```

`add_argument("files", ...)` declares a positional argument. `nargs="+"` means one or more values, collected into a list. `parse_args()` reads the current process's arguments and returns a namespace object whose attributes hold the parsed values; here the list is available as `args.files`.

A parser is not the operation it describes. This experiment does not stage anything or require those filenames to exist. It only recognizes the shape of a request. Our storage functions remain responsible for checking actual directories and files.

## Add a subcommand and a repository option

The real interface needs both a global option and an `add` subcommand. A subparser lets `add` have its own positional arguments and its own help text. Setting `required=True` on the subparsers means that invoking the program without a command is an argument error rather than a silent no-op.

The global `--repo` option belongs to the outer parser, so it must appear **before** `add`. Its `type=Path` converts the supplied string to a `Path` object. This conversion does not check whether the directory exists; the library functions do that when asked to operate on it.

The default is `Path(".")`, meaning the current working directory of the process. It does not mean the directory containing the Python source. We will continue using `--repo sandbox` in ordinary experiments so generated metadata stays away from the source files.

Replace the whole of `mygit/__main__.py` with this version. All the other package files stay unchanged.

<!-- file: mygit/__main__.py -->
```python
import argparse
from pathlib import Path

from . import commands


def main():
    parser = argparse.ArgumentParser(
        prog="mygit",
        description="Store and stage file contents.",
    )
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("."),
        help="repository directory (default: current directory)",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)
    add_parser = subparsers.add_parser("add", help="stage file contents")
    add_parser.add_argument("files", nargs="+", help="plain filenames to stage")
    args = parser.parse_args()
    try:
        if args.command == "add":
            commands.add(args.repo, args.files)
    except (OSError, ValueError) as error:
        parser.exit(1, f"mygit: {error}\n")


if __name__ == "__main__":
    main()
```

The dispatch still calls the same API: `commands.add(repo_root, filenames)`. The parser produces those two inputs, but it does not calculate identifiers, compress objects, or modify dictionaries. This separation lets a test or another Python program call the useful behavior without manufacturing command-line arguments.

The `try` block contains the application operation. If a known I/O problem or invalid value raises `OSError` or `ValueError`, the `except` block prints a short error to standard error and exits with status 1. A missing file is an I/O error; an unsupported filename or a malformed index is also reported rather than silently ignored.

We deliberately do not catch every possible exception. A programming mistake such as referring to an undefined variable should still produce a traceback that helps locate the bug. Turning every exception into the same friendly message would make broken code harder to diagnose.

## Run the actual command

The preceding chapters created `example.txt` and `other.txt` in `sandbox`. Stage both with the new interface.

```bash
python3 -m mygit --repo sandbox add example.txt other.txt
```

Successful `add` is now silent and exits with status 0. It no longer prints the fixed demonstration's `OK` line. Silence here is part of the command's interface, not evidence that nothing happened.

Check help separately.

```bash
python3 -m mygit --help
python3 -m mygit add --help
```

The first command describes the global option and available subcommands. The second describes the filenames expected by `add`. Help exits successfully without staging anything.

`--repo` chooses a **data directory**, not a location for Python to find the package. Continue running these commands from your own `04-git/`, where `mygit/` is importable. Moving to an unrelated directory and adding `--repo` will not solve `No module named mygit`: Python has to locate the package before it can run its argument parser. We do not install the package or edit `PYTHONPATH` for ordinary use in this track.

## Verify persistence, not just a printed message

Use a separate process to read the index after the command has finished. This check confirms both names are present and verifies the selected bytes for each. Reading and decompressing objects does not alter the selection.

```bash
python3 -B - <<'PY'
import zlib
from pathlib import Path
from mygit import index

root = Path("sandbox")
entries = index.read_index(root)
for filename in ["example.txt", "other.txt"]:
    assert filename in entries
    object_id = entries[filename]
    path = root / ".mygit" / "objects" / object_id[:2] / object_id[2:]
    content = (root / filename).read_bytes()
    expected = b"blob " + str(len(content)).encode("ascii") + b"\0" + content
    assert zlib.decompress(path.read_bytes()) == expected
print("OK command-line add persisted both selections")
PY
```

If this fails after a silent successful add, check that the command and the inspection use the same root. A common mistake is to ignore `args.repo` and keep using the old hardcoded `Path("sandbox")` inside the entry point or library.

## Distinguish invalid syntax from failed work

A process exit status lets another program decide whether a command succeeded. Our interface uses 0 for success, 2 for argument errors handled by `argparse`, and 1 for the known application failures handled in the `except` block.

These commands intentionally fail. Run them individually if you want to inspect their messages; they should not update an index.

```bash
python3 -m mygit
python3 -m mygit add
python3 -m mygit commit
python3 -m mygit add example.txt --repo sandbox
python3 -m mygit --repo sandbox add not_created_for_this_test.txt
```

The first four have invalid command syntax and exit with status 2. In order, they lack a subcommand, lack filenames, name an unknown command, and place the global option after the subcommand. The last request is syntactically valid but refers to a nonexistent sample file, so it exits with status 1. These diagnostics go to standard error.

If you later create a file with that missing-test name, choose a different nonexistent name for the last experiment. The point is to observe a failed file operation, not to depend on a magic reserved filename.

We have now reached the required program interface. It stores blobs and stages top-level regular files in its own `.mygit` directory. It is not an installed `git` command and does not modify the homework repository's `.git`. Next we will check these promises automatically, including cases that the happy-path examples have not exercised.

[Contents](README.md) · [Previous: a package called mygit](05-packages.md) · [Next: check the whole program](07-self-check.md) · [Русская версия](../ru/06-cli.md)
