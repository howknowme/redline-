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
    }

    public sealed class PlayerProfile
    {
        public string Id { get; set; } = string.Empty;
        public DateTime CreatedAtUtc { get; set; }
        public int CompletedRuns { get; set; }
        public double TotalDriveSeconds { get; set; }
        public long LifetimeScore { get; set; }
    }

    public sealed class TrackRecord
    {
        public string TrackId { get; set; } = string.Empty;
        public long BestScore { get; set; }
        public long BestDrift { get; set; }
        public int MaxCombo { get; set; }
        public DateTime AchievedAtUtc { get; set; }
    }
}
