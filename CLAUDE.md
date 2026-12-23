# REDLINE — DRIFT CULTURE

Гоночная игра, Unity 6 LTS (URP), C#. **Только Windows 10/11 x64.** Общение на русском, код и идентификаторы на английском.

## Старт сессии
1. `Documentation/NEXT_TASK.md` — что делать дальше.
2. Только файлы задачи. Весь проект не перечитывать.

## Запреты
- Мобильные платформы, сенсорный ввод, WebGL, HTML/JS-предпросмотр.
- Физика, 3D-модели и трасса — отдельный этап на ПК. До него только контракты.
- Выдавать данные из `Tests/PreviewData` за игровые. Писать, что проект собран в Unity, если Editor не запускался.
- Дополнительные агенты, force push, секреты в репозитории.

## Карта
| Путь | Что |
|---|---|
| `START_REDLINE.ps1` | Проверка ПК и проекта, запуск Unity. Подробно: `Documentation/LOCAL_HANDOFF.md` |
| `Game/Assets/REDLINE/{Data,Contracts,Core,Settings,SaveSystem,Scoring,Garage,Localization,Input/Model,Replay,Progress,Audio/Model}` | Чистый C#, без UnityEngine |
| `Game/Assets/REDLINE/{UI,Input,Audio,App}` | Код Unity. `App/AppRoot.cs` — composition root |
| `Game/Assets/REDLINE/Editor` | `REDLINE > Setup Project`, `REDLINE > Validate Project` |
| `Tools/DotNet` | Тесты логики без Unity |
| `Tools/HeadlessPreview` | Сборка UI на заглушках движка, PNG для сверки с референсом |
| `References/` | `REDLINE.png`, `DESIGN.md` |

## Команды
```
dotnet test Tools/DotNet/Redline.sln
dotnet run --project Tools/HeadlessPreview -- out
```

## Скиллы (`.claude/skills`)
Загружать только нужное для задачи, обычно 1–2.

| Задача | Скилл |
|---|---|
| Модуль, asmdef, контракт | `unity-architecture` |
| Любой C# | `senior-csharp` |
| Экран меню | `premium-racing-ui`, `design-system` |
| HUD | `automotive-hud` |
| Анимация | `ui-motion-design` |
| Готовый экран: доводка, уведомления, загрузка | `racing-ui-polish` |
| Руль, педали, ручник, КПП | `input-device-engineer` |
| Повторы, призрак | `replay-system-engineer` |
| Звук | `game-audio-architecture` |
| Сохранения / ввод / язык | `game-save-system` / `game-input-system` / `game-localization` |
| Тесты / ошибка | `game-testing` / `autonomous-debugging` |
| Unity Editor на ПК | `unity-integration-testing` |
| Перед коммитом / конец этапа | `automated-code-review` / `project-handoff` |
| Кадр, GC, Canvas | `performance-engineering` |
| Сверка с макетом | `visual-quality-review` |
| Справка по общим правилам UX (контраст, фокус, типографика) | `ui-ux-pro-max`. Только справочник: `References/DESIGN.md` и скиллы проекта важнее, его палитры, стили и веб-советы не применять |
| Коммит, push, CI | `github-workflow` |
| Длинная сессия | `token-efficiency` |

## Готово, когда
Тесты проходят, строки есть в `ru.json` и `en.json`, `PROGRESS.md` и `NEXT_TASK.md` обновлены, результат отмечен PASS / FAIL / NOT TESTED / BLOCKED.
