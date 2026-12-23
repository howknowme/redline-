# Следующая задача

## 1. Первый запуск на ПК (владелец + Claude на ПК)
Подробности и состав работы: `LOCAL_HANDOFF.md`.

1. `powershell -ExecutionPolicy RemoteSigned -File START_REDLINE.ps1 -NoOpen`. Если чего-то нет: `Tools\SetupDependencies.ps1` покажет план, с `-Install` спросит перед каждой установкой.
2. Unity Hub > Add project from disk > папка `Game`. Версия `6000.3.10f1` или новее в ветке 6000.3 LTS.
3. На вопрос о смене обработки ввода ответить Yes, редактор перезапустится.
4. `REDLINE > Setup Project`. Меню само импортирует ресурсы TextMesh Pro, создаст настройки URP, шрифты, префабы и две сцены.
5. `REDLINE > Validate Project`. Ожидается `Validation PASS`.
6. Play в `REDLINE_Main`: меню, гараж, рекорды, настройки. Кнопка «Заезд» сообщает, что автомобиль и трасса не подключены. Это правильное поведение.
7. Play в `REDLINE_UIPreview`: загрузка, HUD, пауза, результаты и рекорды на тестовых данных с отметкой в углу.
8. Закрыть Unity и запустить `START_REDLINE.ps1 -NoOpen -RunUnityTests`.
9. Сверить экраны с `References/REDLINE.png` (скилл `visual-quality-review`), исправить отличия TMP от предварительных кадров.
10. Если есть геймпад или руль - проверить их и записать результат в `PROGRESS.md`.
11. Закоммитить созданные ассеты и все `.meta`.

Готово, когда: Console без ошибок, Validate PASS, EditMode и PlayMode PASS, экраны проверены в 1920×1080 и 3440×1440.

## 2. Этап автомобиля
Физика и реальная телеметрия по `INTEGRATION.md`, затем модель в Blender, камера, трасса, звук. Порядок описан там же.
