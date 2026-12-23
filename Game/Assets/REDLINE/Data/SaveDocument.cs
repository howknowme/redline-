using System;
using System.Collections.Generic;

namespace Redline.Data
{
    public sealed class SaveDocument
    {
        /// <summary>Increase only when a stored field is renamed or changes meaning, and add a migration.</summary>
        public const int CurrentVersion = 1;

        public PlayerProfile Profile { get; set; } = new PlayerProfile();
        public SettingsData Settings { get; set; } = new SettingsData();
        public GarageData Garage { get; set; } = new GarageData();
        public List<TrackRecord> Records { get; set; } = new List<TrackRecord>();
        /// <summary>Latest finished runs, newest first.</summary>
        public List<RunEntry> History { get; set; } = new List<RunEntry>();
        public DeviceData Devices { get; set; } = new DeviceData();
    }

    public sealed class PlayerProfile
    {
        public string Id { get; set; } = string.Empty;
        public DateTime CreatedAtUtc { get; set; }
        public int CompletedRuns { get; set; }
        public double TotalDriveSeconds { get; set; }
        public long LifetimeScore { get; set; }
        public double TotalDistanceMeters { get; set; }
        public double TotalDriftSeconds { get; set; }
        public long BestScore { get; set; }
        public long BestDrift { get; set; }
        public int MaxCombo { get; set; }
        public float LongestDriftSeconds { get; set; }
        public float MaxDriftAngle { get; set; }
        public float MaxSpeedKmh { get; set; }
        public List<AchievementUnlock> Achievements { get; set; } = new List<AchievementUnlock>();
    }

    public sealed class AchievementUnlock
    {
        public string Id { get; set; } = string.Empty;
        public DateTime UnlockedAtUtc { get; set; }
    }

    public sealed class RunEntry
    {
        public string TrackId { get; set; } = string.Empty;
        public string TrackNameKey { get; set; } = string.Empty;
        public DateTime FinishedAtUtc { get; set; }
        public long Score { get; set; }
        public long BestDrift { get; set; }
        public int MaxCombo { get; set; }
        public double DurationSeconds { get; set; }
        public double DistanceMeters { get; set; }
    }

    public sealed class TrackRecord
    {
        public string TrackId { get; set; } = string.Empty;
        /// <summary>Localization key, stored because the track is not loaded while records are shown.</summary>
        public string TrackNameKey { get; set; } = string.Empty;
        public long BestScore { get; set; }
        public long BestDrift { get; set; }
        public int MaxCombo { get; set; }
        public DateTime AchievedAtUtc { get; set; }
    }
}
