using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;

namespace Redline.Progress
{
    /// <summary>The only place that changes the player's totals, run history and achievements.</summary>
    public sealed class ProgressService
    {
        public const int HistoryLimit = 20;

        private readonly SaveDocument _save;
        private readonly Func<DateTime> _utcNow;

        public ProgressService(SaveDocument save, Func<DateTime> utcNow)
        {
            _save = save ?? throw new ArgumentNullException(nameof(save));
            _utcNow = utcNow ?? throw new ArgumentNullException(nameof(utcNow));
        }

        /// <summary>Raised after a finished run was added.</summary>
        public event Action? Changed;

        public PlayerProfile Profile => _save.Profile;
        public IReadOnlyList<TrackRecord> Records => _save.Records;
        public IReadOnlyList<RunEntry> History => _save.History;

        /// <returns>Achievements reached by this run.</returns>
        public IReadOnlyList<AchievementDefinition> Add(RunResult result, string trackNameKey)
        {
            if (result == null)
            {
                throw new ArgumentNullException(nameof(result));
            }

            PlayerProfile profile = _save.Profile;
            RunStatistics run = result.Statistics;
            profile.CompletedRuns++;
            profile.TotalDriveSeconds += result.DurationSeconds;
            profile.TotalDistanceMeters += run.DistanceMeters;
            profile.TotalDriftSeconds += run.DriftSeconds;
            profile.LifetimeScore += result.TotalScore;
            profile.BestScore = Math.Max(profile.BestScore, result.TotalScore);
            profile.BestDrift = Math.Max(profile.BestDrift, result.BestDrift);
            profile.MaxCombo = Math.Max(profile.MaxCombo, result.MaxCombo);
            profile.LongestDriftSeconds = Math.Max(profile.LongestDriftSeconds, run.LongestDriftSeconds);
            profile.MaxDriftAngle = Math.Max(profile.MaxDriftAngle, run.MaxDriftAngle);
            profile.MaxSpeedKmh = Math.Max(profile.MaxSpeedKmh, run.MaxSpeedKmh);

            DateTime now = _utcNow();
            _save.History.Insert(0, new RunEntry
            {
                TrackId = result.TrackId,
                TrackNameKey = trackNameKey,
                FinishedAtUtc = now,
                Score = result.TotalScore,
                BestDrift = result.BestDrift,
                MaxCombo = result.MaxCombo,
                DurationSeconds = result.DurationSeconds,
                DistanceMeters = run.DistanceMeters,
            });
            Trim(_save.History);
            IReadOnlyList<AchievementDefinition> unlocked = Unlock(profile, now);
            Changed?.Invoke();
            return unlocked;
        }

        public bool IsUnlocked(AchievementDefinition achievement) =>
            _save.Profile.Achievements.Exists(a => a.Id == achievement.Id);

        /// <summary>Repairs ranges and fills totals that older saves did not store.</summary>
        public static void Sanitize(SaveDocument save)
        {
            PlayerProfile profile = save.Profile;
            foreach (TrackRecord record in save.Records)
            {
                profile.BestScore = Math.Max(profile.BestScore, record.BestScore);
                profile.BestDrift = Math.Max(profile.BestDrift, record.BestDrift);
                profile.MaxCombo = Math.Max(profile.MaxCombo, record.MaxCombo);
            }

            profile.CompletedRuns = Math.Max(0, profile.CompletedRuns);
            profile.LifetimeScore = Math.Max(0, profile.LifetimeScore);
            profile.BestScore = Math.Max(0, profile.BestScore);
            profile.BestDrift = Math.Max(0, profile.BestDrift);
            profile.MaxCombo = Math.Max(0, profile.MaxCombo);
            profile.TotalDriveSeconds = Positive(profile.TotalDriveSeconds);
            profile.TotalDistanceMeters = Positive(profile.TotalDistanceMeters);
            profile.TotalDriftSeconds = Positive(profile.TotalDriftSeconds);
            profile.LongestDriftSeconds = Math.Max(0f, MathUtil.Finite(profile.LongestDriftSeconds));
            profile.MaxDriftAngle = MathUtil.Clamp(MathUtil.Finite(profile.MaxDriftAngle), 0f, 180f);
            profile.MaxSpeedKmh = Math.Max(0f, MathUtil.Finite(profile.MaxSpeedKmh));

            // An unlocked achievement is never taken back, but an id appears once.
            profile.Achievements ??= new List<AchievementUnlock>();
            var seen = new HashSet<string>();
            profile.Achievements.RemoveAll(a => a == null || string.IsNullOrEmpty(a.Id) || !seen.Add(a.Id));

            save.History ??= new List<RunEntry>();
            save.History.RemoveAll(r => r == null || string.IsNullOrEmpty(r.TrackId));
            foreach (RunEntry entry in save.History)
            {
                entry.TrackNameKey ??= string.Empty;
                entry.DurationSeconds = Positive(entry.DurationSeconds);
                entry.DistanceMeters = Positive(entry.DistanceMeters);
            }

            Trim(save.History);
        }

        private static IReadOnlyList<AchievementDefinition> Unlock(PlayerProfile profile, DateTime now)
        {
            var unlocked = new List<AchievementDefinition>();
            foreach (AchievementDefinition item in AchievementCatalog.Items)
            {
                if (item.IsReached(profile) && !profile.Achievements.Exists(a => a.Id == item.Id))
                {
                    profile.Achievements.Add(new AchievementUnlock { Id = item.Id, UnlockedAtUtc = now });
                    unlocked.Add(item);
                }
            }

            return unlocked;
        }

        private static void Trim(List<RunEntry> history)
        {
            if (history.Count > HistoryLimit)
            {
                history.RemoveRange(HistoryLimit, history.Count - HistoryLimit);
            }
        }

        private static double Positive(double value) =>
            double.IsNaN(value) || double.IsInfinity(value) || value < 0d ? 0d : value;
    }
}
