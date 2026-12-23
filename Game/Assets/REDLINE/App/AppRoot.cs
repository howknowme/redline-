using System;
using System.IO;
using System.Linq;
using Redline.Audio;
using Redline.Audio.Model;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.Garage;
using Redline.Input;
using Redline.Input.Model;
using Redline.Localization;
using Redline.Progress;
using Redline.Replay;
using Redline.SaveSystem;
using Redline.Scoring;
using Redline.Settings;
using Redline.UI;
using UnityEngine;
using UnityEngine.Audio;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.UI;

namespace Redline.App
{
    /// <summary>
    /// Composition root: the only place that creates services and connects them. Later systems register
    /// themselves in <see cref="Systems"/> from Start or later.
    /// </summary>
    [DefaultExecutionOrder(-1000)]
    public sealed class AppRoot : MonoBehaviour
    {
        [SerializeField] internal UiTheme theme;
        [Tooltip("The first table is the fallback for missing keys.")]
        [SerializeField] internal TextAsset[] languageTables = Array.Empty<TextAsset>();
        [SerializeField] internal ScreenRouter router;
        [SerializeField] internal InputSystemUIInputModule inputModule;
        [SerializeField] internal AudioSource uiAudio;
        [Tooltip("Optional. Groups and exposed parameters are listed in Documentation/INTEGRATION.md.")]
        [SerializeField] internal AudioMixer mixer;
        [Tooltip("Optional. Without recordings the car is silent.")]
        [SerializeField] internal VehicleSoundBank vehicleSounds;
        [Tooltip("Folder inside persistentDataPath. The preview scene uses its own.")]
        [SerializeField] internal string saveFolder = "Save";

        /// <summary>Lets automated tests keep the player's save untouched. Null in the game.</summary>
        internal static string SaveFolderOverride;

        private InputActionAsset _inputAsset;
        private UnityInputProvider _input;
        private UnityBindingService _bindings;
        private UnityRigDevices _rig;
        private DeviceProfiles _equipment;
        private UnityAudioService _audio;
        private VehicleAudioRig _vehicleAudio;
        private GraphicsApplier _graphics;
        private GameFlow _flow;
        private SettingsService _settings;
        private JsonSaveService _saveService;
        private SaveDocument _save;
        private bool _equipmentChanged;

        public RuntimeSystems Systems { get; } = new RuntimeSystems();
        public GameStateMachine States { get; } = new GameStateMachine();
        public SettingsService Settings => _settings;
        public GarageService Garage { get; private set; }
        public GameFlow Flow => _flow;
        public ILocalizationService Localization { get; private set; }
        /// <summary>Recording of the current run and the ghost. The last replay can be opened with ReplayPlayer.</summary>
        public RunReplay Replay { get; private set; }
        public IReplayStorage Replays { get; private set; }

        private string SaveDirectory => Path.Combine(Application.persistentDataPath, SaveFolderOverride ?? saveFolder);

        private void Awake()
        {
            var log = new UnityLog();
            var display = new UnityDisplayDriver();
            var catalog = new SettingsCatalog(display.Resolutions);
            _saveService = CreateSaveService(log);
            _save = _saveService.Load();
            log.Info("Save status: " + _saveService.LastLoadStatus);

            _settings = new SettingsService(catalog, _save.Settings, display);
            LocalizationService localization = CreateLocalization(log);
            Localization = localization;
            var buses = new AudioBuses(mixer);
            _audio = new UnityAudioService(uiAudio, buses);
            _vehicleAudio = new VehicleAudioRig(vehicleSounds, buses, transform);
            _graphics = new GraphicsApplier();
            Garage = new GarageService(_save.Garage);
            var scoring = new DriftScoringService(new ScoringConfig());
            var session = new RaceSession(Systems, scoring, new RecordBook(_save.Records), () => DateTime.UtcNow);
            var progress = new ProgressService(_save, () => DateTime.UtcNow);
            Replays = new FileReplayStorage(Path.Combine(SaveDirectory, "Replays"), log);
            Replay = new RunReplay(Systems, Replays, () => DateTime.UtcNow);

            _rig = new UnityRigDevices();
            _equipment = new DeviceProfiles(_save.Devices);
            _inputAsset = InputAssetFactory.Create();
            _input = new UnityInputProvider(_inputAsset, new RigReader(_rig, _equipment));
            _bindings = new UnityBindingService(_inputAsset, _input);
            UiInputBinder.Bind(inputModule, _inputAsset);
            _flow = new GameFlow(States, Systems, session, progress, Replay, Persist, _input, localization, router);

            _settings.Applied += active =>
            {
                localization.SetLanguage(active.Interface.Language);
                theme.ReducedMotion = active.Interface.ReducedMotion;
                _audio.ApplyVolumes(active.Audio);
                Replay.GhostEnabled = active.Gameplay.ShowGhost;
                _graphics.Apply(active.Graphics);
                _input.ApplySettings(active.Controls);
                if (_bindings.ExportOverrides() != active.Controls.BindingOverrides)
                {
                    _bindings.ImportOverrides(active.Controls.BindingOverrides);
                }
            };
            _settings.ApplyInitial();

            router.Initialize(new UiContext(theme, localization, _audio, States, _settings, Garage, _bindings,
                scoring, Systems, _flow, progress, _equipment, _rig), _input);

            _settings.Applied += _ => Persist();
            Garage.SetupApplied += setup =>
            {
                PushSetup(setup);
                Persist();
            };
            Garage.AppearanceChanged += setup => Systems.Customization.ApplyAppearance(setup);
            Garage.PresetsChanged += Persist;
            Systems.Changed += () => PushSetup(Garage.Applied);
            Systems.SetFeature(FeatureId.EngineAudio, _vehicleAudio.HasEngine);
            Systems.SetFeature(FeatureId.TyreAudio, _vehicleAudio.HasTyres);
            Systems.SetFeature(FeatureId.EnvironmentAudio, _vehicleAudio.HasEnvironment);
            ConnectEquipment();
        }

