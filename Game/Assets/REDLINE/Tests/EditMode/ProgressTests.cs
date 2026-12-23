using System;
using System.Collections.Generic;
using System.Linq;
using NUnit.Framework;
using Redline.Data;
using Redline.Progress;

namespace Redline.Tests
{
    public sealed class ProgressTests
    {
        private static readonly DateTime Now = new DateTime(2026, 5, 1, 12, 0, 0, DateTimeKind.Utc);

        private SaveDocument _save;
        private ProgressService _progress;

        [SetUp]
        public void SetUp()
        {
            _save = new SaveDocument();
            _progress = new ProgressService(_save, () => Now);
        }

        private static RunResult Run(long score = 5000, long drift = 1200, int combo = 3, double meters = 3000,
            double driftSeconds = 40, float slide = 6f) =>
            new RunResult("akina", score, drift, combo, 90d, 3200f, score, true,
                new RunStatistics(meters, driftSeconds, slide, 38f, 122f));

        [Test]
        public void TotalsAddUpAndBestValuesStay()
        {
            _progress.Add(Run(), "track.akina");
            _progress.Add(Run(score: 100, drift: 50, combo: 1, meters: 1000, driftSeconds: 5, slide: 1f), "track.akina");
            PlayerProfile profile = _save.Profile;
            Assert.That(profile.CompletedRuns, Is.EqualTo(2));
            Assert.That(profile.LifetimeScore, Is.EqualTo(5100));
            Assert.That(profile.TotalDistanceMeters, Is.EqualTo(4000d));
            Assert.That(profile.TotalDriftSeconds, Is.EqualTo(45d));
            Assert.That(profile.TotalDriveSeconds, Is.EqualTo(180d));
            Assert.That(profile.BestScore, Is.EqualTo(5000));
            Assert.That(profile.BestDrift, Is.EqualTo(1200));
            Assert.That(profile.LongestDriftSeconds, Is.EqualTo(6f));
            Assert.That(profile.MaxSpeedKmh, Is.EqualTo(122f));
            Assert.That(_progress.History[0].Score, Is.EqualTo(100), "The newest run comes first.");
        }

        [Test]
        public void HistoryIsLimited()
        {
            for (int i = 0; i < ProgressService.HistoryLimit + 5; i++)
            {
                _progress.Add(Run(score: i), string.Empty);
            }

            Assert.That(_progress.History, Has.Count.EqualTo(ProgressService.HistoryLimit));
            Assert.That(_progress.History[0].Score, Is.EqualTo(ProgressService.HistoryLimit + 4));
        }

        [Test]
        public void AchievementUnlocksOnce()
        {
            string[] first = _progress.Add(Run(combo: 4), string.Empty).Select(a => a.Id).ToArray();
            Assert.That(first, Is.EquivalentTo(new[] { "first_run", "combo_4" }));
            Assert.That(_progress.Add(Run(combo: 4), string.Empty), Is.Empty);
            Assert.That(_save.Profile.Achievements, Has.Count.EqualTo(2));
            Assert.That(_save.Profile.Achievements[0].UnlockedAtUtc, Is.EqualTo(Now));
        }

        [Test]
        public void EveryAchievementHasAUniqueIdAndCanBeReached()
        {
            Assert.That(AchievementCatalog.Items.Select(i => i.Id), Is.Unique);
            _progress.Add(new RunResult("a", 1_000_000, 10_000, 8, 1d, 0f, 0, true,
                new RunStatistics(100_000d, 3600d, 15f, 60f, 100f)), string.Empty);
            foreach (AchievementDefinition item in AchievementCatalog.Items.Where(i => i.Id != "regular"))
            {
                Assert.That(_progress.IsUnlocked(item), Is.True, item.Id);
                Assert.That(item.Value(_save.Profile), Is.EqualTo(item.Target), item.Id);
            }

            Assert.That(_progress.IsUnlocked(AchievementCatalog.Items.First(i => i.Id == "regular")), Is.False);
        }

        [Test]
        public void OldSaveReceivesBestValuesFromRecords()
        {
            _save.Records.Add(new TrackRecord { TrackId = "a", BestScore = 700, BestDrift = 90, MaxCombo = 5 });
            ProgressService.Sanitize(_save);
            Assert.That(_save.Profile.BestScore, Is.EqualTo(700));
            Assert.That(_save.Profile.MaxCombo, Is.EqualTo(5));
        }

        [Test]
        public void DamagedValuesAreRepaired()
        {
            _save.Profile.TotalDistanceMeters = double.NaN;
            _save.Profile.LongestDriftSeconds = float.PositiveInfinity;
            _save.Profile.CompletedRuns = -4;
            _save.Profile.Achievements = new List<AchievementUnlock>
            {
                null, new AchievementUnlock { Id = "first_run" }, new AchievementUnlock { Id = "first_run" },
            };
            _save.History = null;
            ProgressService.Sanitize(_save);
            Assert.That(_save.Profile.TotalDistanceMeters, Is.Zero);
            Assert.That(_save.Profile.LongestDriftSeconds, Is.Zero);
            Assert.That(_save.Profile.CompletedRuns, Is.Zero);
            Assert.That(_save.Profile.Achievements, Has.Count.EqualTo(1));
            Assert.That(_save.History, Is.Empty);
        }
    }
}
