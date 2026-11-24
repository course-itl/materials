# 04 — Git своими руками / Build your own Git

**[Читать по-русски](ru/README.md) · [Read in English](en/README.md)**

## По-русски

На прошлой неделе вы управляли готовым Git: сохраняли изменения, заводили ветки и разбирались с историей. Теперь попробуем написать небольшой кусок этой системы сами. Начнём с чтения файла на Python, научимся сохранять его содержимое по хешу, а затем соберём индекс, который помнит выбранную версию каждого файла. По дороге один скрипт превратится в пакет с командной строкой.

Это первая часть проекта, а не готовая замена Git. В конце будет работать `add`: программа сохранит содержимое файлов и запишет, какие версии подготовлены к будущему снимку. Коммиты, деревья каталогов, история и восстановление файлов остаются на следующий этап. Для своих данных программа использует `.mygit`; настоящий `.git` вашего репозитория она не меняет.

[Русская дорожка](ru/README.md) рассчитана на самостоятельную работу. Все примеры запускаются на стандартной библиотеке Python, а результат проверяется программой из последней обязательной главы. Пишите код в каталоге `04-git` своего домашнего репозитория, не в копии учебных материалов. Отчёт или скриншоты не нужны.

## In English

[Start the English track](en/README.md) to build a small, inspectable piece of Git using Python. You will follow bytes from a working file into compressed object storage, record a staged snapshot in a JSON index, and turn those operations into an importable package with a command-line interface. Each chapter supplies a runnable checkpoint before introducing the next concept.

The finished milestone supports `add`, not a complete version-control workflow. There is no `init`, `commit`, `log`, or `checkout` implementation yet. Blob contents use Git's SHA-1 object format, but the teaching index is not compatible with Git's binary index. Your program writes to `.mygit`, separately from the real `.git` that tracks your homework.

Both tracks cover the same program and mechanical checks. Choose either language and put your source in `04-git` inside your own homework repository. The Russian chapters are independently written rather than sentence-by-sentence translations. Classes are optional; the functional version is enough to finish this stage.

## Ранее / Before this

If you need a reminder of the tools used here, the existing [Git cheatsheet](../03-git/README.md), [Python guide for C++ programmers](../02-shell/python/python-for-cpp.md), and [Python reading chapter](../02-shell/reading/04-python.md) are available in Russian. The English track explains the Python concepts needed for this project without requiring those readings.
