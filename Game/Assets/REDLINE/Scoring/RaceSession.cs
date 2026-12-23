using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;

namespace Redline.Scoring
{
    /// <summary>One run from start to result. Feeds external telemetry into scoring and keeps the clock.</summary>
    public sealed class RaceSession
    {
        private readonly RuntimeSystems _systems;
        private readonly IScoringService _scoring;
        private readonly RecordBook _records;
        private readonly Func<DateTime> _utcNow;
        private RunMeter _meter;

        public RaceSession(RuntimeSystems systems, IScoringService scoring, RecordBook records, Func<DateTime> utcNow)
        {
            _systems = systems ?? throw new ArgumentNullException(nameof(systems));
            _scoring = scoring ?? throw new ArgumentNullException(nameof(scoring));
            _records = records ?? throw new ArgumentNullException(nameof(records));
            _utcNow = utcNow ?? throw new ArgumentNullException(nameof(utcNow));
        }

        public bool IsActive { get; private set; }
        public bool IsPaused { get; private set; }
        public double ElapsedSeconds { get; private set; }
        public RunResult? LastResult { get; private set; }

        /// <returns>False when the vehicle or the track is not connected.</returns>
        public bool Start()
        {
            if (!_systems.CanStartRun)
            {
                return false;
            }

            _scoring.Begin();
            _meter = default;
            ElapsedSeconds = 0d;
            IsActive = true;
            _systems.Controller.ResetToStart();
            SetPaused(false);
            return true;
        }

        public void SetPaused(bool paused)
        {
            IsPaused = paused;
            _systems.Controller.SetFrozen(paused);
        }

        public void Tick(float deltaTime)
        {
            if (!IsActive || IsPaused || deltaTime <= 0f)
            {
                return;
            }

            ElapsedSeconds += deltaTime;
            if (_systems.Drift.IsAvailable)
            {
                _scoring.Tick(_systems.Drift.Sample, deltaTime);
            }

            _meter.Tick(_systems.Vehicle.SpeedKmh, _systems.Drift.Sample.DriftAngle, _scoring.Current.IsDrifting, deltaTime);
        }

        /// <summary>Ends the run and updates records. Returns null when no run is active.</summary>
        public RunResult? Finish()
        {
            if (!IsActive)
            {
                return null;
            }

            ScoreSummary summary = _scoring.Finish();
            string trackId = _systems.Track.TrackId;
            bool isRecord = _records.Submit(trackId, _systems.Track.NameKey, summary, _utcNow());
            IsActive = false;
            _systems.Controller.SetFrozen(true);
            LastResult = new RunResult(trackId, summary.TotalScore, summary.BestDrift, summary.MaxCombo, ElapsedSeconds,
                _systems.Track.LengthMeters, _records.Find(trackId)?.BestScore ?? 0, isRecord,
                _meter.Result);
            return LastResult;
        }

        /// <summary>Leaves the run without a result, for example when quitting to the main menu.</summary>
        public void Abort()
        {
            if (IsActive)
            {
                IsActive = false;
                _systems.Controller.SetFrozen(true);
            }
        }
    }
}
