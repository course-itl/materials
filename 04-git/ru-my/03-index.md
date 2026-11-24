Ранее мы научились хранить содержимое объектов. Но мы не разобрали, как хранить отображения из названий файлов в их содержимое. В частности, ниже мы разеберем, как можно реализовать команду `add`, которая добавляет файл в индекс.

Напомню, что в гите файлы сначала попадают в индекс и только затем коммитятся. В индекс попадает конкретная текущая версия файла. Это значит, что даже если файл поменяется после `add`, в индексе он останется таким же и коммит будет содержать его прошлую версию до этих последних изменеий. По сути своей индекс и является снимком состояния системы. Этакий предкоммит, который еще можно редактировать.

Для реализации индекса нам пригодится структура данных, которая в Python называется dict, а в С++ unordered_map.

dict так же, как и unordered_map в C++, добавляет/заменяет элемент во время присваивания через `=`, для получения элемента так же используются `[]`. Пару примеров:

Так выглядит добавление файла в индекс(или же замена старой версии файла на новую):
```
index[filename] = object_id

```

Нам так же нужно уметь просматривать содержимое dict'а. Сделать это можно так:
```
for filename, object_id in index.items():
```

Но у такой реализации индекса есть один серьезный недостаток: он живет только во время работы программы. Хорошо было бы сохранять этот индекс в виде файла на диске. К счастью, есть такой распространенный формат текстовых данных: json. Он почти в точности повторяет интерфейс dict в Python.

Это обычный текстовый формат и выглядит он так:

```
{
    "name": "John",
    "surname": "Johnson",
    "children": ["Bob", "Alice"],
    "documents": {
        "id": 1234,
        "insurance": 765
    },
    "balance": 123456.7
}
```

На первом уровне это всегда словарь(еще одно название для dict). Ключи всегда строки, а значениями могут быть строки, числа(целые и нецелые), bool, списки и словари. Списки и словари могут произвольным образом вкладываться друг в друга. Ограничений по типам данных элементов списка и словаря нет.

Хранятся такие данные как правило в файлах с расширение `.json`. Мы будем хранить наш индекс в файле `./.mygit/index.json`

В Python можно удобно получить json строку из словаря методом `json.dumps`, а для обратной операции есть `json.loads`. Обее функции берут свое имея из выражений dump string и load string. Имея строку, ее лекго можно записать и прочтать с помощью `Path.write_text` и `Path.read_text`.

Мы в частности будем передавать в `json.dumps` параметры `indent=2`, чтобы в получившейся json строке табы были по 2 пробела, а также `ensure_ascii=False`, чтобы файл был читаем для человека.

Последний момент, который нужно отметить заранее. Мы не будем хранить индекс в памяти в dict. Мы будем его читать из файла, менять и сразу обратно записывать.

Давайте допишем три функции к нашему коду с прошлой главы:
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


def add(repo_root, filenames):
    for filename in filenames:
        source_path(repo_root, filename)
    entries = read_index(repo_root)
    for filename in filenames:
        object_id = store_blob(repo_root, filename)
        entries[filename] = object_id
    write_index(repo_root, entries)
    return entries


root = Path(".")

# создадим пару файлов для примера
(root / "example.txt").write_bytes(b"A\n")
(root / "other.txt").write_bytes(b"other\n")

# проверим функцию add
first = add(root, ["example.txt", "other.txt"])
first_id = first["example.txt"]

# отредактируем файл и снова проверим
(root / "example.txt").write_bytes(b"B\n")
second = add(root, ["example.txt"])

# прошлая версия, кстати, никуда не делась
old_path = root / ".mygit" / "objects" / first_id[:2] / first_id[2:]
print(zlib.decompress(old_path.read_bytes()) == b"blob 2\0A\n")
```

Полезным упражнением будет поиграться с этим кодом. Попробуйте оставить только первый вызов `add` и посмотреть глазами на содержимое файла с индексом. Посмотрите, что будет после второго изменения. Понатыкайте принтов и посмотрите, какие значения содержат переменные.
