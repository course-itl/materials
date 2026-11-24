# 7. Check the whole program

[Contents](README.md) · [Previous: the command line](06-cli.md) · [Next: optional classes](08-classes.md) · [Русская версия](../ru/07-self-check.md)

A successful run on one text file is a useful checkpoint, but it does not establish that the program handles empty files, binary data, repeated adds, or invalid requests correctly. We will now test the public functions and the actual command-line interface against the same promises made in the earlier chapters.

The checker below uses only Python's standard library and an installed Git executable. It is local: there is no special server wrapper to invoke and no hidden report format to prepare. A passing run is mechanically observable, so you do not need to paste the output into a submission.

## Why the checks use temporary repositories

Tests should be repeatable without depending on whichever contents are currently in `sandbox/example.txt`. `tempfile.TemporaryDirectory` gives the checker a fresh workspace, and its `with` block removes that workspace automatically when the block ends, including when an assertion raises an exception.

The checker creates test repositories only inside that temporary workspace. It does not reset your sandbox or use the homework repository as a source of expected answers. It also remembers whether a `.mygit` directory and index already exist next to the source, then checks that CLI operations on another root did not change them.

An `assert` expresses an expected result. A failed condition stops the checker and reports the source line that found the mismatch. Do not remove the assertion to make the script reach its final line; inspect the operation being tested and correct the implementation.

Some tests call functions directly, while others use `subprocess.run` to launch a new Python interpreter. A fresh process is essential when checking command-line parsing, exit codes, persistence, and imports. It prevents a previously imported module or an in-memory dictionary from disguising a problem.

`capture_output=True` captures standard output and standard error so assertions can examine them. `result.returncode` contains the exit status. For the CLI calls, `text=True` turns captured output into strings. The calls to Git that receive file contents use bytes instead, so the checker does not accidentally decode binary samples.

## Keep package discovery separate from data roots

The checker deliberately launches some commands from directories that do not contain your package. To make that possible, it puts the source directory in the **child process's** `PYTHONPATH`. `Path(__file__).resolve().parent` locates the checker's own directory, and `os.pathsep` uses the platform's correct separator for that environment variable.

This is test-harness setup, not a workaround to add to `mygit`. The program itself should still have ordinary package imports and explicit repository-root arguments, with no `sys.path` modifications. For normal use you continue to run it from your student `04-git/`. The unusual working directories let the checker prove that the default root is the process's working directory and that an explicit root really selects a different repository.

The checker also initializes an explicitly SHA-1 scratch Git repository. Your Git must support `--object-format=sha1`; an old Git executable is an environment issue, not a reason to change the blob format. As in the earlier chapters, use Linux, macOS, WSL, or the course Linux server, not native Windows. The symbolic-link test needs a filesystem that permits creating links; if your local environment prevents that, use the course Linux server.

## Add the complete checker

Create `check.py` next to `mygit/`, not inside it. Leave its assertions intact.

