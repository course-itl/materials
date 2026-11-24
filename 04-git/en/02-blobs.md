# 2. Bytes and blobs

[Contents](README.md) · [Previous: files and functions](01-files.md) · [Next: the staging index](03-index.md) · [Русская версия](../ru/02-blobs.md)

A file can be renamed without changing its contents. Git takes advantage of this by storing file contents separately from filenames. Its object for a file's contents is called a **blob**. In this chapter, we will construct a blob in Git's format and store it under an identifier calculated from its bytes.

This chapter needs the sample files created in [chapter 1](01-files.md). Keep running commands from your own homework `04-git/`. We will pass `sandbox` explicitly as the directory that holds our experimental repository, rather than letting a storage function guess where to work.

## Text is not the same thing as bytes

Python has different types for text and for byte sequences. A `str` stores Unicode text. A `bytes` object stores byte values. Converting text to bytes requires an encoding; converting bytes back to text requires the corresponding decoding rule.

Create `encoding_demo.py` with the following complete script.

<!-- file: encoding_demo.py -->
```python
text = "Привет"
data = text.encode("utf-8")
print(text, len(text))
print(data, len(data))
assert len(text) == 6
assert len(data) == 12
assert data.decode("utf-8") == text
print("OK encoding round trip")
```

Run it.

```bash
python3 encoding_demo.py
```

The first length is 6 and the second is 12. `len(text)` counts Unicode code points in this string, while `len(data)` counts bytes. For these six letters the code-point count also matches the visible letter count; that is not true for every possible Unicode string. Python may display non-ASCII bytes using escapes such as `\xd0`. Those are a readable representation of byte values, not additional characters stored in the byte sequence.

The last assertion checks a round trip: encoding and then decoding with UTF-8 returns the original text. This does not imply that every file should be decoded. An image, an executable, or our `binary.bin` sample may not be UTF-8 at all. A blob-storage function must read and retain bytes without attempting to interpret them.

## Describe the payload before hashing it

Git does not calculate a blob identifier from the payload alone. It first creates an uncompressed object consisting of a header followed immediately by the payload:

```text
blob <decimal byte count><one NUL byte><file bytes>
```

The spaces and separators are part of the format. For a file containing `A` followed by a newline, the entire object can be written in a Python bytes literal as `b"blob 2\0A\n"`. The count is 2 because both `A` and the newline are bytes in the file.

In that literal, `\0` denotes one NUL byte, with numeric value zero. It does not store a backslash followed by the character `0`. Git uses that byte to end the header. A NUL appearing later in the payload is ordinary file data and must be preserved.

Our code builds the header using `str(len(content)).encode("ascii")`. `len` gives an integer, `str` writes its decimal representation as text, and `encode` converts those decimal digits to bytes. We can then join it to other `bytes` values with `+`. Python will not silently join a `str` to `bytes`; that distinction helps prevent accidental encoding mistakes.

Next we hash the **uncompressed header plus payload**, and only then compress that same complete object for storage. Hashing the compressed bytes, hashing only the payload, or putting a character count in the header would all produce the wrong identifier.

## Keep the repository location explicit

The two inputs to `store_blob(repo_root, filename)` have different jobs. `repo_root` is a directory, such as `Path("sandbox")`. `filename` is a single filename inside that directory, such as `"example.txt"`. The root may be a string or a `Path`; a relative root is relative to the shell's current working directory. The functions never change that working directory.

We deliberately support only ordinary top-level files. `source_path` checks that the root exists, rejects names starting with `.` or `-`, rejects path components and backslashes, and rejects directories and symbolic links. This keeps the exercise small: we do not need recursive traversal or decisions about following links. Ordinary Unicode filenames and Unicode contents are supported; this is not an ASCII-only filename rule.

`raise ValueError(...)` explicitly reports an unacceptable argument. An `f"..."` string inserts the expressions inside braces into a message. In `{filename!r}`, `!r` asks for a representation that makes quotes and some otherwise invisible characters visible. The caller receives an error rather than an apparently valid identifier.

