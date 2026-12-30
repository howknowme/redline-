# VELOCE — Engineering in Motion

Интерактивный 3D-сайт об автомобилях: один общий WebGL-холст, модели собираются в Blender скриптами из этой папки.
Независимый концепт. Не связан с производителями, товарные знаки принадлежат их владельцам. Эмблемы и шильдики с моделей сняты.

## Запуск

```bash
cd veloce
npm install
npm run dev        # http://localhost:5173
npm run build      # production-сборка в dist/
npm run preview    # просмотр сборки, http://localhost:4173
```

Нужен Node 20+. Параметры адреса: `?car=<id>`, `?q=low|medium|high|ultra`, `?lite` (лёгкие модели), `?nogl` (версия без WebGL).

## Публикация

GitHub Pages: сборка лежит в `docs/` в корне репозитория (Settings → Pages → Deploy from a branch, папка `/docs`). Обновить: `npm run build && rm -rf ../docs && cp -r dist ../docs && touch ../docs/.nojekyll`, затем коммит.

`dist/` — обычная статика с относительными путями, работает из корня домена и из подпапки. Папку можно целиком загрузить на Netlify, Cloudflare Pages или GitHub Pages.

## Автомобили и источники

Кузова — чужие лицензированные модели, разобранные на детали и переработанные. Механика, колёса, шины и часть салонов сделаны здесь.