<!-- file: check.py -->
```python
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import zlib
from pathlib import Path


SOURCE = Path(__file__).resolve().parent
ENV = os.environ.copy()
ENV["PYTHONPATH"] = str(SOURCE) + os.pathsep + ENV.get("PYTHONPATH", "")


def cli(cwd, *arguments):
    return subprocess.run(
        [sys.executable, "-B", "-m", "mygit", *arguments],
        cwd=cwd, env=ENV, capture_output=True, text=True,
    )


def expect_error(function, *arguments):
    try:
        function(*arguments)
    except (OSError, ValueError):
        return
    raise AssertionError("an operation that should fail succeeded")


def run_checks():
    source_metadata = SOURCE / ".mygit"
    source_index = source_metadata / "index.json"
    metadata_existed = source_metadata.exists()
    saved_source_index = source_index.read_bytes() if source_index.exists() else None
    with tempfile.TemporaryDirectory(prefix="mygit-check-") as directory:
        workspace = Path(directory)
        blank = workspace / "import_check"
        blank.mkdir()
        result = subprocess.run(
            [sys.executable, "-B", "-c",
             "import mygit.objects, mygit.index, mygit.commands, mygit.__main__"],
            cwd=blank, env=ENV, capture_output=True, text=True,
        )
        assert result.returncode == 0, result.stderr
        assert result.stdout == "" and result.stderr == "", "imports produced output"
        assert list(blank.iterdir()) == [], "imports wrote files"
        print("OK imports have no application side effects")

        from mygit import objects, index, commands

        root = workspace / "first"
        root.mkdir()
        assert index.read_index(root) == {}
        assert not (root / ".mygit").exists()
        git_root = workspace / "git_reference"
        subprocess.run(
            ["git", "init", "--quiet", "--object-format=sha1", str(git_root)],
            check=True, capture_output=True,
        )
        samples = {
            "empty.bin": b"",
            "ascii.txt": b"hello\n",
            "unicode.txt": "Привет!\n".encode("utf-8"),
            "binary.bin": bytes([0, 255, 10, 0, 128]),
        }
        for filename, content in samples.items():
            (root / filename).write_bytes(content)
            object_id = objects.store_blob(root, filename)
            raw = b"blob " + str(len(content)).encode("ascii") + b"\0" + content
            assert object_id == hashlib.sha1(raw).hexdigest()
            path = root / ".mygit" / "objects" / object_id[:2] / object_id[2:]
            assert zlib.decompress(path.read_bytes()) == raw
            before = path.stat().st_mtime_ns
            assert objects.store_blob(root, filename) == object_id
            assert path.stat().st_mtime_ns == before, "existing object was rewritten"
            expected = subprocess.run(
                ["git", "-C", str(git_root), "hash-object", "--no-filters", "--stdin"],
                input=content, capture_output=True, check=True,
            ).stdout.decode("ascii").strip()
            assert object_id == expected, filename
        assert not (root / ".mygit" / "index.json").exists()
        (root / "copy.txt").write_bytes(samples["ascii.txt"])
        assert objects.store_blob(root, "copy.txt") == objects.store_blob(root, "ascii.txt")
        print("OK blob framing, compression, reuse, Git compatibility, no staging")

        (root / "a.txt").write_bytes(b"A\n")
        (root / "other.txt").write_bytes(b"other\n")
        entries = commands.add(root, ["a.txt", "other.txt"])
        first_id = entries["a.txt"]
        other_id = entries["other.txt"]
        (root / "a.txt").write_bytes(b"B\n")
        assert index.read_index(root)["a.txt"] == first_id
        entries = commands.add(root, ["a.txt"])
        assert entries["a.txt"] != first_id
        assert entries["other.txt"] == other_id
        old_path = root / ".mygit" / "objects" / first_id[:2] / first_id[2:]
        assert zlib.decompress(old_path.read_bytes()) == b"blob 2\0A\n"
        index_path = root / ".mygit" / "index.json"
        assert json.loads(index_path.read_text(encoding="utf-8")) == entries
        print("OK staging preserves snapshots and unrelated entries")

        saved = index_path.read_bytes()
        (workspace / "outside.txt").write_bytes(b"outside\n")
        (root / "folder").mkdir()
        (root / "link.txt").symlink_to(root / "a.txt")
        for filename in ["../outside.txt", str(root / "a.txt"), "folder", "link.txt", "missing.txt", ".hidden", "-flag"]:
            expect_error(commands.add, root, [filename])
            assert index_path.read_bytes() == saved
        expect_error(commands.add, root, ["a.txt", "missing.txt"])
        assert index_path.read_bytes() == saved
        for broken in [b"{", b"[]", b'{"a.txt": "not-an-id"}']:
            index_path.write_bytes(broken)
            expect_error(index.read_index, root)
            expect_error(commands.add, root, ["a.txt"])
            assert index_path.read_bytes() == broken
        index_path.write_bytes(saved)
        print("OK unsupported inputs and corrupt indexes fail without resetting staging")

        second = workspace / "second"
        second.mkdir()
        (second / "a.txt").write_bytes(b"independent\n")
        result = cli(SOURCE, "--repo", str(second), "add", "a.txt")
        assert result.returncode == 0, result.stderr
        assert result.stdout == "" and result.stderr == ""
        assert index.read_index(root) == entries
        assert index.read_index(second)["a.txt"] != entries["a.txt"]
        assert index.read_index(second)["a.txt"] == objects.store_blob(second, "a.txt")
        result = cli(second, "add", "a.txt")
        assert result.returncode == 0, result.stderr
        for arguments in [("--help",), ("add", "--help")]:
            result = cli(blank, *arguments)
            assert result.returncode == 0 and "usage:" in result.stdout, result.stderr
        for arguments in [(), ("add",), ("commit",), ("add", "a.txt", "--repo", str(second))]:
            result = cli(blank, *arguments)
            assert result.returncode == 2 and result.stderr, result
        result = cli(SOURCE, "--repo", str(second), "add", "missing.txt")
        assert result.returncode == 1 and result.stderr
        assert source_metadata.exists() == metadata_existed, "CLI changed source metadata"
        current_source_index = source_index.read_bytes() if source_index.exists() else None
        assert current_source_index == saved_source_index, "CLI changed the source index"
        assert list(blank.iterdir()) == [], "help or argument errors wrote files"
        print("OK CLI, explicit and default roots, help and error exit codes")
    print("OK all checks passed")


if __name__ == "__main__":
    run_checks()
```

