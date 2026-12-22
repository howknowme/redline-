namespace Redline.Data
{
    /// <summary>Immutable outcome of one finished run.</summary>
    public sealed class RunResult
    {
        public RunResult(string trackId, long totalScore, long bestDrift, int maxCombo, double durationSeconds,
            float trackLengthMeters, long personalBest, bool isNewRecord)
        {
            TrackId = trackId;
            TotalScore = totalScore;
            BestDrift = bestDrift;
            MaxCombo = maxCombo;
            DurationSeconds = durationSeconds;
            TrackLengthMeters = trackLengthMeters;
            PersonalBest = personalBest;
            IsNewRecord = isNewRecord;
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
    }
}
