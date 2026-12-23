---
name: automated-code-review
description: Самопроверка изменений REDLINE перед коммитом - границы модулей, пустые методы, неиспользуемый код, честность данных. Применять после завершения задачи с кодом.
---

# Automated Code Review

Читать только `git diff`. Исправлять найденное сразу, без отчёта о мелочах.

1. **Автоматически:** `dotnet test Tools/DotNet/Redline.sln` (границы сборок, чистота, ключи языка, кириллица в коде) и `Tools/HeadlessPreview`.
2. **Мёртвый код:** у нового публичного члена есть вызов: `grep -rn Имя Game/Assets/REDLINE`. Пустой метод допустим только в `NullSystems` и тестовых заглушках.
3. **Результат операции:** `bool` и статус записи не отброшены, игрок видит ошибку.
4. **Подписки:** у события сервиса есть отписка в `OnDestroy` или `Dispose`.
5. **Кадр:** в `Update` нет LINQ, лямбд с захватом, строк и `GetComponent`.
6. **Повторы:** нет второй версии `ValueRow`, `SmoothedValue`, `FloatTween`, `DisplayFormatter`.
7. **Setup:** новое поле `[SerializeField]` заполняет builder или оно есть в `Optional` валидатора.
8. **Данные:** сохранение проходит `Sanitize`, тестовые данные только в `Tests/PreviewData`.

Замечание, которое не исправлено, - в `Documentation/KNOWN_ISSUES.md`.