| Автомобиль | Исходная модель и автор | Лицензия | Модуль |
|---|---|---|---|
| Toyota Supra MK4 | [1993 toyota supra](https://sketchfab.com/3d-models/1993-toyota-supra-0c810d1e1fc74f14b9254bba09539f7b), ShaheerHashmi | CC BY 4.0 | `supra_jza80` |
| Porsche 911 GT3 RS (991.2) | [(FREE) Porsche 911 Carrera 4S](https://sketchfab.com/3d-models/free-porsche-911-carrera-4s-d01b254483794de3819786d93e0e1ebf), Karol Miklas | **CC BY-SA 4.0** | `porsche_911_gt3rs_991` |
| Mercedes-AMG GT R | [Mercedes-Benz AMG GT-R (2017)](https://sketchfab.com/3d-models/mercedes-benz-amg-gt-r-2017-2c21b97ff3dc4fc3b1ef9e4bb0164318), SimonStrikesBack | CC BY 4.0 | `mercedes_amg_gt_r` |
| Audi R8 V10 (2009) | [Audi R8 3D model](https://sketchfab.com/3d-models/audi-r8-3d-model-d999506c52cf4313aad5220f4af2da6c), IPfuentes | CC BY 4.0 | `audi_r8_42` |
| Bugatti Chiron | [Free Bugatti Chiron](https://sketchfab.com/3d-models/free-bugatti-chiron-374890e62c5a44e9a739ca638b6e0a18), ALIEEEN | CC BY 4.0 | `bugatti_chiron_s` |
| Lamborghini Revuelto | [Free Lamborghini Revuelto](https://sketchfab.com/3d-models/free-lamborghini-revuelto-cf52245eb68f48daa909c7ad2a8deaa3), ALIEEEN | CC BY 4.0 | `lamborghini_revuelto` |
| Ferrari SF90 Stradale | [2020 Ferrari SF90 Stradale](https://sketchfab.com/3d-models/2020-ferrari-sf90-stradale-b5bd45c9ebd54d25b990a38de04d72e2), _Sheep19 | CC BY 4.0 | `ferrari_sf90` |
| McLaren 720S | [2017 Mclaren 720s](https://sketchfab.com/3d-models/2017-mclaren-720s-f7bece69400f4640a4a3be746b44998b), _Sheep19 | CC BY 4.0 | `mclaren_720s` |
| Nissan GT-R R35 Nismo | [Nissan GT-R R35 Nismo](https://sketchfab.com/3d-models/nissan-gt-r-r35-nismo-wwwvecarzcom-9cfbe4727b7f4af0a11772687c4a1f59), vecarz | CC BY 4.0 | `nissan_gtr_nismo` |
| BMW M4 Competition (G82) | [BMW M4 G82 Coupe](https://sketchfab.com/3d-models/bmw-m4-g82-coupe-free-high-detail-8704e302e4214c849bc607edb294be8a), SLB | CC BY 4.0 | `bmw_m4_g82` |
| Koenigsegg Jesko, Pagani Huayra | чистого источника не нашлось | — | без 3D, карточка с характеристиками |

- Исходники и тексты лицензий: `blender/source/<машина>/`. На сайте авторы указаны в подвале. При публикации эти ссылки убирать нельзя.
- Переработанная модель Porsche распространяется на условиях CC BY-SA 4.0: `public/models/porsche-911-gt3-rs.*`, `blender/source/porsche-911/`, рендеры с ней.
- Лицензию указал автор загрузки. Происхождение геометрии мы проверяли по именам материалов, узлов и текстур, но доказать авторство чужой работы это не может. Модели с признаками игр (Forza, CSR2, Asphalt и подобные) отклонены.
- Прежние самодельные версии машин лежат в `blender/cars` рядом с новыми и по-прежнему собираются.

## Что есть на сайте

- **Hero** — вращение, инерция, осмотр с зумом, фары, смена машины с перестроением темы.
- **Engineering** — разборка по прокрутке, ползунком и по списку 01–07.
- **Configure** — цвет, покрытие, диски, суппорты, карбон, кожа, тонировка, крыло, свет студии, двери, капот, салон; сохранение, ссылка, снимок PNG.
- **Performance** — разгон по прокрутке. Кривая рассчитана по 0–100, 0–200 и максимальной скорости, это не телеметрия.
- **Map**, **Collection** — фильтры, избранное, сравнение двух машин.
- **LOW / MEDIUM / HIGH / ULTRA** — переключатель графики в шапке.

## Модели из исходников

Нужен Blender 5.2: официальный пакет `bpy` (`pip install bpy==5.2.*`, Python 3.13).

```bash
export BLENDER_PY=/path/to/python
scripts/build-models.sh                                      # все веб-модели
scripts/build-models.sh supra_jza80:toyota-supra-mk4         # одна
$BLENDER_PY blender/control.py supra_jza80 /abs/out          # 11 контрольных ракурсов
$BLENDER_PY blender/control.py supra_jza80 /abs/out card,side,hero --id toyota-supra-mk4   # кадры для сайта
$BLENDER_PY blender/control.py supra_jza80 /abs/out 03_side --blend /abs/supra.blend       # полная сцена Blender
```

| Путь | Что |
|---|---|
| `blender/lib/imported.py`, `licensed.py` | Разбор чужой модели: панели по стыкам, сглаживание, подкладки, дверные карты |
| `blender/lib/{kit,wheels,tyre,mech,jz}.py` | Подвеска, тормоза, шины, моторы, коробки, выпуск |
| `blender/lib/{cabin,cockpit}.py` | Салоны |
| `blender/lib/photo.py` | Студия Cycles и камеры |
| `blender/tools/` | Перевод glTF, meshopt и Unity-ассетов в компактный OBJ |
| `blender/cars/*.py` | Описание каждой машины |
| `blender/renders/*.control.webp` | Контроль по машинам: 11 рендеров Cycles и вид на сайте (остальные файлы — от прежних версий) |
| `public/models/*.glb` | Полная модель, `.lod1` и комплект дисков; meshopt, AO в цвете вершин |

Новая машина: файл в `blender/cars`, сборка, запись в `src/data/{rigs,engineering,credits}.ts`.

## Проверка

```bash
npm run build && npm run preview &
npm run check            # группы: ui, switch, fallback, sizes
```

Нужен Playwright с Chromium (`NODE_PATH=$(npm root -g)`, если он установлен глобально).

## Ограничения

- Частота кадров на настоящей видеокарте не проверена: среда сборки рисует WebGL на процессоре.
- Салоны Porsche и Audi сделаны здесь и упрощены: в исходных моделях их не было.
- Моторы, подвеска и силовая структура правдоподобны по компоновке, но это не заводские чертежи.
- Геометрия сжата meshopt, не Draco. Текстур мало, поэтому KTX2 не используется.
- Часть цифр (отмечены `*`) — оценки. Скорости на передачах приблизительные.