        private void Start()
        {
            // A mixer ignores parameters set during Awake.
            _audio.ApplyVolumes(_settings.Active.Audio);
            States.TryGo(GameState.MainMenu);
            ReportLoadProblem(_saveService.LastLoadStatus);
        }

        private void Update()
        {
            _rig.Tick();
            _input.Tick(Time.unscaledDeltaTime);
            _settings.Tick(Time.unscaledDeltaTime);
            _flow.Tick(Time.deltaTime);
            TickVehicleAudio();
        }

        private void OnApplicationFocus(bool hasFocus)
        {
            if (!hasFocus && _settings != null && _settings.Active.Gameplay.PauseOnFocusLoss)
            {
                _flow?.Pause();
            }
        }

        private void OnDestroy()
        {
            _flow?.Dispose();
            _vehicleAudio?.Dispose();
            _rig?.Dispose();
            _bindings?.Dispose();
            _input?.Dispose();
            _graphics?.Dispose();
            if (_inputAsset != null)
            {
                Destroy(_inputAsset);
            }
        }

        /// <summary>Gives a newly connected car the stored setup.</summary>
        private void PushSetup(VehicleSetup setup)
        {
            Systems.Customization.ApplyAppearance(setup);
            Systems.Tuning.ApplyTuning(setup);
        }

        private void ConnectEquipment()
        {
            _equipment.Changed += () =>
            {
                _equipmentChanged = true;
                RefreshWheelFeature();
            };
            _rig.DevicesChanged += () =>
            {
                _equipment.SelectFor(_rig.Devices);
                RefreshWheelFeature();
            };
            States.Changed += (previous, next) =>
            {
                // Calibration changes many values in a row, so it is written once.
                if (previous == GameState.Devices && _equipmentChanged)
                {
                    Persist();
                }
            };
            _equipment.SelectFor(_rig.Devices);
            RefreshWheelFeature();
        }

        private void RefreshWheelFeature()
        {
            AxisAssignment wheel = _equipment.FindAxis(AxisRole.Steering);
            Systems.SetFeature(FeatureId.SteeringWheel, wheel != null && _rig.Devices.Contains(wheel.Device));
        }

        private void TickVehicleAudio()
        {
            IVehicleTelemetry vehicle = Systems.Vehicle;
            var input = new VehicleAudioInput(vehicle.SpeedKmh, vehicle.Rpm, vehicle.MaxRpm, _input.Vehicle.Throttle,
                Systems.Drift.Sample.DriftAngle);
            _vehicleAudio.Tick(input, vehicle.IsAvailable && States.Current == GameState.Race, Time.unscaledDeltaTime);
        }

        private void Persist()
        {
            _save.Settings = _settings.Persistent;
            _equipmentChanged = false;
            bool saved = _saveService.Save(_save);
            router.Toasts.Show(Localization.Get(saved ? "toast.saved" : "toast.save_failed"), !saved);
            if (!saved)
            {
                _audio.PlayUi(UiSound.Error);
            }
        }

        private void ReportLoadProblem(SaveLoadStatus status)
        {
            string key = status == SaveLoadStatus.RestoredFromBackup ? "toast.save_restored"
                : status == SaveLoadStatus.ResetAfterCorruption ? "toast.save_reset"
                : status == SaveLoadStatus.LoadedFromNewerVersion ? "toast.save_newer" : null;
            if (key != null)
            {
                router.Toasts.Show(Localization.Get(key), true);
            }
        }

        private JsonSaveService CreateSaveService(UnityLog log)
        {
            var serializer = new SaveSerializer(SaveDocument.CurrentVersion, Array.Empty<ISaveMigration>());
            return new JsonSaveService(SaveDirectory, serializer, SaveSanitizer.Repair, () => DateTime.UtcNow, log);
        }

        private LocalizationService CreateLocalization(UnityLog log)
        {
            var tables = new LocalizationTable[languageTables.Length];
            for (int i = 0; i < tables.Length; i++)
            {
                tables[i] = LocalizationTable.Parse(languageTables[i].name, languageTables[i].text);
            }

            return new LocalizationService(tables, log);
        }
    }
}
