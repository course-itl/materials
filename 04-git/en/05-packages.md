# 5. A package called mygit

[Contents](README.md) · [Previous: modules and imports](04-modules.md) · [Next: the command line](06-cli.md) · [Русская версия](../ru/05-packages.md)

Our reusable modules now work, but they have very general top-level names: `objects`, `index`, and `commands`. A larger project could easily need another module with one of those names. We will group the modules under a package called `mygit`, so that their full names become `mygit.objects`, `mygit.index`, and `mygit.commands`.

A package provides a namespace and an organization for modules. It does not require uploading anything to a package registry or installing a third-party dependency. We will run this package directly from our student `04-git/` directory.

## Move the existing implementation

The current checkpoint has `objects.py`, `index.py`, `commands.py`, and `run_mygit.py` alongside `sandbox/`. Run the following commands once from that directory.

```bash
mkdir mygit
mv objects.py index.py commands.py mygit/
mv run_mygit.py mygit/__main__.py
```

These are moves, not copies. We do not want obsolete root-level modules left beside the new package. Otherwise an old `import index` might accidentally succeed by finding the wrong file and hide a mistake in the refactor. If you are returning to a partially completed chapter and the files have already moved, continue from that state instead of trying to move them again.

There has never been a source file named `mygit.py` in this sequence. Do not create one now: a single module with that name would compete with the package directory we are building. The directory `mygit/` contains code and is a sibling of `sandbox/`, which contains disposable data.

A conventional Python package has an `__init__.py` file. It can be empty. Create `mygit/__init__.py` using the complete listing below; its comment is only a reminder, with no executable behavior.

<!-- file: mygit/__init__.py -->
```python
# Package marker; no startup work belongs here.
```

Python also supports namespace packages without this file, but they solve a different organization problem and are unnecessary here. We use an ordinary package so its boundary is explicit.

Importing a package executes its `__init__.py`, but that file does not automatically import every module in the directory. A package is not an instruction to run all its source files. Keeping `__init__.py` empty of actions helps keep imports predictable.

## Import a sibling module, not a top-level name

Inside `mygit/commands.py`, plain `import objects` still requests a top-level module named `objects`. Moving the file does not turn that statement into a sibling import. We must say explicitly that `objects` and `index` belong to the same package.

`from . import objects` uses a relative import. The dot refers to the current package context, recorded in `__package__`; it is not the shell's current directory. In this module the package is `mygit`, so the import means `mygit.objects`. `from . import index` similarly means `mygit.index`.

Replace the whole of `mygit/commands.py` with this version. Only its imports change; `add` retains the same two arguments and storage behavior.

<!-- file: mygit/commands.py -->
```python
from . import objects
from . import index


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

Leave `mygit/objects.py` and `mygit/index.py` exactly as they were in the previous chapter. They use only standard-library imports, which remain absolute. We do not add a dot before `pathlib`, `json`, `hashlib`, or `zlib`: these are not children of our package.

A second leading dot in an explicit relative import refers to the parent package. For example, in a hypothetical module `mygit.tools.inspect`, `from .. import objects` would refer to `mygit.objects`. This is only an illustration of package naming; do not create a `tools` directory or add that import to our actual files. Trying to go above the top-level package is an import error, not a way to access arbitrary parent directories on disk.

## Give the package an entry point

When you run `python3 -m mygit`, Python locates the package and executes its `__main__.py` as the main program. That is why we moved `run_mygit.py` to this special filename. The `-m` option names a module or package, not a source-file path; do not append `.py` to `mygit`.

The entry point is now inside the package, so it too needs a relative import. Replace the whole of `mygit/__main__.py` with the following content.

<!-- file: mygit/__main__.py -->
```python
from pathlib import Path

from . import commands


def main():
    commands.add(Path("sandbox"), ["example.txt"])
    print("OK staged example.txt")


if __name__ == "__main__":
    main()
```

There are two different special names here. `__init__.py` marks and initializes the package when it is imported. `__main__.py` defines what happens when the package is run with `-m`. Importing `mygit` does not run `mygit.__main__`. Explicitly importing `mygit.__main__` loads its definitions but still does not call `main`, because the guard is false for that ordinary import.

With `-m`, the executing entry point has `__name__ == "__main__"` and also retains its package context. That combination lets the guard call `main` and lets `from . import commands` resolve correctly.

Do not run `python3 mygit/__main__.py`. That treats the file as an independent script without the package context needed by its relative import, so it fails with an error about a relative import and no known parent package. The solution is `python3 -m mygit`, not rewriting imports or editing `sys.path`.

## Test the new layout

Your reusable files should now have this layout. Earlier standalone demos can remain beside the package, but there should be no obsolete root-level `objects.py`, `index.py`, `commands.py`, or `run_mygit.py`.

```text
04-git/
    mygit/
        __init__.py
        __main__.py
        objects.py
        index.py
        commands.py
    sandbox/
```

Stay in the outer student `04-git/`, where Python can find the `mygit` directory, and run:

```bash
python3 -m mygit
python3 -B -c 'import mygit, mygit.objects, mygit.index, mygit.commands, mygit.__main__'
```

The first command should still print `OK staged example.txt`. We have changed how the program is organized and launched, not its temporary fixed choice of file. The second command should be silent and perform no application writes; `-B` again prevents bytecode-cache writes as well.

Confirm that the public functions are accessible through their package modules.

```bash
python3 -B - <<'PY'
from pathlib import Path
from mygit import index

entries = index.read_index(Path("sandbox"))
assert "example.txt" in entries
assert "other.txt" in entries
print("OK package reads the existing index")
PY
```

This example uses `from mygit import index` from outside the package and then a qualified `index.read_index` call. It does not rely on `__init__.py` importing children in advance. Python can load the requested submodule as part of this import.

If Python reports `No module named mygit`, first check your working directory and the package directory's spelling. If it reports `No module named objects`, inspect the imports in `mygit/commands.py`; an old absolute import probably survived the move. We do not need installation, environment-variable changes, or search-path hacks for normal use from the student directory.

The package now has a stable launch command. Next we will replace its fixed example with real command-line arguments, while leaving the storage modules alone.

[Contents](README.md) · [Previous: modules and imports](04-modules.md) · [Next: the command line](06-cli.md) · [Русская версия](../ru/05-packages.md)
