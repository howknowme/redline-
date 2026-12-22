---
name: unity-architecture
description: Модульная архитектура REDLINE - границы asmdef, зависимости, composition root. Применять при добавлении модуля, контракта, asmdef или связи между системами.
---

# Unity Architecture

## Правила
1. Логика без `UnityEngine` живёт в сборках с `"noEngineReferences": true` (Data, Contracts, Core, Settings, SaveSystem, Scoring, Garage, Localization, Input.Model). Они тестируются через `dotnet test`.
2. Направление зависимостей: `Data ← Contracts ← Core/Settings/... ← UI, Input, Audio ← App`. Обратные ссылки запрещены.
3. Сборка объектов - только в `App/AppRoot.cs`. Никаких статических `Instance`, `FindObjectOfType` в рантайме, `Resources.Load`.
4. Внешние системы (физика, камера, трасса) подключаются через `RuntimeSystems.Register*`. Пока их нет, работают null-объекты с `IsAvailable == false`.
5. Новый тип данных для сохранения - в `Data`, интерфейс - в `Contracts`, реализация - в своём модуле.
6. Абстракция нужна, если есть вторая реализация или граница с движком. Иначе - обычный класс.

## Новый модуль
Папка → `Redline.<Name>.asmdef` → для чистой логики `csc.rsp` с `-nullable:enable` и csproj в `Tools/DotNet/src` → тесты в `Tests/EditMode`.

## Проверки
- `dotnet test Tools/DotNet/Redline.sln` проходит: csproj повторяют ссылки asmdef, лишняя зависимость не скомпилируется.
- В чистых сборках нет `using UnityEngine`.
- `PreviewData` не упоминается вне `Tests/PreviewData` и `Editor`.
