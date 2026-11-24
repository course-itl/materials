В прошлой главе наш код достаточно сильно разросся: теперь в нем есть и функции работы с блобами, и функции работы с индексом.

Если продолжать писать весь код в одном файле, то он быстро станет не читаемым: сначала вы перестанете в нем ориентироваться, а с некоторого момента даже ИИ агент начнет в нем спотыкаться. Поэтому код распределяют по нескольким файлам. В Python это называется модулями.

Функции модуля можно использоваться внутри другого. Для этого есть инструкция `import`. Давайте создаим такой файл:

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

Сюда мы положили только функции работы с блобами. Теперь эти функции можно использовать в любом другом файле, если написать в начале этого другого файла такую строчку:

```
import objects
```

Таким образом мы подключили все функции файла `objects.py`. После этой строчки нам станут доступны эти функции через выражение вида `objects.store_blob`. Также есть альтернативный способ: можно подключить только отдельно выбранную функцию следующим образом:

```
import objects.store_blob
```

А если не хочется каждый раз писать `objects`, то можно так:
```
from objects import store_blob
```

Обратите внимание, мы таким же образом подключали `Path` в файле `objects.py`

Файлы должны разделяться по смыслу, который несут функции внутри него. `objects.py` содержит функции работы с объектами(пока что только блобами). Давайте создадим еще один файл, который соберет в себе функции для работы с индексом.

<!-- file: index.py -->
```python
import json
from pathlib import Path


def read_index(repo_root):
    root = Path(repo_root)
    path = root / ".mygit" / "index.json"
    if not path.exists():
        return {}
    entries = json.loads(path.read_text(encoding="utf-8"))
    return entries


def write_index(repo_root, entries):
    root = Path(repo_root)
    path = root / ".mygit" / "index.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    text = json.dumps(entries, indent=2, sort_keys=True, ensure_ascii=False)
    path.write_text(text + "\n", encoding="utf-8")


```

А функцию `add` положим в файл `commands.py`. Он будет импортировать модули `objects` и `index`.

<!-- file: commands.py -->
```python
import objects
import index


def add(repo_root, filenames):
    for filename in filenames:
        source_path(repo_root, filename)
    entries = read_index(repo_root)
    for filename in filenames:
        object_id = store_blob(repo_root, filename)
        entries[filename] = object_id
    write_index(repo_root, entries)
    return entries
```

Во время импорта все верхнеуровневые строки вашего модуля исполняются. Функции только объявляются, код внутри них не исполняется(он уже не является верхнеуровневым). Поэтому обычно принято верхнеуровневый код вообще не писать и использовать функцию `main`. Создадим слеудющий файл, который будет собирать в себе все команды нашего гита, прямо как настоящий гит: вы исполняете одну программу `git`, а внутри него уже есть подкоманды. Для нас этой программой будет скрипт `my_git.py`:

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

Здесь мы положили весь осмысленный код в функцию `main`. Обратите внимание на `if __name__ == "__main__":`. Если запускать файл `my_git.py` отдельно, то встроенная переменная будет равна `__main__`. Если же мы будем импортировать этот файл как модуль, то ее значение будет другим.

Это позволяет избежать ошибок, когда вы захотели переиспользовать функцию из скрипта, но одновременно получили неожиданное дополнительное поведение.

Попробуйте запустить скрипт `my_git.py`:

```bash
python3 run_mygit.py
```

