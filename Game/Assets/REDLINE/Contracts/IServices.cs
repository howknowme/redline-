using System;
using System.Collections.Generic;
using Redline.Data;

namespace Redline.Contracts
{
    public interface IInputProvider
    {
        InputContext Context { get; }
        VehicleControls Vehicle { get; }
        /// <summary>Camera orbit delta for this frame.</summary>
        void ReadLook(out float x, out float y, out float zoom);
        void SetContext(InputContext context);

        event Action<int> ShiftRequested;
        /// <summary>H-pattern shifter moved: -1 reverse, 0 neutral, 1..7 forward.</summary>
        event Action<int> GearSelected;
        event Action CameraRequested;
        event Action RecoverRequested;
        event Action HeadlightsRequested;
        event Action HudToggleRequested;
        event Action PhotoModeRequested;
        event Action PauseRequested;
        event Action TelemetryToggleRequested;
        /// <summary>UI Cancel: Esc or gamepad East.</summary>
        event Action CancelRequested;
        /// <summary>UI section switch: -1 previous, 1 next.</summary>
        event Action<int> TabRequested;
        /// <summary>The device used for driving was unplugged.</summary>
        event Action ActiveDeviceLost;
    }

    public interface IAudioService
    {
        void ApplyVolumes(AudioSettings settings);
        void PlayUi(UiSound sound);
    }

    public interface ISaveService
    {
        SaveLoadStatus LastLoadStatus { get; }
        SaveDocument Load();
        /// <summary>Returns false and keeps the previous file when writing fails.</summary>
        bool Save(SaveDocument document);
    }

    public enum SaveLoadStatus
    {
        NotLoaded = 0,
        Created,
        Loaded,
        Migrated,
        RestoredFromBackup,
        /// <summary>Main file and backup were both unreadable. Originals are kept with a .corrupt suffix.</summary>
        ResetAfterCorruption,
        LoadedFromNewerVersion,
    }

    public interface IScoringService
    {
        ScoreSnapshot Current { get; }
        void Begin();
        void Tick(in DriftSample sample, float deltaTime);
        ScoreSummary Finish();
        event Action<ComboEnded> ComboEnded;
    }

    public enum ComboEndReason { TimedOut = 0, HeavyCollision = 1, RunFinished = 2 }

    public readonly struct ComboEnded
    {
        public ComboEnded(ComboEndReason reason, long bankedPoints)
        {
            Reason = reason;
            BankedPoints = bankedPoints;
        }

        public ComboEndReason Reason { get; }
        public long BankedPoints { get; }
    }

    public readonly struct ScoreSummary
    {
        public ScoreSummary(long totalScore, long bestDrift, int maxCombo)
        {
            TotalScore = totalScore;
            BestDrift = bestDrift;
            MaxCombo = maxCombo;
        }

        public long TotalScore { get; }
        public long BestDrift { get; }
        public int MaxCombo { get; }
    }

    public interface ILocalizationService
    {
        string Language { get; }
        IReadOnlyList<string> Languages { get; }
        event Action LanguageChanged;
        bool SetLanguage(string language);
        string Get(string key);
        string Format(string key, params object[] args);
    }

    public interface IDisplayDriver
    {
        /// <summary>Sorted from smallest to largest. Never empty.</summary>
        IReadOnlyList<DisplayResolution> Resolutions { get; }
        void Apply(int width, int height, DisplayMode mode);
    }

    public interface ILog
    {
        void Info(string message);
        void Warning(string message);
        void Error(string message, Exception? exception = null);
    }
}
