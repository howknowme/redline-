---
name: github-workflow
description: Работа с Git и GitHub в REDLINE - ветки, коммиты, gitignore, CI. Применять перед коммитом, push или изменением workflow.
---

# GitHub Workflow

- Ветки: `feature/<topic>`, `fix/<topic>`. В `main` напрямую не писать. Force push запрещён.
- Коммит = один завершённый шаг, проект в нём собирается. Формат: `feat(ui): ...`, `fix(save): ...`, `test`, `docs`, `chore`.
- Перед коммитом: `git status`, `git diff --stat`. Нет `Library/`, `Temp/`, `bin/`, `obj/`, ключей, сохранений.
- `.meta` коммитить вместе с ассетом. После первого открытия в Unity закоммитить все созданные `.meta`.
- Крупные бинарники (`.fbx`, `.psd`, `.wav`) - включить Git LFS до первого добавления.
- Pull request и публикация - только по просьбе владельца.
- CI: `.github/workflows/logic-tests.yml` проверяет логику. Сборка Unity требует лицензии и пока не настроена.