These checks are limits of our interface, not a complete security boundary. We trust the chosen repository directory and assume that the tool owns its `.mygit` metadata. We are not building a storage sandbox for hostile metadata or concurrent users.

Create `blob_demo.py` with this complete script.

<!-- file: blob_demo.py -->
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


root = Path("sandbox")
object_id = store_blob(root, "example.txt")
print("Blob ID:", object_id)
path = root / ".mygit" / "objects" / object_id[:2] / object_id[2:]
raw = zlib.decompress(path.read_bytes())
content = (root / "example.txt").read_bytes()
assert raw == b"blob " + str(len(content)).encode("ascii") + b"\0" + content
assert store_blob(root, "example.txt") == object_id
print("Stored bytes:", raw)
print("OK blob storage without staging")
```

## Follow the object to disk

`hashlib` and `zlib` are standard-library modules. The expression `hashlib.sha1(raw_object).hexdigest()` produces a 40-character hexadecimal SHA-1 identifier. We use SHA-1 here to match a SHA-1 Git repository. This is a compatibility exercise, not a recommendation for password storage or a claim that SHA-1 provides modern collision resistance.

The identifier also determines the object's path. `object_id[:2]` is a slice containing its first two characters, while `object_id[2:]` contains the rest. Splitting the name puts objects into subdirectories rather than one very large directory. For an identifier beginning with `ab`, its file will be under `sandbox/.mygit/objects/ab/`.

The `parent` property names the containing directory. `mkdir(parents=True, exist_ok=True)` creates missing directory levels and accepts existing ones. The file is written only when it is absent. Calling `store_blob` again on identical contents returns the same identifier and reuses the existing object instead of rewriting it.

Run the demonstration.

```bash
python3 blob_demo.py
```

It prints an identifier, the decompressed object, and `OK blob storage without staging`. The assertions confirm that the stored file decompresses to exactly the expected header and contents, and that storing the unchanged sample again returns the same identifier. The script does not create an index. Storage and staging will be separate operations.

Notice what never enters `raw_object`: the filename. Two files with identical bytes receive the same blob identifier even if their names differ. Conversely, changing a newline changes the payload and therefore normally changes the identifier. We will compare identifiers calculated from actual files instead of relying on a hardcoded value that might not match an edited sample.

## Ask real Git about the same bytes

Modern Git can use different object formats, so make a scratch repository with SHA-1 explicitly selected. Run these commands from your student `04-git/`, not from inside `sandbox`.

```bash
git init --quiet --object-format=sha1 sandbox/git_reference
git -C sandbox/git_reference rev-parse --show-object-format
git -C sandbox/git_reference hash-object --no-filters ../example.txt
```

The format command should print `sha1`. The last command should print the same identifier as the `Blob ID:` line from `blob_demo.py`, provided the file has not changed between runs. `-C` makes Git operate from `sandbox/git_reference`, so `../example.txt` points to the same sample our Python script reads.

`--no-filters` asks Git to hash the exact file bytes without transformations configured for working-tree files. We have not passed `-w`, so `hash-object` calculates an identifier but does not write a Git object. The scratch `git init` creates a separate `.git` inside the ignored sandbox; it does not initialize or replace the real homework repository.

If Git reports that `--object-format` is unknown, use a newer Git installation or the course Linux environment. If the identifiers differ, compare the header construction, check that the length is a byte length, and confirm that both commands read the same file. Do not remove the header merely to make the code shorter.

## What is still missing

Real Git also has trees, which associate names and metadata with objects; commits, which identify a tree and record history-related information; and references, which name positions in that history. We have not implemented any of those. A collection of blobs is not yet a history of named files.

Our next step is smaller: remember which blob is currently selected for each filename. That selection will live in a JSON index. Real Git's index is a binary format, so our index will be educational rather than a file that real Git can read. Only the blob object format and identifiers are compatible here.

You may rerun `blob_demo.py` in later chapters. It stores whatever bytes `example.txt` contains at that time, reuses an existing object when possible, and still does not stage anything.

[Contents](README.md) · [Previous: files and functions](01-files.md) · [Next: the staging index](03-index.md) · [Русская версия](../ru/02-blobs.md)
