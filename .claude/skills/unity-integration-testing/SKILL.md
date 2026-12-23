---
name: unity-integration-testing
description: Проверка REDLINE в настоящем Unity Editor - setup, валидация, EditMode, PlayMode, сборка. Применять на ПК при первом запуске и после подключения новой системы.
---

# Unity Integration Testing

Нужен Unity Editor с лицензией. Без него результат - `BLOCKED`.

1. `REDLINE > Setup Project` два раза: второй раз ничего не создаёт.
2. `REDLINE > Validate Project` → `Validation PASS`.
3. Закрыть Unity: `START_REDLINE.ps1 -NoOpen -RunUnityTests`. Журналы и XML - `Game/Logs`.
4. Упавший тест: читать первую ошибку в `Game/Logs/*.log`, дальше `autonomous-debugging`.
5. Play в `REDLINE_Main` (игровые данные) и `REDLINE_UIPreview` (тестовые).

## PlayMode-тест
- Свой каталог сохранения: `AppRoot.SaveFolderOverride`, удалить в `TearDown`.
- Ждать кадры или условие, а не секунды. Вернуть `Time.timeScale`.
- Новая система подключается через `RuntimeSystems` тестовой реализацией контракта.

## После физики
Старт → 5 с → пауза (скорость не меняется) → продолжение → финиш → рекорд и повтор на диске → повторный заезд с призраком.
