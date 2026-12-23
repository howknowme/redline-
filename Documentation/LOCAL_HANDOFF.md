# Передача на ПК

## Первое действие
```
powershell -ExecutionPolicy RemoteSigned -File START_REDLINE.ps1
```
Скрипт проверит программы, проект и тесты, запишет `Game\Logs\START_REDLINE.txt` и откроет Unity, если она установлена. Он ничего не устанавливает. В Unity: дождаться импорта, `REDLINE > Setup Project`, `REDLINE > Validate Project`. Ожидается `Validation PASS`. Полный список шагов: `NEXT_TASK.md`.

## Нужные программы
| Программа | Версия | Когда |
|---|---|---|
| Unity Hub и Unity Editor с модулем Windows Build Support (IL2CPP) | `6000.3.10f1` | Сразу |
| Git, Git LFS | от 2.30 / от 3.0 | Сразу |
| .NET SDK | 8 | Тесты логики без Unity |
| Blender | от 4.2 | Модель автомобиля |
| Python, uv | от 3.10 / от 0.4 | MCP для Blender |

Установка с вопросом перед каждой программой: `Tools\SetupDependencies.ps1 -Install`.

## Что реализовано
| Система | Где (`Game/Assets/REDLINE`) |
|---|---|
| Меню, гараж, настройки, HUD, пауза, результаты, загрузка, рекорды, уведомления | `UI`, сборка сцен - `Editor/Building` |
| Дрифт-очки, комбо, рекорды, статистика заезда | `Scoring` |
| Профиль, история, достижения | `Progress` |
| Повтор, призрак, разрыв тандема | `Replay` |
| Клавиатура, геймпад, руль, педали, ручник, H-КПП | `Input` |
| Слои звука автомобиля, шины громкости | `Audio` |
| Сохранения с резервной копией | `SaveSystem` |
| Русский и английский | `Localization` |
| Точки подключения будущих систем | `Contracts`, `Core/RuntimeSystems.cs` |

Этап 2 добавил папки `Replay`, `Progress`, `Audio/Model`, экраны `LoadingScreen`, `RecordsScreen`, `DevicesScreen`, `ToastView`, файлы `Input/RigReader.cs` и `Input/UnityRigDevices.cs`, скрипт `START_REDLINE.ps1` и 7 скиллов. Полный список: `git diff --stat main`.

## Что проверено
Таблица с результатами: `PROGRESS.md`. Коротко: логика - 158 тестов PASS; код собран с библиотеками Unity без ошибок; экраны проверены на заглушках. **Сам Unity Editor не запускался**, реальные устройства и звук не проверялись.

## Известные ошибки
Известных падений нет. Ограничения и непроверенное: `KNOWN_ISSUES.md`.

## Подключение будущих систем
Контракты, единицы и примеры: `INTEGRATION.md`.
- **Физика:** новая сборка `Vehicle`, реализация `IVehicleController`, `IVehicleTelemetry`, `IDriftTelemetry`, регистрация `RegisterVehicle`. Начать с серого прототипа.
- **Модель:** FBX из Blender, 1 единица = 1 м, имена колёс `Wheel_FL/FR/RL/RR`, внешний вид через `IVehicleCustomization`. До первого FBX настроить Git LFS.
- **Повтор и звук:** `RegisterReplay` и `VehicleSoundBank`, без изменения интерфейса.

## MCP для Unity и Blender
Подключать после `Validation PASS` и коммита `.meta`.
1. Выбрать сервер самостоятельно: прочитать репозиторий, лицензию и дату обновления, зафиксировать версию. MCP выполняет код на вашем ПК.
2. Blender: установить дополнение сервера в Blender (`Edit > Preferences > Add-ons > Install from Disk`), включить его и запустить соединение. Работать с копией файла.
3. Unity: добавить пакет сервера через Package Manager, проект держать открытым.
4. Зарегистрировать в папке проекта: `claude mcp add <имя> -- <команда из инструкции сервера>`. Имя должно содержать `unity` или `blender`, тогда его увидит `START_REDLINE.ps1`.
5. Ключи хранить только в переменных среды, `.mcp.json` с ключами не коммитить.
6. Проверить: `claude mcp list`, затем просьба только для чтения - например, перечислить объекты сцены.
