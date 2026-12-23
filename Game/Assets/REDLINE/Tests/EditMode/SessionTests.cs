using System;
using System.Collections.Generic;
using NUnit.Framework;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.Scoring;

namespace Redline.Tests
{
    public sealed class SessionTests
    {
        private RuntimeSystems _systems;
        private FakeVehicle _vehicle;
        private List<TrackRecord> _records;
        private RaceSession _session;

        [SetUp]
        public void SetUp()
        {
            _systems = new RuntimeSystems();
            _vehicle = new FakeVehicle();
            _records = new List<TrackRecord>();
            _session = new RaceSession(_systems, new DriftScoringService(new ScoringConfig()), new RecordBook(_records),
                () => new DateTime(2026, 1, 1, 0, 0, 0, DateTimeKind.Utc));
        }

        private void Connect()
        {
            _systems.RegisterVehicle(_vehicle, _vehicle, _vehicle);
            _systems.RegisterTrack(new FakeTrack());
        }

        private void Drive(float seconds)
        {
            for (int i = 0; i < seconds * 60f; i++)
            {
                _vehicle.Sample = new DriftSample(100f, 40f, 5f, CollisionState.None, 0f, TransitionState.None,
                    (float)_session.ElapsedSeconds / 60f);
                _session.Tick(1f / 60f);
            }
        }

        [Test]
        public void RunCannotStartWithoutVehicleOrTrack()
        {
            Assert.That(_session.Start(), Is.False);
            _systems.RegisterVehicle(_vehicle, _vehicle, _vehicle);
            Assert.That(_session.Start(), Is.False);
            _systems.RegisterTrack(new FakeTrack());
            Assert.That(_session.Start(), Is.True);
            Assert.That(_vehicle.Resets, Is.EqualTo(1));
        }

        [Test]
        public void MissingSystemsReportUnavailable()
        {
            Assert.That(_systems.Vehicle.IsAvailable, Is.False);
            Assert.That(_systems.IsFeatureAvailable(FeatureId.Smoke), Is.False);
            int changes = 0;
            _systems.Changed += () => changes++;
            _systems.SetFeature(FeatureId.Smoke, true);
            _systems.SetFeature(FeatureId.Smoke, true);
            Assert.That(_systems.IsFeatureAvailable(FeatureId.Smoke), Is.True);
            Assert.That(changes, Is.EqualTo(1));
        }

        [Test]
        public void ResultContainsRealMetricsAndRecord()
        {
            Connect();
            _session.Start();
            Drive(5f);
            RunResult result = _session.Finish();
            Assert.That(result.TotalScore, Is.GreaterThan(0));
            Assert.That(result.DurationSeconds, Is.EqualTo(5d).Within(0.02));
            Assert.That(result.TrackLengthMeters, Is.EqualTo(3200f));
            Assert.That(result.IsNewRecord, Is.True);
            Assert.That(result.PersonalBest, Is.EqualTo(result.TotalScore));
            Assert.That(_vehicle.Frozen, Is.True);
            Assert.That(result.Statistics.DistanceMeters, Is.EqualTo(100d / 3.6d * 5d).Within(1d));
            Assert.That(result.Statistics.DriftSeconds, Is.InRange(4d, 5.02d));
            Assert.That(result.Statistics.LongestDriftSeconds, Is.EqualTo(result.Statistics.DriftSeconds).Within(0.01));
            Assert.That(result.Statistics.MaxDriftAngle, Is.EqualTo(40f));
            Assert.That(_records[0].TrackNameKey, Is.EqualTo("test"));
        }

        [Test]
        public void PausedTimeIsNotCounted()
        {
            Connect();
            _session.Start();
            Drive(1f);
            _session.SetPaused(true);
            Assert.That(_vehicle.Frozen, Is.True);
            _session.Tick(10f);
            Assert.That(_session.ElapsedSeconds, Is.EqualTo(1d).Within(0.02));
        }

        [Test]
        public void WorseRunKeepsRecordAndRestartClearsScore()
        {
            Connect();
            _session.Start();
            Drive(6f);
            RunResult best = _session.Finish();
            _session.Start();
            Assert.That(_session.ElapsedSeconds, Is.Zero);
            Drive(2f);
            RunResult worse = _session.Finish();
            Assert.That(worse.TotalScore, Is.LessThan(best.TotalScore));
            Assert.That(worse.IsNewRecord, Is.False);
            Assert.That(worse.PersonalBest, Is.EqualTo(best.TotalScore));
            Assert.That(_records, Has.Count.EqualTo(1));
        }

        [Test]
        public void AbortedRunLeavesNoResult()
        {
            Connect();
            _session.Start();
            Drive(3f);
            _session.Abort();
            Assert.That(_session.Finish(), Is.Null);
            Assert.That(_records, Is.Empty);
        }

        [Test]
        public void RecordListIsRepaired()
        {
            var records = new List<TrackRecord>
            {
                new TrackRecord { TrackId = "a", BestScore = 10, MaxCombo = 4 }, null, new TrackRecord(),
                new TrackRecord { TrackId = "a", BestScore = 30, MaxCombo = -5 },
            };
            RecordBook.Sanitize(records);
            Assert.That(records, Has.Count.EqualTo(1));
            Assert.That(records[0].BestScore, Is.EqualTo(30));
            Assert.That(records[0].MaxCombo, Is.EqualTo(4));
        }
    }
}
