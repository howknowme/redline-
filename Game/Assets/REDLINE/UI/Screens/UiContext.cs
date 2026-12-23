using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.Garage;
using Redline.Input.Model;
using Redline.Localization;
using Redline.Progress;
using Redline.Settings;

namespace Redline.UI
{
    /// <summary>Game flow requests raised by the interface. Implemented by the application layer.</summary>
    public interface IGameCommands
    {
        RunResult LastResult { get; }
        void StartRun();
        void ResumeRun();
        void RestartRun();
        void FinishRun();
        void GoTo(GameState state);
        void QuitGame();
    }

    /// <summary>Everything a screen may use. Passed explicitly instead of global access.</summary>
    public sealed class UiContext
    {
        public UiContext(UiTheme theme, ILocalizationService localization, IAudioService audio, GameStateMachine states,
            SettingsService settings, GarageService garage, IBindingService bindings, IScoringService scoring,
            RuntimeSystems systems, IGameCommands commands, ProgressService progress, DeviceProfiles equipment, IRigDevices rig)
        {
            Theme = theme != null ? theme : throw new ArgumentNullException(nameof(theme));
            Localization = localization ?? throw new ArgumentNullException(nameof(localization));
            Formatter = new DisplayFormatter(localization);
            Audio = audio ?? throw new ArgumentNullException(nameof(audio));
            States = states ?? throw new ArgumentNullException(nameof(states));
            Settings = settings ?? throw new ArgumentNullException(nameof(settings));
            Garage = garage ?? throw new ArgumentNullException(nameof(garage));
            Bindings = bindings ?? throw new ArgumentNullException(nameof(bindings));
            Scoring = scoring ?? throw new ArgumentNullException(nameof(scoring));
            Systems = systems ?? throw new ArgumentNullException(nameof(systems));
            Commands = commands ?? throw new ArgumentNullException(nameof(commands));
            Progress = progress ?? throw new ArgumentNullException(nameof(progress));
            Equipment = equipment ?? throw new ArgumentNullException(nameof(equipment));
            Rig = rig ?? throw new ArgumentNullException(nameof(rig));
        }

        public UiTheme Theme { get; }
        public ILocalizationService Localization { get; }
        public DisplayFormatter Formatter { get; }
        public IAudioService Audio { get; }
        public GameStateMachine States { get; }
        public SettingsService Settings { get; }
        public GarageService Garage { get; }
        public IBindingService Bindings { get; }
        public IScoringService Scoring { get; }
        public RuntimeSystems Systems { get; }
        public IGameCommands Commands { get; }
        public ProgressService Progress { get; }
        public DeviceProfiles Equipment { get; }
        public IRigDevices Rig { get; }
        /// <summary>Set by the router before screens are initialized.</summary>
        public ConfirmDialog Dialog { get; internal set; }
    }
}
