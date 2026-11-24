# 4. Modules and imports

[Contents](README.md) · [Previous: the staging index](03-index.md) · [Next: a package called mygit](05-packages.md) · [Русская версия](../ru/04-modules.md)

The previous script contains useful functions and a destructive sample experiment in the same file. Reusing those functions from another script would be awkward: importing `stage_demo` would execute its top-level writes to `sandbox/example.txt` as well as define the functions. Copying the functions into every new script would avoid that immediate problem but create several versions to maintain.

We will now separate reusable code from the decision to run an experiment. The storage algorithm will not change. The result will be four files that can be imported silently or launched deliberately.

## What importing a module does

A Python source file can be used as a **module**. When Python first imports it in a process, it executes its top-level statements in that module's own namespace. An `import` statement is executable work, and so is a `def` statement: `def` creates a function object and binds its name. The body of that function, however, does not run until something calls it.

This is not the same as copying a C++ header into another file. `import objects` binds a module object to the name `objects`. A function inside that module is then accessed as `objects.store_blob`. The qualifier makes the origin of the function visible.

Ordinary imports are cached within a process, so importing the same module again normally reuses it rather than executing its top-level code again. A new Python process has a new import cache. Do not use that caching as an excuse for top-level file writes: the first import would still perform them, and every new process would do so again.

Each module has its own names. Importing `Path` in one file does not make `Path` magically available in every other file. Each module imports the names it needs, whether they come from the standard library or another local module. None of these imports requires installing packages with `pip`.

## Separate the storage layers

Create the following four files directly inside your own `04-git/`, next to the existing demonstration scripts. Keep the earlier scripts as checkpoints if you wish. The new program does not import any of them.

`objects.py` owns source-path validation and blob storage. It needs hashing, compression, and filesystem paths, but it does not need to know that an index exists.

<!-- file: objects.py -->
```python
import hashlib
import zlib
from pathlib import Path


def source_path(repo_root, filename):
    root = Path(repo_root)
    if not root.is_dir():
        raise NotADirectoryError(f"repository directory does not exist: {root}")
    if (
        not filename
        or filename.startswith((".", "-"))
        or Path(filename).name != filename
        or "\\" in filename
    ):
        raise ValueError(f"expected a plain filename, not a path: {filename!r}")
    path = root / filename
    if path.is_symlink() or not path.is_file():
        raise ValueError(f"expected a regular, non-symlink file: {filename!r}")
    return path


def store_blob(repo_root, filename):
    content = source_path(repo_root, filename).read_bytes()
    header = b"blob " + str(len(content)).encode("ascii") + b"\0"
    raw_object = header + content
    object_id = hashlib.sha1(raw_object).hexdigest()
    object_path = (
        Path(repo_root) / ".mygit" / "objects"
        / object_id[:2] / object_id[2:]
    )
    object_path.parent.mkdir(parents=True, exist_ok=True)
    if not object_path.exists():
        object_path.write_bytes(zlib.compress(raw_object))
    return object_id
```

`index.py` owns the conversion between a Python dictionary and the persistent JSON index. Its `read_index` and `write_index` keep their explicit repository-root parameter. There is no shared global root hidden in either storage module.

<!-- file: index.py -->
```python
import json
from pathlib import Path


def read_index(repo_root):
    root = Path(repo_root)
    if not root.is_dir():
        raise NotADirectoryError(f"repository directory does not exist: {root}")
    path = root / ".mygit" / "index.json"
    if not path.exists():
        return {}
    entries = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(entries, dict):
        raise ValueError("index must contain a JSON object")
    for object_id in entries.values():
        if not isinstance(object_id, str) or len(object_id) != 40:
            raise ValueError("index values must be 40-character SHA-1 IDs")
        for character in object_id:
            if character not in "0123456789abcdef":
                raise ValueError("index contains an invalid SHA-1 ID")
    return entries


def write_index(repo_root, entries):
    root = Path(repo_root)
    if not root.is_dir():
        raise NotADirectoryError(f"repository directory does not exist: {root}")
    path = root / ".mygit" / "index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(entries, indent=2, sort_keys=True, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")
```

`commands.py` connects those two storage layers. Notice the ordinary module imports and the qualified calls. The local dictionary is named `entries`, not `index`: using `index` for it would hide the imported module under a different value and make `index.write_index(...)` fail.

<!-- file: commands.py -->
```python
import objects
import index


def add(repo_root, filenames):
    for filename in filenames:
        objects.source_path(repo_root, filename)
    entries = index.read_index(repo_root)
    for filename in filenames:
        object_id = objects.store_blob(repo_root, filename)
        entries[filename] = object_id
    index.write_index(repo_root, entries)
    return entries
```

The body of `add` is still the same sequence: validate the requests, load the selection, store each requested snapshot, update the corresponding mapping, and write the resulting index. Refactoring the source layout should not quietly change that contract.

## Decide when the program should run

We also need an entry point: a small file whose job is to start the program. For now it will stage the same example file every time. We will add command-line parsing later.

Python gives each module a `__name__`. When a file is imported normally, this is its module name, such as `"run_mygit"`. When Python runs the file as the main program, the value is `"__main__"`. The condition at the bottom uses that distinction to choose whether to call `main`.

Create `run_mygit.py` with this complete content.

<!-- file: run_mygit.py -->
```python
from pathlib import Path

import commands


def main():
    commands.add(Path("sandbox"), ["example.txt"])
    print("OK staged example.txt")


if __name__ == "__main__":
    main()
```

The name `main` is a convention, not a special Python function that runs automatically. The actual call is the indented `main()` beneath the guard. Merely importing the module defines this function and evaluates the condition; the condition is false, so no sample is staged.

The guard does not protect unrelated statements above it. If you placed `commands.add(...)` at the top level before `def main`, that statement would still run during import. Put application actions inside the function, not merely near a main guard.

## Check execution and import separately

First run the entry point normally from your student `04-git/`.

```bash
python3 run_mygit.py
```

It should print `OK staged example.txt`. It stages the current bytes of `sandbox/example.txt` without replacing the working file. If the previous chapter left `B\n` there, that is the version it selects. The index should still include `other.txt` because `add` preserves unrelated entries.

Now import all four modules in a fresh process.

```bash
python3 -B -c 'import objects, index, commands, run_mygit'
```

This command should produce no output and make no application data writes. The `-B` flag also disables Python's optional bytecode-cache writes, which could otherwise create `__pycache__` even when the application's imports have no side effects. We distinguish interpreter caching from accidentally staging files during import.

Finally, call the reusable code from another short program. This reads the existing index rather than executing the old standalone experiment.

```bash
python3 -B - <<'PY'
from pathlib import Path
import index

entries = index.read_index(Path("sandbox"))
assert "example.txt" in entries
assert "other.txt" in entries
print("OK reusable index module")
PY
```

If an import reports a missing module, check that the four new files are in your student `04-git/` and that you ran the command from there. If importing prints the demo's `OK` line or changes the sample, look for calls at the top level rather than inside `main`. If calling `index.read_index` fails with an attribute error, check whether another variable has overwritten the name `index`.

These checks separate two promises. Running the entry point performs the requested application action. Importing the reusable definitions makes them available without taking that action. The next chapter will preserve both promises while giving the group of modules a package name.

[Contents](README.md) · [Previous: the staging index](03-index.md) · [Next: a package called mygit](05-packages.md) · [Русская версия](../ru/04-modules.md)
