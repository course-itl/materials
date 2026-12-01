В прошлых частях мы реализовали некоторую функциональность гита, но по факту мы все еще не можем ей нормально пользоваться. Пути до файлов и директории у нас лежат прямо в коде, и, если мы, например, захотим выполнить `add` для другого файла, нам сначала придется открыть код, найти нужное место, поправить путь до файла, сохранить и запустить. Такой способ работы с программой сложно назвать удобным.

Мы с вами делаем консольное приложение, и на практике консольные приложения часто имеют параметры. Например, рассмотрим команду `git add example.txt`. В ней `git` это название программы, а `add` и `example.txt` - параметры. Давайте добавим поддержку параметров и для нашей программы.

Начнем с простого. В Python параметры лежат в списке `sys.argv`. В примере выше этот массив был бы равен `sys.argv = ['git', 'add', 'example.txt']`. Обратите внимание, `sys.argv[0]` содержит само название программы, а дальше идут параметры.

Попробуем добавить поддержку параметров нашему скрипту:

**`run_mygit.py`**
```python
from pathlib import Path
import sys

import commands


def main():
    if sys.argv[1] == 'add':
        commands.add(Path("."), sys.argv[2:])
    else:
        print(f"Command {sys.argv[1]} isn't supported.")


if __name__ == "__main__":
    main()
```

Ничего сложного, но отдельно обратите внимание на `sys.argv[2:]`. Напомню, что `add` должен поддерживать одновременное добавление нескольких файлов в индекс, а наша функция `add` принимала список в качестве второго аргумента. Выражение `sys.argv[2:]` берет срез - создает список из всех элементов списка `sys.argv` с индексами со 2-го по последний.

Думаю, вы быстро догадались, как можно расширить эту реализацию до всего набора комманд гита. Однако, на практике такой способ оказывается не очень удобен и на это можно выписать несколько причин:
1. Сложно понять, какой смысл у каждого параметра.
2. Неудобно поддерживать документацию.
3. С ростом количества параметров проблемы выше становятся критичными.

Поэтому люди написали обертку для работы с `sys.argv`, которая обрабатывает параметры командной строки. Это модуль `argparse`. Она позволяет держать имя параметра, его человеческое описание в одном месте и сама парсит `sys.argv`.

С помощью него код выше можно переписать так:

**`run_mygit.py`**
```python
from pathlib import Path
import sys
import argparse

import commands


def main():
    parser = argparse.ArgumentParser(prog="mygit", description="Yet another git implementation.")
    parser.add_argument("cmd", help="subcommand")
    parser.add_argument("files", nargs="+", help="files")
    args = parser.parse_args()
    if args.cmd == 'add':
        commands.add(Path("."), args.files)
    else:
        print(f"Command {args.cmd} isn't supported.")


if __name__ == "__main__":
    main()
```

В реализации выше невозможно сделать так, чтобы разные подкомманды имели разный набор параметров. Для решения этой проблемы у модуля `argparse` есть нативная поддержка подкомманд. Также этот модуль сам добавит обработку неподдерживаемых подкомманд. Давайте перепишем код через поддержку подкомманд:

**`run_mygit.py`**
```python
from pathlib import Path
import sys
import argparse

import commands


def main():
    parser = argparse.ArgumentParser(prog="mygit", description="Yet another git implementation.")

    subparsers = parser.add_subparsers(dest="cmd", required=True)

    add_parser = subparsers.add_parser("add", help="stage file contents")
    add_parser.add_argument("files", nargs="+", help="plain filenames to stage")

    args = parser.parse_args()

    if args.cmd == 'add':
        commands.add(args.repo, args.files)


if __name__ == "__main__":
    main()
```

Теперь мы можем пользоваться нашей программой вот так:

```bash
python3 run_mygit.py add example.txt
```

Кроме того, `argparse` дополнительно добавляет параметр `--help`, который можно найти в любой консольной программе:

```bash
python3 run_mygit.py --help
```

Чтобы все стало совсем красиво, давайте добавим поддержку другого корня репозитория, отличного от `.`:

**`run_mygit.py`**
```python
from pathlib import Path
import sys
import argparse

import commands


def main():
    parser = argparse.ArgumentParser(prog="mygit", description="Yet another git implementation.")
    parser.add_argument(
        "--repo",
        type=Path,
        default=Path("."),
        help="repository directory (default: current directory)",
    )

    subparsers = parser.add_subparsers(dest="cmd", required=True)

    add_parser = subparsers.add_parser("add", help="stage file contents")
    add_parser.add_argument("files", nargs="+", help="plain filenames to stage")

    args = parser.parse_args()

    if args.cmd == 'add':
        commands.add(args.repo, args.files)


if __name__ == "__main__":
    main()
```
