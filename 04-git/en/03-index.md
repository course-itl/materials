# 3. The staging index

[Contents](README.md) · [Previous: bytes and blobs](02-blobs.md) · [Next: modules and imports](04-modules.md) · [Русская версия](../ru/03-index.md)

The object store answers a question about contents: which stored bytes belong to this identifier? It cannot answer a question about a filename, because blobs have no filenames. We need another structure that connects a name to the version selected by `add`.

That structure is the **index**. In our program it will be a dictionary whose keys are filenames and whose values are blob identifiers. When saved to disk, it becomes `sandbox/.mygit/index.json`. The object store preserves contents; the index records the current selection. These are two different storage roles.

## A list of requests, a dictionary of selections

A list represents the filenames supplied to one call, for example `["example.txt", "other.txt"]`. Iterating over that list gives each requested filename in turn. The index, in contrast, needs lookup by name. A Python dictionary serves that purpose much like a `std::map` or `std::unordered_map` in C++.

For a dictionary named `entries`, `entries[filename] = object_id` inserts a new mapping or replaces the existing value for that key. It does not append another copy of the filename. This is exactly what staging needs: adding a file again replaces its selection, while entries for other files remain unchanged.

Reading `entries[filename]` returns its selected identifier. An absent key raises `KeyError`, which is different from an empty dictionary or a missing index file. Later, `for filename, object_id in entries.items():` will let us visit key/value pairs. The two names unpack the pair returned for each dictionary entry.

The index represents the whole proposed snapshot, not just a list of recently changed files. A hypothetical future commit would record that selection; the index would not be cleared after every commit. Our project stops before implementing commits, but keeping this model straight explains why adding one file must preserve unrelated entries.

## Keep the selection after Python exits

A dictionary exists only inside a running Python process. To reuse it in the next invocation, we must serialize it to a file. JSON is convenient here because our values are simple strings.

`json.dumps(entries)` converts a Python object into JSON text; it does not write a file. `json.loads(text)` converts JSON text back into Python objects; it does not read a file. Our functions combine those conversions with `Path.write_text` and `Path.read_text` to provide persistence.

`indent=2` makes the saved file readable. `sort_keys=True` gives filenames a stable order in that representation, and `ensure_ascii=False` keeps Unicode names readable rather than escaping all their non-ASCII characters. We write the JSON as UTF-8 and add a final newline. These presentation choices do not change what dictionary it represents.

A missing index means that no files have been staged yet, so `read_index` returns `{}`. A damaged index is a different situation. Invalid JSON, a list where a dictionary should be, or malformed identifiers should raise an error. Silently replacing such a file with an empty dictionary would lose previously staged selections while making the operation look successful.

## Add without confusing disk state and memory

Our `add` function will first validate all requested source paths. It then reads the existing index and stores a blob for each requested file, updating a dictionary in memory. Only after these steps does it write the new index. For a request containing a missing filename, validation fails before changing the index.

This ordering is useful, but it is not a complete transaction system. A later I/O failure can leave newly written, unreferenced objects behind. Writing the index is not crash-safe, and files can change between a check and a read. We assume ordinary single-user experiments with trusted metadata; we do not promise rollback, locking, or protection against concurrent changes.

We will keep this checkpoint as a standalone script. Do not import functions from `blob_demo.py`: its bottom-level experiment would also run during import. The next chapter will solve that organization problem explicitly.

**The experiment below replaces `sandbox/example.txt` first with `A` and a newline, then with `B` and a newline. It also creates or replaces `sandbox/other.txt`.** These are the disposable samples, not your source files. Do not reset the initial fixtures in the middle of this experiment.

Create `stage_demo.py` with this complete content.

<!-- file: stage_demo.py -->
```python
import json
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


def add(repo_root, filenames):
    for filename in filenames:
        source_path(repo_root, filename)
    entries = read_index(repo_root)
    for filename in filenames:
        object_id = store_blob(repo_root, filename)
        entries[filename] = object_id
    write_index(repo_root, entries)
    return entries


root = Path("sandbox")
(root / "example.txt").write_bytes(b"A\n")
(root / "other.txt").write_bytes(b"other\n")
first = add(root, ["example.txt", "other.txt"])
first_id = first["example.txt"]
(root / "example.txt").write_bytes(b"B\n")
assert read_index(root)["example.txt"] == first_id
second = add(root, ["example.txt"])
assert second["example.txt"] != first_id
assert second["other.txt"] == first["other.txt"]
old_path = root / ".mygit" / "objects" / first_id[:2] / first_id[2:]
assert zlib.decompress(old_path.read_bytes()) == b"blob 2\0A\n"
print("OK staged snapshot changes only when added again")
```

## Observe the two versions

Run the script from your student `04-git/`.

```bash
python3 stage_demo.py
```

The expected final line is `OK staged snapshot changes only when added again`. Before that line, the assertions check a sequence of state changes.

The first `add` selects the `A\n` contents for `example.txt` and the initial contents of `other.txt`. Writing `B\n` changes the working file but not the saved index: its selection still points to `A\n`. Only the second `add` updates that selection to the blob for `B\n`. Because the second request names only `example.txt`, the mapping for `other.txt` survives unchanged.

The last assertion also follows the old identifier back into the object store. The blob for `A\n` still exists and still contains the old bytes. Updating a dictionary entry did not edit that object in place. This is the distinction between replacing a selection and replacing stored content.

The dictionaries `first` and `second` are separate results from separate calls. Each `add` reads the persistent index again. We are not keeping one global mutable dictionary and hoping that it somehow survives the process ending.

## Read the saved result in another process

The demonstration process has now exited, but its JSON file remains. The following command launches a new Python process, reads that file, prints its mappings, and checks the selected contents. It does not import `stage_demo`, so it does not rerun the experiment.

```bash
python3 - <<'PY'
import json
import zlib
from pathlib import Path

root = Path("sandbox")
entries = json.loads((root / ".mygit" / "index.json").read_text(encoding="utf-8"))
for filename, object_id in entries.items():
    print(filename, object_id)
assert "example.txt" in entries and "other.txt" in entries
object_id = entries["example.txt"]
path = root / ".mygit" / "objects" / object_id[:2] / object_id[2:]
assert zlib.decompress(path.read_bytes()) == b"blob 2\0B\n"
print("OK index survived a separate process")
PY
```

Here `in entries` tests whether a key exists in the dictionary. The final `OK` demonstrates persistence directly: a fresh process recovered the selected identifier and used it to locate the staged bytes. Nothing depended on the first script's local variables remaining alive.

If reading JSON fails, inspect the actual file and your `write_index` function rather than adding an `except` clause that returns `{}` for every error. If `other.txt` disappears after the second add, look for code that creates a new empty dictionary instead of loading the old index. If the first selection changes as soon as you edit the working file, check whether you are storing bytes or merely remembering a path to read later.

At this point we have the core behavior, but it is trapped inside a script with an experiment at the bottom. Next we will make the functions safe to import without creating or changing any repository data.

[Contents](README.md) · [Previous: bytes and blobs](02-blobs.md) · [Next: modules and imports](04-modules.md) · [Русская версия](../ru/03-index.md)
