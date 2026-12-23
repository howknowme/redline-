namespace Redline.Data
{
    /// <summary>Immutable outcome of one finished run.</summary>
    public sealed class RunResult
    {
        public RunResult(string trackId, long totalScore, long bestDrift, int maxCombo, double durationSeconds,
            float trackLengthMeters, long personalBest, bool isNewRecord, RunStatistics statistics)
        {
            TrackId = trackId;
            TotalScore = totalScore;
            BestDrift = bestDrift;
            MaxCombo = maxCombo;
            DurationSeconds = durationSeconds;
            TrackLengthMeters = trackLengthMeters;
            PersonalBest = personalBest;
            IsNewRecord = isNewRecord;
            Statistics = statistics;
        }

        public string TrackId { get; }
        public long TotalScore { get; }
        public long BestDrift { get; }
        public int MaxCombo { get; }
        public double DurationSeconds { get; }
        /// <summary>0 when the track provider does not know its length.</summary>
        public float TrackLengthMeters { get; }
        public long PersonalBest { get; }
        public bool IsNewRecord { get; }
        public RunStatistics Statistics { get; }
    }

    /// <summary>Driving totals of one run, measured from telemetry.</summary>
    public readonly struct RunStatistics
    {
        public RunStatistics(double distanceMeters, double driftSeconds, float longestDriftSeconds, float maxDriftAngle,
            float maxSpeedKmh)
        {
            DistanceMeters = distanceMeters;
            DriftSeconds = driftSeconds;
            LongestDriftSeconds = longestDriftSeconds;
            MaxDriftAngle = maxDriftAngle;
            MaxSpeedKmh = maxSpeedKmh;
        }

        public double DistanceMeters { get; }
        /// <summary>Time spent in scored slides.</summary>
        public double DriftSeconds { get; }
        public float LongestDriftSeconds { get; }
        public float MaxDriftAngle { get; }
        public float MaxSpeedKmh { get; }
    }
}
