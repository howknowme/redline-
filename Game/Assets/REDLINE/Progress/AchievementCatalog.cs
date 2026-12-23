using System;
using System.Collections.Generic;
using Redline.Data;

namespace Redline.Progress
{
    public enum ProgressUnit { Count = 0, Points, Multiplier, Seconds, Meters, Degrees }

    /// <summary>Goal that is measured by one number of the profile, so its progress can always be shown.</summary>
    public sealed class AchievementDefinition
    {
        private readonly Func<PlayerProfile, double> _measure;

        internal AchievementDefinition(string id, ProgressUnit unit, double target, Func<PlayerProfile, double> measure)
        {
            Id = id;
            Unit = unit;
            Target = target;
            _measure = measure;
        }

        public string Id { get; }
        public string TitleKey => "achievement." + Id;
        public ProgressUnit Unit { get; }
        public double Target { get; }

        public double Value(PlayerProfile profile) => Math.Min(Target, _measure(profile));

        public bool IsReached(PlayerProfile profile) => _measure(profile) >= Target;
    }

    public static class AchievementCatalog
    {
        public static readonly IReadOnlyList<AchievementDefinition> Items = new[]
        {
            new AchievementDefinition("first_run", ProgressUnit.Count, 1, p => p.CompletedRuns),
            new AchievementDefinition("regular", ProgressUnit.Count, 50, p => p.CompletedRuns),
            new AchievementDefinition("combo_4", ProgressUnit.Multiplier, 4, p => p.MaxCombo),
            new AchievementDefinition("combo_8", ProgressUnit.Multiplier, 8, p => p.MaxCombo),
            new AchievementDefinition("drift_10k", ProgressUnit.Points, 10_000, p => p.BestDrift),
            new AchievementDefinition("score_100k", ProgressUnit.Points, 100_000, p => p.BestScore),
            new AchievementDefinition("long_slide", ProgressUnit.Seconds, 15, p => p.LongestDriftSeconds),
            new AchievementDefinition("big_angle", ProgressUnit.Degrees, 60, p => p.MaxDriftAngle),
            new AchievementDefinition("drift_hour", ProgressUnit.Seconds, 3_600, p => p.TotalDriftSeconds),
            new AchievementDefinition("distance_100", ProgressUnit.Meters, 100_000, p => p.TotalDistanceMeters),
            new AchievementDefinition("lifetime_1m", ProgressUnit.Points, 1_000_000, p => p.LifetimeScore),
        };
    }
}
