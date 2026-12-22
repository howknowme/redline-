---
name: design-system
description: Дизайн-токены и переиспользуемые UI-компоненты REDLINE. Применять перед созданием нового элемента интерфейса или изменением цвета, отступа, размера шрифта.
---

# Design System

## Источники
- `UI/Styles/UiTokens.cs` - цвета, отступы, размеры, длительности. Единственное место для чисел.
- `UI/Styles/UiTheme.cs` - ассет: шрифты, материалы, префабы строк, reduced motion.
- `Editor/Building/UiFactory.cs` - сборка примитивов.

## Компоненты
`RedlineButton` (Menu / Primary / Secondary / Tab), `SliderRow`, `DropdownRow`, `ToggleRow`, `SwatchRow`, `BindingRow`, `ConfirmDialog`, `SkewedGraphic`, `PolylineGraphic`, `ArcGraphic`, `LocalizedText`.

## Правила
1. Сначала найти существующий компонент или вариант. Новый - если отличается поведение, а не цвет.
2. Hex, px и ms в экранах запрещены - добавить токен.
3. Отступы кратны 8 (допустимо 4 внутри строки).
4. Наклон у всех плашек один: `UiTokens.Skew`.
5. Строки настроек и гаража строятся из каталогов (`SettingsCatalog`, `TuningCatalog`), а не вручную.

## Проверки
`grep -rnE 'new Color(32)?\(' Game/Assets/REDLINE/UI` - только `UiTokens` и вычисление альфы.
