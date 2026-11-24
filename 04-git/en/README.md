# Python by building a small piece of Git

[Language selection](../README.md) · [Русская версия](../ru/README.md)

You already use Git to record your work. In this track you will build a much smaller program that makes one part of Git visible. It will read a file as bytes, store those bytes under a content-based identifier, and remember which version of each file you have staged. Along the way, a short Python script will grow into a package with a command-line interface and an automatic checker.

The program is called `mygit`. It is a learning example, not a replacement for Git. It will not create commits, walk history, or check out files. Its last required command will be `python3 -m mygit --repo sandbox add example.txt`. Your normal Git repository will continue to hold the source code; `mygit` will keep its experimental data separately in `.mygit` directories.

## Before you start

The explanations assume that you know C++ functions, variables, loops, and basic containers, and that you can work in a terminal. You do not need previous experience designing Python packages. If Python syntax still feels unfamiliar, keep the [Python guide for C++ programmers](../../02-shell/python/python-for-cpp.md) and the [earlier Python reading](../../02-shell/reading/04-python.md) nearby. For branches and pull requests, return to the [Git assignment](../../03-git/README.md).

Use Python 3.9 or newer and a recent Git version that supports `git init --object-format=sha1`. No third-party Python packages are needed. Run this track on Linux, macOS, WSL, or the course Linux server, not native Windows. The fixtures assume LF newlines when writing text, and the final checker creates symbolic links. On a Windows computer, use Python and Git inside WSL or connect to the course server for all the exercises.

Check which tools your shell will run.

```bash
python3 --version
git --version
```

Read these handouts wherever you normally read the course materials, but write your own files in your own homework repository. In particular, `/opt/course/materials` is the shared, read-only copy of the public materials, not your workspace. The `en/` and `ru/` directories contain explanations, not destinations for your Python code.

## Prepare your workspace

From the root of your own homework repository, create a working branch and enter the new assignment directory.

```bash
git switch -c 04-git
mkdir -p 04-git
cd 04-git
```

If the branch already exists, use `git switch 04-git` instead of trying to create it again. If you are already inside your own `04-git/`, do not create another nested directory with the same name. Unless a command explicitly says otherwise, every shell command in this track runs from this student `04-git/` directory.

Create a `.gitignore` inside this directory with the following entries. If it already contains useful rules, add these lines rather than replacing its contents. Leave the homework repository's root `.gitignore` alone.

```gitignore
.mygit/
__pycache__/
*.py[cod]
sandbox/
```

The distinction matters. Your Python source is work that real Git should track. Object files, generated examples, Python bytecode, and experimental indexes are disposable data that should not enter your pull request. A `.mygit` directory is not a `.git` directory; our code never opens or changes real Git's metadata.

The first chapter creates `sandbox/` and a few known sample files. Treat it as disposable. Some later experiments deliberately replace these samples. Do not put personal files or the only copy of an assignment inside it.

## Work through the checkpoints

The order is deliberate. Each chapter introduces an idea that the next version needs, then gives complete files and commands that let you observe it working.

1. [Files and functions](01-files.md). Read bytes from disk, return a value, and check it with `assert`.
2. [Bytes and blobs](02-blobs.md). Encode text, construct a Git-compatible blob, and compare its identifier with real Git.
3. [The staging index](03-index.md). Save a dictionary as JSON and distinguish current file contents from a staged snapshot.
4. [Modules and imports](04-modules.md). Separate reusable definitions from an experiment that runs immediately.
5. [A package called mygit](05-packages.md). Move the modules into a package and run it with `python3 -m mygit`.
6. [The command line](06-cli.md). Parse a repository location, a subcommand, and filenames without mixing parsing with storage logic.
7. [Check the whole program](07-self-check.md). Run isolated mechanical checks, fix failures, and prepare the code for review.

[Classes as a convenience](08-classes.md) is an optional appendix after the required checker passes. It wraps the same functions in an object; it does not unlock another required command or replace the functional version.

Do not jump straight to the final listing. For example, if you have not seen why editing a working file leaves its staged identifier unchanged, the index will look like an unnecessary dictionary. The small experiments provide the reason for the design.

## How to use a chapter

Read the explanation before typing or copying the listing. When a heading says to create or replace a file, the following Python block is the whole file. There are no omitted functions to guess. A later chapter may replace a file, but it will tell you when and why.

Run the supplied command after each checkpoint. A printed `OK` means that execution reached that point after its assertions. A traceback or a failed assertion is feedback to investigate, not output to collect for a report. Use ordinary `python3`, without `-O`, because optimization can disable assertions.

A useful debugging rhythm is to read the last line of an error first, find the named file and line, and compare that part of your code with the explanation. Then rerun the smallest example that exposes the problem. You do not need to restart the whole track whenever a command fails.

The first chapters keep standalone demonstration scripts such as `blob_demo.py`. Later chapters introduce reusable modules instead of importing those scripts. The old scripts may remain as checkpoints, but the final program must not depend on them. Their experiments can overwrite sample data when run, so use the chapter's instructions rather than running every old script after every edit.

## What you will have at the end

The required reusable program has this layout inside your own homework `04-git/`.

```text
04-git/
    .gitignore
    check.py
    mygit/
        __init__.py
        __main__.py
        objects.py
        index.py
        commands.py
    sandbox/
```

The diagram leaves out the optional earlier demonstration scripts. It also leaves out generated data under `sandbox/.mygit/`, which is ignored. If you complete the optional appendix, `mygit/repository.py` will be one additional source file.

The required result is working code and a passing local checker. Submit the source on branch `04-git` through the existing homework pull-request and review workflow. Do not submit a report, screenshots, pasted terminal output, or written answers to comprehension questions. The tests exercise the behavior directly. This track supplies a local checker; it does not rely on a special week-four server command or promise automatic PR grading.

Start with [Files and functions](01-files.md).

[Language selection](../README.md) · [Next: files and functions](01-files.md) · [Русская версия](../ru/README.md)
