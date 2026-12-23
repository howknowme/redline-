---
name: game-input-system
description: Ввод REDLINE - карты действий, переназначение, конфликты, мёртвые зоны, контексты. Применять при работе с Input или добавлении управления.
---

# Game Input System

## Источник истины
`Input/Model/ActionCatalog.cs`: действия, карты и привязки по умолчанию. `InputActionAsset` собирается из него в `InputAssetFactory`.

## Правила
1. Игровой код читает `IInputProvider`, не `Keyboard.current`.
2. Контексты: `Gameplay` и `UI` взаимоисключающие, `Global` активен всегда.
3. Переназначение: действие отключить, Esc отменяет, дубликат в той же карте → диалог «Заменить / Отмена». Привязка Паузы не остаётся пустой.
4. Сохраняются только отличия от умолчаний (`BindingOverrideMap`, ключ - id действия). `SaveBindingOverridesAsJson` не подходит: GUID привязок создаются при каждом запуске.
5. Оси: deadzone → нормализация → linearity → sensitivity → clamp (`AxisProcessor`). Повторно процессорами Input System не обрабатывать.
6. Руль, педали, ручник и H-КПП идут отдельно от карт действий: `input-device-engineer`.
7. Отключение активного геймпада во время заезда ставит паузу.

## Проверки
- Тесты `AxisProcessor`, `BindingConflictDetector`, `ActionCatalog` (нет конфликтов по умолчанию).
- Каждое действие имеет ключи локализации.
