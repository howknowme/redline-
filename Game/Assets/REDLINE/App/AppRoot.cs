using System;
using System.IO;
using Redline.Audio;
using Redline.Core;
using Redline.Data;
using Redline.Garage;
using Redline.Input;
using Redline.Localization;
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
        [Tooltip("Optional. Created together with vehicle audio.")]
        [SerializeField] internal AudioMixer mixer;
        [Tooltip("Folder inside persistentDataPath. The preview scene uses its own.")]
        [SerializeField] internal string saveFolder = "Save";

        /// <summary>Lets automated tests keep the player's save untouched. Null in the game.</summary>
        internal static string SaveFolderOverride;

        private InputActionAsset _inputAsset;
        private UnityInputProvider _input;
        private UnityBindingService _bindings;
        private GraphicsApplier _graphics;
        private GameFlow _flow;
        private SettingsService _settings;
        private JsonSaveService _saveService;
        private SaveDocument _save;

        public RuntimeSystems Systems { get; } = new RuntimeSystems();
        public GameStateMachine States { get; } = new GameStateMachine();
        public SettingsService Settings => _settings;
        public GarageService Garage { get; private set; }
        public GameFlow Flow => _flow;
        public Contracts.ILocalizationService Localization { get; private set; }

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
            var audioService = new UnityAudioService(uiAudio, mixer);
            _graphics = new GraphicsApplier();
            Garage = new GarageService(_save.Garage);
            var scoring = new DriftScoringService(new ScoringConfig());
            var session = new RaceSession(Systems, scoring, new RecordBook(_save.Records), () => DateTime.UtcNow);

            _inputAsset = InputAssetFactory.Create();
            _input = new UnityInputProvider(_inputAsset);
            _bindings = new UnityBindingService(_inputAsset, _input);
            UiInputBinder.Bind(inputModule, _inputAsset);
            _flow = new GameFlow(States, Systems, session, _save, Persist, _input, localization, router);

            _settings.Applied += active =>
            {
                localization.SetLanguage(active.Interface.Language);
                theme.ReducedMotion = active.Interface.ReducedMotion;
                audioService.ApplyVolumes(active.Audio);
                _graphics.Apply(active.Graphics);
                _input.ApplySettings(active.Controls);
                if (_bindings.ExportOverrides() != active.Controls.BindingOverrides)
                {
                    _bindings.ImportOverrides(active.Controls.BindingOverrides);
                }
            };
            _settings.ApplyInitial();

            router.Initialize(new UiContext(theme, localization, audioService, States, _settings, Garage, _bindings,
                scoring, Systems, _flow), _input);

            _settings.Applied += _ => Persist();
            Garage.SetupApplied += setup =>
            {
                PushSetup(setup);
                Persist();
            };
            Garage.AppearanceChanged += setup => Systems.Customization.ApplyAppearance(setup);
            Garage.PresetsChanged += Persist;
            Systems.Changed += () => PushSetup(Garage.Applied);
        }

        private void Start() => States.TryGo(GameState.MainMenu);

        private void Update()
        {
            _input.Tick(Time.unscaledDeltaTime);
            _settings.Tick(Time.unscaledDeltaTime);
            _flow.Tick(Time.deltaTime, Time.unscaledDeltaTime);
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

        private void Persist()
        {
            _save.Settings = _settings.Persistent;
            _saveService.Save(_save);
        }

        private JsonSaveService CreateSaveService(UnityLog log)
        {
            var serializer = new SaveSerializer(SaveDocument.CurrentVersion, Array.Empty<ISaveMigration>());
            string folder = Path.Combine(Application.persistentDataPath, SaveFolderOverride ?? saveFolder);
            return new JsonSaveService(folder, serializer, SaveSanitizer.Repair, () => DateTime.UtcNow, log);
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
