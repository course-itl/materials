# 8. Optional: a class that remembers the repository

[Contents](README.md) · [Previous: check the whole program](07-self-check.md) · [Next: return to contents](README.md) · [Русская версия](../ru/08-classes.md)

The required program is complete once the checker in the previous chapter passes. You do not need classes to make it work, and the checker does not require this appendix. The question here is narrower: can a class make repeated calls more convenient without duplicating the algorithms we already tested?

Our functions all take a repository root. That explicit argument makes the dependency clear and lets one process operate on different repositories. When a caller performs several operations on the same repository, however, repeatedly passing the same path is a little repetitive. A small object can remember that path while delegating the actual work to the existing functions.

## Store context, not another implementation

We will introduce `Repository`. Each instance holds one attribute, `root`. Its `add` and `read_index` methods forward requests to `commands.add` and `index.read_index` with that stored root.

This is not a reason to create a class for every blob, a class hierarchy for commands, or a second copy of the JSON code. Those would add structure without solving a problem in the current program. The useful state here is simply the repository location.

Python uses `class Repository:` to define a class. A function defined inside it can become a method bound to an instance. The method's first parameter is conventionally named `self`, meaning the instance on which it was called. Unlike C++'s implicit `this`, that parameter is written explicitly in the Python method definition.

`__init__` initializes a newly created instance. Assigning `self.root = ...` stores an attribute on that instance, rather than a temporary local variable in the method. Python does not need a separate field declaration for this small class. `__init__` does not return the instance; Python supplies the instance and calls the initializer as part of construction.

Create `mygit/repository.py` with this complete content. No existing package file needs to change.

<!-- file: mygit/repository.py -->
```python
from pathlib import Path

from . import commands
from . import index


class Repository:
    def __init__(self, root):
        self.root = Path(root).resolve()

    def add(self, filenames):
        return commands.add(self.root, filenames)

    def read_index(self):
        return index.read_index(self.root)
```

Calling `Repository("sandbox")` creates a wrapper with an absolute root path. `Path(root).resolve()` anchors a relative path to the working directory at construction time, so the stored location does not later drift just because some other code changes the process's directory. Our library still does not call `chdir` itself.

The initializer does **not** create an on-disk repository, write an index, or check that every later operation will succeed. The name `__init__` is Python's object-initialization protocol, not an implementation of `git init`. Existing functions continue to check the root when an operation is attempted.

## Understand a bound method call

If `repo` is an instance, `repo.add(["example.txt"])` supplies that instance as `self` automatically. You supply only the filenames. For this class, the call is equivalent in effect to `Repository.add(repo, ["example.txt"])`, whose body calls `commands.add(repo.root, ["example.txt"])`.

The method returns the dictionary returned by `commands.add`; it does not throw that useful value away or convert it to a print statement. Likewise, `repo.read_index()` returns the current dictionary read from disk.

The attribute belongs to an instance. Constructing two wrappers with different roots gives them two different `root` values. There is no global root shared between every `Repository` object, and no need to create a separate class definition for each directory.

Notice what the class does not store: an index dictionary. Caching the result of `read_index` in `__init__` would make the object stale whenever another caller updated the repository. This wrapper reads through the existing function on every call instead.

## Prove that the contexts stay separate

The following experiment creates two temporary directories with different contents under the same filename. It checks that constructing wrappers does not create metadata, that each add uses the correct root, and that a change through the original functional API is immediately visible through an existing wrapper.

Run it from your student `04-git/`. It creates only temporary test data, removed automatically when the `with` block ends; it does not touch your sandbox.

```bash
python3 -B - <<'PY'
from pathlib import Path
from tempfile import TemporaryDirectory

from mygit import commands
from mygit.repository import Repository

with TemporaryDirectory(prefix="mygit-class-") as directory:
    workspace = Path(directory)
    left_root = workspace / "left"
    right_root = workspace / "right"
    left_root.mkdir()
    right_root.mkdir()
    (left_root / "note.txt").write_bytes(b"left\n")
    (right_root / "note.txt").write_bytes(b"right\n")

    left = Repository(left_root)
    right = Repository(right_root)
    assert left.root == left_root.resolve()
    assert right.root == right_root.resolve()
    assert not (left_root / ".mygit").exists()
    assert not (right_root / ".mygit").exists()

    left_entries = left.add(["note.txt"])
    right_entries = right.add(["note.txt"])
    assert left_entries["note.txt"] != right_entries["note.txt"]
    assert left.read_index() == left_entries
    assert right.read_index() == right_entries

    old_id = left_entries["note.txt"]
    (left_root / "note.txt").write_bytes(b"left, changed\n")
    assert left.read_index()["note.txt"] == old_id
    updated = commands.add(left_root, ["note.txt"])
    assert updated["note.txt"] != old_id
    assert left.read_index() == updated
    assert right.read_index() == right_entries

print("OK independent roots and fresh index reads")
PY
```

The output should be `OK independent roots and fresh index reads`. The two identifiers initially differ because the bytes differ, not because the wrapper objects have different identities. Identical file contents would produce the same blob identifier in either root, while still being stored in separate object directories.

The edit to `left/note.txt` does not immediately change its staged selection, just as in the earlier experiments. The direct `commands.add` call then changes the selection on disk, and `left.read_index()` sees it without reconstructing `left`. This is the promised absence of an index cache. The assertions for `right` verify that the other root remains independent throughout.

## Keep the original interface working

We have added a convenience interface, not replaced the required functional API. The command-line program can keep calling `commands.add(args.repo, args.files)` exactly as before. The required checker can keep importing `objects`, `index`, and `commands` from the package. There is no need to re-export `Repository` from `mygit/__init__.py`; callers that want it can import it explicitly from `mygit.repository`.

Rerun the required check after adding the file.

```bash
python3 -B check.py
```

It should still print all six `OK` lines. If a small wrapper breaks the existing tests, inspect whether you changed an underlying module unnecessarily or introduced top-level application actions during import.

This is the practical role of the class in this project: remember one piece of context and give repeated operations a convenient spelling. The blob format, index persistence, validation rules, and command-line behavior remain the responsibility of the same functions you already built and checked. No inheritance or new history feature is needed to make the example useful.

[Contents](README.md) · [Previous: check the whole program](07-self-check.md) · [Next: return to contents](README.md) · [Русская версия](../ru/08-classes.md)
