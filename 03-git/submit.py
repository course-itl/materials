#!/usr/bin/env python3
"""Упаковать тренажёр вместе с локальной историей для сдачи через hw-репозиторий."""

import argparse
import gzip
import io
import os
from pathlib import Path
import stat
import sys
import tarfile
import tempfile
import unicodedata


REPOSITORIES = ("staging", "conflict", "messy", "undo", "bisect", "undo-origin.git")
MAX_BYTES = 128 * 1024 * 1024
MAX_FILE_BYTES = 64 * 1024 * 1024
MAX_ARCHIVE_BYTES = 40 * 1024 * 1024
MAX_ENTRIES = 10000


def safe_config(bare):
    return ("[core]\n\trepositoryformatversion = 0\n"
            f"\tbare = {'true' if bare else 'false'}\n"
            "\tfilemode = false\n\tautocrlf = false\n"
            "\tlogallrefupdates = true\n\thooksPath = /dev/null\n").encode()


def collect(root):
    """Читаем файлы напрямую: clone/bundle потеряли бы reflog и объекты stash."""
    entries = []
    total = 0
    for name in REPOSITORIES:
        repo = root / name
        bare = name == "undo-origin.git"
        git_dir = repo if bare else repo / ".git"
        if repo.is_symlink() or git_dir.is_symlink() or not git_dir.is_dir():
            raise ValueError(f"нет обычного репозитория {git_dir}; укажите корень git-practice через --root")
        if not (git_dir / "HEAD").is_file() or not (git_dir / "objects").is_dir():
            raise ValueError(f"неполный репозиторий {git_dir}")
        for relative in ("commondir", "gitdir", "worktrees", "modules",
                         "objects/info/alternates", "objects/info/http-alternates",
                         "info/grafts", "refs/replace", "shallow"):
            if (git_dir / relative).exists():
                raise ValueError(f"{git_dir / relative}: нужна полная самостоятельная копия тренажёра")

        for directory, dirs, files in os.walk(repo, followlinks=False):
            directory = Path(directory)
            if directory == git_dir:
                # В конфиге могут быть личные URL и пути; хуки для проверки не нужны.
                dirs[:] = [d for d in dirs if d != "hooks"]
                files = [f for f in files if f not in ("config", "config.worktree")]
                config_path = directory.relative_to(root).as_posix() + "/config"
                config = safe_config(bare)
                entries.append((config_path, None, config, 0o644))
                total += len(config)
            for path in [directory] + [directory / d for d in dirs] + [directory / f for f in files]:
                if path.is_symlink():
                    raise ValueError(f"символическая ссылка {path}: в архив входят только обычные файлы и каталоги")
            entries.append((directory.relative_to(root).as_posix(), None, None, 0o755))
            for filename in sorted(files):
                path = directory / filename
                info = path.stat()
                if not stat.S_ISREG(info.st_mode):
                    raise ValueError(f"необычный файл {path}: уберите его из тренажёра")
                if info.st_size > MAX_FILE_BYTES:
                    raise ValueError(f"файл {path} больше 64 MiB; уберите его из тренажёра")
                total += info.st_size
                if total > MAX_BYTES:
                    raise ValueError("тренажёр больше 128 MiB; уберите большие посторонние файлы")
                mode = 0o755 if info.st_mode & 0o111 else 0o644
                entries.append((path.relative_to(root).as_posix(), path, None, mode))
            if len(entries) + 1 > MAX_ENTRIES:
                raise ValueError("в тренажёре больше 10000 файлов и каталогов; уберите посторонние файлы")
            dirs.sort()

    if total > MAX_BYTES:
        raise ValueError("тренажёр больше 128 MiB; уберите большие посторонние файлы")
    for name, _, _, _ in entries:
        archive_name = "git-practice/" + name
        if ("\\" in name or len(archive_name.encode("utf-8")) > 1024
                or any(unicodedata.category(c).startswith("C") for c in name)):
            raise ValueError(f"неподдерживаемое имя файла: {name!r}")
    return sorted(entries)


def package(root, output):
    root = root.expanduser().resolve(strict=True)
    output = output.expanduser().absolute()
    if not output.name.endswith(".tar.gz"):
        raise ValueError("имя архива должно заканчиваться на .tar.gz")
    if output.is_symlink():
        raise ValueError("путь архива не должен быть символической ссылкой")
    if output.resolve().is_relative_to(root):
        raise ValueError("сохраняйте архив вне git-practice, в каталоге 03-git вашего hw-репозитория")
    entries = collect(root)
    output.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile(dir=output.parent, prefix=".submission-", delete=False) as stream:
            temporary = Path(stream.name)
            # Нулевые даты и одинаковый порядок дают одинаковый архив при повторной сдаче.
            with gzip.GzipFile(filename="", fileobj=stream, mode="wb", mtime=0) as compressed:
                with tarfile.open(fileobj=compressed, mode="w", format=tarfile.PAX_FORMAT) as archive:
                    top = tarfile.TarInfo("git-practice")
                    top.type = tarfile.DIRTYPE
                    top.mode = 0o755
                    archive.addfile(top)
                    for name, source, data, mode in entries:
                        member = tarfile.TarInfo("git-practice/" + name)
                        member.mode = mode
                        if source is None and data is None:
                            member.type = tarfile.DIRTYPE
                            archive.addfile(member)
                        elif data is not None:
                            member.size = len(data)
                            archive.addfile(member, io.BytesIO(data))
                        else:
                            with source.open("rb") as content:
                                member.size = os.fstat(content.fileno()).st_size
                                archive.addfile(member, content)
            if stream.tell() > MAX_ARCHIVE_BYTES:
                raise ValueError("архив больше 40 MiB; уберите большие посторонние файлы из тренажёра")
        os.replace(temporary, output)
        temporary = None
    finally:
        if temporary is not None:
            temporary.unlink(missing_ok=True)
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path, help="путь к 03-git/submission.tar.gz в вашем hw-репозитории")
    parser.add_argument("--root", type=Path, default=Path.home() / "git-practice", help="каталог тренажёра (по умолчанию ~/git-practice)")
    args = parser.parse_args()
    if sys.version_info < (3, 9):
        parser.error("Нужен Python 3.9 или новее")
    try:
        output = package(args.root, args.output)
    except (OSError, ValueError, tarfile.TarError) as error:
        print(f"FAIL {error}", file=sys.stderr)
        return 2
    print(f"OK   Архив сохранён: {output}")
    print("INFO Добавьте архив в main своего приватного hw-репозитория: git add, git commit, git push.")
    print("INFO После изменений в тренажёре создайте архив заново и закоммитьте новую версию.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
