---
name: senior-csharp
description: Стандарт C# 9 для REDLINE - nullable, ресурсы, ошибки, аллокации. Применять при написании или ревью любого .cs файла.
---

# Senior C#

## Правила
- Unity 6 = C# 9: без file-scoped namespaces, `record struct`, `required`, `init` (нет `IsExternalInit`).
- Чистые сборки: nullable включён через `csc.rsp`. MonoBehaviour-сборки - выключен, ссылки проверяет `REDLINE > Validate Project`.
- Публичный вход проверять сразу (`ArgumentNullException`, clamp). Внешние данные (файлы, JSON, устройства) считать повреждёнными по умолчанию.
- Ловить конкретные исключения. Пустой `catch` запрещён: лог через `ILog` или осмысленный результат.
- Подписка на событие в `OnEnable`/`Initialize` имеет парную отписку в `OnDisable`/`Dispose`.
- NaN/Infinity из телеметрии отсекать на границе (`MathUtil.Finite`).
- `sealed` по умолчанию, поля `readonly`, где возможно. Комментарий объясняет причину, а не пересказывает код.
- Для объектов Unity не использовать `?.` и `??` - они обходят проверку уничтоженного объекта.

## Горячий путь (Update, HUD)
Без LINQ, замыканий, строковой конкатенации, `foreach` по интерфейсу, `GetComponent`.

## Проверки
- 0 warnings в `dotnet build`.
- Нет пустых методов и `NotImplementedException`.
