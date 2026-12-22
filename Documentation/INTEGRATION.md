# Подключение будущих систем

Общее правило: новый компонент реализует контракт из `Contracts` и регистрируется в `AppRoot.Systems` в `Start` или позже. Код интерфейса менять не нужно.

```csharp
public sealed class CarInstaller : MonoBehaviour
{
    [SerializeField] private AppRoot root;
    [SerializeField] private CarSimulation car;   // IVehicleTelemetry, IDriftTelemetry, IVehicleController, IVehicleTuning
    [SerializeField] private CarAppearance look;  // IVehicleCustomization

    private void Start()
    {
        root.Systems.RegisterVehicle(car, car, car);
        root.Systems.RegisterTuning(car);
        root.Systems.RegisterCustomization(look);
    }

    private void OnDestroy()
    {
        root.Systems.UnregisterVehicle();
        root.Systems.RegisterTuning(null);
        root.Systems.RegisterCustomization(null);
    }
}
```
Поместите это в новую сборку `Game/Assets/REDLINE/Vehicle/Redline.Vehicle.asmdef` со ссылками на `Redline.Data`, `Redline.Contracts`, `Redline.Core`, `Redline.App`. `AppRoot` на новую сборку не ссылается.

Кнопка «Заезд» заработает, когда `IsAvailable == true` у автомобиля, телеметрии дрифта и трассы.

## Порядок
1. Физика и телеметрия на сером прототипе.
2. Камера.
3. Трасса.
4. Модель и внешний вид.
5. Звук, дым, размытие.

## 1. Физика
`IVehicleController`:
- `SetControls` приходит каждый кадр `Update` в заезде. Сохраняйте значения и применяйте в `FixedUpdate`. Педали 0..1, руль -1..1, кривая и мёртвые зоны уже учтены.
- `RequestShift(+1/-1)`, `ToggleHeadlights`, `Recover` приходят по нажатию.
- `ResetToStart` вызывается при старте и повторе. Обнулите скорость, обороты, следы.
- `SetFrozen(true)` приходит в паузе и после финиша. `timeScale` в это время тоже 0.

`IVehicleTuning.ApplyTuning(VehicleSetup)` вызывается при регистрации и при «Применить». Значения `setup.Parameters`:

| Ключ | Единица | Диапазон |
|---|---|---|
| `ride_height` | мм | 50-150 |
| `stiffness_front`, `stiffness_rear` | Н/мм (×1000 для Н/м) | 20-180 |
| `camber_front` / `camber_rear` | ° | -8-0 / -5-0 |
| `diff_lock` | % | 0-100 |
| `final_drive` | передаточное число | 2.5-6 |
| `gear_1`..`gear_6` | передаточное число, строго убывают | 0.5-4.5 |
| `steering_angle` | ° | 35-65 |

Настройки `Settings.Active.Gameplay.AutomaticTransmission` и `CounterSteerAssist` читает сама физика, подписка - `Settings.Applied`.

## 2. Реальная телеметрия
`IVehicleTelemetry`: скорость всегда в км/ч, перевод в мили делает интерфейс. `Gear`: -1, 0, 1..n. `RedlineRpm` и `MaxRpm` определяют шкалу тахометра.

`IDriftTelemetry.Sample`:

| Поле | Как считать |
|---|---|
| `DriftAngle` | `Vector3.SignedAngle` между направлением кузова и горизонтальной скоростью. Ниже 5 км/ч отдавать 0 |
| `DriftDuration` | секунды с начала текущего заноса |
| `Collision` | `Light` или `Heavy` по импульсу `OnCollisionEnter`. Держать не меньше одного кадра `Update`, затем вернуть `None`: штраф начисляется один раз при появлении значения |
| `Proximity` | 0..1, близость к стене или точке клиппинга |
| `Transition` | перекладка при смене знака угла, так же держать кадр и вернуть `None` |
| `CheckpointProgress` | круги накопительно: 1.25 - четверть второго круга. Берётся из трассы, назад не уменьшать |

Структура должна заполняться без выделения памяти. Проверка: `REDLINE_UIPreview` показывает, как выглядят правильные данные, F3 в игре открывает телеметрию.

## 3. Модель из Blender
- Масштаб 1 единица = 1 метр, Apply All Transforms. Экспорт FBX: Forward `-Z`, Up `Y`, Apply Unit.
- Начало координат кузова на земле между осями. Каждое колесо - отдельный объект с началом в центре ступицы: `Wheel_FL`, `Wheel_FR`, `Wheel_RL`, `Wheel_RR`.
- Материалы отдельно: `Body_Paint`, `Wheel_Paint`, `Livery`, `Glass`, `Lights`.
- `IVehicleCustomization.ApplyAppearance` получает id `BodyColor`, `WheelColor`, `Livery` из `TuningCatalog`. Цвет ставить через `MaterialPropertyBlock` или свой экземпляр материала. Вызывается и при просмотре в гараже до «Применить».
- До первого FBX: `git lfs install`, `git lfs track "*.fbx" "*.psd" "*.wav"`.

## 4. Камера
`ICameraController`, регистрация `RegisterCamera`. `Orbit` и `Zoom` приходят в гараже и фоторежиме в долях высоты экрана. `CycleView` по C, `SetPhotoMode` по P. В фоторежиме время остановлено: используйте `Time.unscaledDeltaTime`. Чувствительность: `Settings.Active.Controls.CameraSensitivity`. В меню и гараже держите автомобиль справа: интерфейс занимает левые 34-48 %.

## 5. Трасса
`ITrackProvider`, регистрация `RegisterTrack`.
- `TrackId` не менять после выпуска: по нему хранятся рекорды.
- `NameKey` - новый ключ в `ru.json` и `en.json`.
- `LengthMeters` - длина сплайна. `Outline` - 60-200 точек сплайна в проекции сверху, первая точка - старт.

## 6. Звуки и эффекты
1. Создать `AudioMixer` с группами Engine, Tyres, Environment, Music и открытыми параметрами `EngineVolume`, `TyresVolume`, `EnvironmentVolume`, `MusicVolume`.
2. Назначить его в `AppRoot.mixer`.
3. Включить настройки: `root.Systems.SetFeature(FeatureId.EngineAudio, true)`, так же `TyreAudio`, `EnvironmentAudio`, `Music`.
4. Дым и размытие: реагировать на `Settings.Applied`, затем `SetFeature(FeatureId.Smoke, true)`, `SetFeature(FeatureId.MotionBlur, true)`.

Звук двигателя питается от `IVehicleTelemetry.Rpm` и педали газа.

## 7. Руль
Схема `Wheel` и расчёт угла `AxisProcessor.Wheel` готовы. Осталось добавить привязки осей в `ActionCatalog` для конкретной модели, проверить на устройстве и включить `SetFeature(FeatureId.SteeringWheel, true)`. Силовая отдача требует отдельного SDK производителя.
