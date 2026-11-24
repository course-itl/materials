# 1. Files and functions

[Contents](README.md) · [Previous: getting started](README.md) · [Next: bytes and blobs](02-blobs.md) · [Русская версия](../ru/01-files.md)

Our first useful operation is small enough to describe precisely: given a filename, return the number of bytes in that file. This is also the first operation a version-control tool needs before it can describe stored contents. We will separate the calculation from the code that prints and tests its result.

Work in the `04-git/` directory of your own homework repository, as described in [getting started](README.md). All relative filenames in this chapter are interpreted from that working directory. The file containing Python code does not automatically become the base directory for other file operations.

## Make predictable input

An editor can add a final newline or choose a different encoding. For a first size check, that makes a manually created sample less predictable than it looks. We will create the samples with a short script so that everyone starts with exactly the same bytes.

The `pathlib` module is part of Python's standard library. `from pathlib import Path` makes its `Path` name available in this source file; it does not install anything. A `Path` object represents a filesystem path. The `/` operator joins a directory path and a child name, so `root / "example.txt"` represents the file `example.txt` inside `root`. Here `/` joins paths rather than dividing numbers.

Create `make_examples.py` with this complete content.

<!-- file: make_examples.py -->
```python
from pathlib import Path

root = Path("sandbox")
root.mkdir(exist_ok=True)
(root / "example.txt").write_text("Привет!\n", encoding="utf-8")
(root / "empty.bin").write_bytes(b"")
(root / "binary.bin").write_bytes(bytes([0, 255, 10, 0]))
print("OK example files created in sandbox")
```

**This script creates or overwrites `sandbox/example.txt`, `sandbox/empty.bin`, and `sandbox/binary.bin`.** They are disposable exercise files. Run it once now. Running it again later deliberately resets those three samples; later chapters are supposed to change some of their contents.

```bash
python3 make_examples.py
```

You should see `OK example files created in sandbox`. `mkdir(exist_ok=True)` permits the directory to exist already. It does not make the three following writes non-destructive: each write replaces that file's contents.

The text sample contains the six Cyrillic letters in `Привет`, an exclamation mark, and a newline. We explicitly choose UTF-8 when writing it. The empty sample uses `b""`, an empty sequence of bytes. The binary sample uses `bytes([0, 255, 10, 0])`, which creates exactly four bytes with those numeric values. This is not a string containing the printed digits `0`, `255`, and `10`.

The square brackets form a list, similar in this use to a small `std::vector<int>`. Each number passed to `bytes` must be between 0 and 255. A zero byte is a real byte, and byte 255 is not valid UTF-8 text on its own. These are useful inputs because a version-control tool must preserve files even when they cannot be read as text.

## Define the calculation once

In C++, a function declaration gives a return type and parameter types. A basic Python function instead starts with `def`, followed by its name and parameter names. Python works out what operations are possible from the objects supplied at runtime. The absence of a declared type does not mean that every kind of value makes sense as a filename.

A colon introduces the function body. Its indented lines belong to the function; the first unindented line is outside it. Use four spaces per indentation level. Python does not use braces to mark the block, and indentation is not merely a formatting preference.

Create `file_size.py` with this complete content.

<!-- file: file_size.py -->
```python
from pathlib import Path


def file_size(filename):
    content = Path(filename).read_bytes()
    return len(content)


print(file_size("sandbox/example.txt"))
assert file_size("sandbox/example.txt") == 14
assert file_size("sandbox/empty.bin") == 0
assert file_size("sandbox/binary.bin") == 4
print("OK file sizes")
```

`Path(filename)` constructs a path from the supplied string. Calling `read_bytes()` opens that file, reads all its contents into a `bytes` object, and closes the file. We do not need a separate close call for this convenience method. It is appropriate for our small examples; reading a huge file all at once would require more memory.

`len(content)` returns the number of elements in the byte sequence. Each element is one byte, so this is a byte count, not a count of visible letters. `return` sends the integer back to the caller and ends that function call. Nothing in the function prints. That is intentional: other code can use a returned integer in a comparison or calculation without trying to recover it from terminal output.

In the bottom part of the file, `file_size("sandbox/example.txt")` calls the function, and the outer `print(...)` displays its result. The next calls do not print; their results become parts of assertions. Each call reads the file again. We have not created a cache or stored a permanent file size anywhere.

## Let the program check itself

An `assert` statement evaluates a condition. If the condition is true, execution continues. If it is false, Python raises `AssertionError` and normally stops the script with a traceback. Here the condition uses `==`, just as a C++ equality comparison does. A single `=` would mean assignment, not comparison.

Run the new script.

```bash
python3 file_size.py
```

With the initial fixtures, the complete output is:

```text
14
OK file sizes
```

The number 14 comes from twelve UTF-8 bytes for the six Cyrillic letters, one byte for `!`, and one for the newline. The last line is reached only if all three assertions pass. Empty and binary inputs are not special cases in `file_size`: reading bytes makes the same calculation work for all three.

Assertions are useful for experiments and tests. They are not a reliable way to reject invalid user input in a finished program, because Python can disable them with `-O`. We will use explicit exceptions for input validation later. For this track, run the checks without that optimization flag.

If an assertion fails now, first check that you ran the fixture script in the same directory. Then check that the expected files have not been edited. Resetting the three disposable samples with `python3 make_examples.py` is reasonable at this checkpoint. After the index chapter, however, different sample contents will be part of the experiment rather than evidence that something is wrong.

## Read one deliberate failure

A nonexistent file should not have size zero. Zero is the valid size of an empty file; returning it for a missing file would hide the difference. `read_bytes()` instead raises an exception.

Run this one-off command without changing either source file. The chosen name should not exist in your sandbox.

```bash
python3 -c 'from pathlib import Path; Path("sandbox/not_created_for_this_test.txt").read_bytes()'
```

The command is expected to fail. The end of the traceback will look like this, although the internal file paths and line numbers vary between Python versions:

```text
FileNotFoundError: [Errno 2] No such file or directory: 'sandbox/not_created_for_this_test.txt'
```

The traceback is a chain of calls that led to the error. Start with its final line to identify the exception and the problematic path, then look upward for your code. You do not need to catch this exception yet. Seeing an error rather than a plausible but false size is the behavior we want.

This command does not create the missing file, and it does not alter the working scripts. Rerun `python3 file_size.py` to confirm that an unrelated failed read has not changed the successful case.

You now have a function with a clear input and output, sample files with exact byte contents, and mechanical checks. In the next chapter, those bytes become the payload of a stored object.

[Contents](README.md) · [Previous: getting started](README.md) · [Next: bytes and blobs](02-blobs.md) · [Русская версия](../ru/01-files.md)