In the helper definitions, `*arguments` collects extra positional arguments into a tuple. In a call or list expression, `*arguments` expands that tuple back into individual values. This lets `cli` accept a different number of command-line arguments without building a new helper for each test.

`sys.executable` chooses the same Python interpreter that is running the checker. The `-B` flag is also passed to its child interpreters, so testing imports does not add optional bytecode-cache files to the directories being inspected.

## Run and interpret the result

From your student `04-git/`, run the checker without `-O`: optimization disables the `assert` statements that perform its checks. The `-B` flag below only prevents bytecode-cache writes; it leaves assertions enabled.

```bash
python3 -B check.py
```

A fully passing run prints these six lines and exits successfully:

```text
OK imports have no application side effects
OK blob framing, compression, reuse, Git compatibility, no staging
OK staging preserves snapshots and unrelated entries
OK unsupported inputs and corrupt indexes fail without resetting staging
OK CLI, explicit and default roots, help and error exit codes
OK all checks passed
```

Each line marks a group of completed checks, not a stage that the checker skips after printing once. Running it again uses a fresh temporary workspace and repeats the tests. Your source and any pre-existing index next to it should remain unchanged. The checker detects unintended source-index changes; it is not a backup system that can repair a buggy implementation after it writes to the wrong place.

The tests exercise the program through its public functions, stored bytes, and process interface rather than inspecting the spelling of your implementation. For example, a blob is decompressed and compared with expected bytes, then its identifier is independently compared with real Git. Printing a convincing message cannot satisfy those conditions.

## Fix the earliest failure first

A `ModuleNotFoundError` at the first group usually means a package-layout or import error. Check the move from flat modules to `mygit/`, the relative imports, and the location of `check.py`. Output or file writes during the import check point to executable application work left at the top level rather than behind a main guard.

A mismatch against Git points back to the blob header, byte count, or choice of bytes being hashed. A decompression error suggests that the stored file is not a zlib-compressed complete object. Failure only on binary or Unicode samples often means that file contents were decoded or counted as text somewhere. The file should be read with `read_bytes()`.

A staging failure means that the selection and the working file have become confused, or that adding one name discarded other mappings. Revisit the sequence in `commands.add`: read the existing index, update named entries, then write the whole dictionary. The older object must remain unchanged.

An invalid-input failure often means that validation happens too late or follows a symbolic link. A corrupt-index failure may mean that a broad exception handler is replacing a damaged file with `{}`. Missing metadata is allowed; malformed existing metadata is not permission to reset staging.

A CLI failure may involve the old demonstration print, wrong exit codes, option placement, or an ignored root argument. The parser belongs in `__main__.py`; the library functions must use their `repo_root` argument rather than a fixed directory. A Git initialization error or a symbolic-link permission error may instead be an environment limitation; check the tool requirements before editing working application code.

## Finish the required track

The required source layout is `check.py` beside `mygit/`, containing `__init__.py`, `__main__.py`, `objects.py`, `index.py`, and `commands.py`. Earlier standalone demonstration scripts may remain as source checkpoints. Generated objects, the experimental index, the sandbox, and bytecode caches remain ignored by real Git.

The result intentionally lacks `init`, trees, commits, history commands such as `log`, and `checkout`. It does not support recursive add, recording deletions, executable modes, or Git's binary index format. It also makes no concurrency or crash-recovery guarantees. Path checks enforce our small interface; they do not make it safe to use hostile repository metadata as a production storage service.

Once the checker passes, submit the code on your `04-git` branch through the [existing Git and pull-request workflow](../../03-git/README.md). Inspect the real Git diff so the request contains source rather than generated sandbox data. No report, screenshot, pasted check output, or prose answer is required. The supplied checker is local; this chapter does not introduce a week-four server check command or PR automation.

You can stop here with the required work complete. If you want to see what a small Python class can contribute without rewriting the storage algorithms, continue to the optional appendix.

[Contents](README.md) · [Previous: the command line](06-cli.md) · [Next: optional classes](08-classes.md) · [Русская версия](../ru/07-self-check.md)
