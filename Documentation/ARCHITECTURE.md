# Архитектура

## Слои
```
Data → Contracts → Core → Localization, Settings, Scoring, Garage, SaveSystem, Input/Model   (чистый C#)
                          ↓
                   Input, Audio, UI                                                          (Unity)
                          ↓
                         App  ← Tests/PreviewData (только редактор)
                          ↓
                        Editor
```
Нижние слои используют верхние, но не наоборот. Границы проверяет `ArchitectureTests`.

- Чистые сборки имеют `noEngineReferences` и зеркало в `Tools/DotNet/src`. Одни и те же EditMode-тесты идут через `dotnet test` и Unity Test Runner.
- `Tests/PreviewData` компилируется только в редакторе или с `REDLINE_PREVIEW`. `Validate Project` проверяет, что она не попала в игровую сцену и сборку.

## Запуск
`App/AppRoot.cs` - единственное место, где создаются сервисы. Порядок: сохранение → настройки → язык → звук → графика → гараж → очки → ввод → экраны → главное меню.

## Точки подключения
`RuntimeSystems` хранит контракты будущих систем. До регистрации на их месте `MissingSystem` с `IsAvailable == false`: HUD скрывает приборы, настройки показывают «не подключено», заезд не начинается. Подробно: `INTEGRATION.md`.

## Состояния
`Boot → MainMenu → Garage | Settings | Race`, `Race → Paused | PhotoMode | Results`. Переходы разрешает `GameStateMachine`, выполняет `GameFlow`. В паузе `Time.timeScale = 0`, анимации интерфейса идут по unscaled time.

## Очки
`DriftScoringService` считает фиксированным внутренним шагом, поэтому счёт не зависит от FPS. Коэффициенты в `ScoringConfig`. Кружение на месте ограничено: без нового прогресса по трассе начисление затухает.

## Сохранения
`%USERPROFILE%\AppData\LocalLow\<company>\<product>\Save\save.json`. Запись: `save.tmp` → замена → прежний файл в `save.bak`. Контрольная сумма выявляет повреждение, тогда берётся backup, а испорченный файл остаётся с суффиксом `.corrupt`. Новый формат: увеличить `SaveDocument.CurrentVersion` и добавить `ISaveMigration` в `AppRoot.CreateSaveService`.

## Решения
- Анимации интерфейса лежат в `Core/Motion`, а не в `UI/Animations`: так их проверяют тесты без Unity. Значки (галочка, стрелка) рисуются кодом, поэтому `UI/Icons` пока пуста.
- uGUI + TextMesh Pro, а не UI Toolkit: скошенные плашки, дуги и линии строятся своими `Graphic` без текстур и чётки в 4K.
- Ввод создаётся кодом из `ActionCatalog`, поэтому список действий, конфликты и подписи берутся из одного места.
- Локализация своя (JSON), чтобы проверять её без Unity. Файлы: `Localization/Tables/{ru,en}.json`.
