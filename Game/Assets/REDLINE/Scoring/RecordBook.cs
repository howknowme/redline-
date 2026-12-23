using System;
using System.Collections.Generic;
using Redline.Contracts;
using Redline.Data;

namespace Redline.Scoring
{
    /// <summary>Personal records per track, backed by the list inside the save document.</summary>
    public sealed class RecordBook
    {
        private readonly List<TrackRecord> _records;

        public RecordBook(List<TrackRecord> records) =>
            _records = records ?? throw new ArgumentNullException(nameof(records));

        public TrackRecord? Find(string trackId) => _records.Find(r => r.TrackId == trackId);

        /// <summary>Updates each metric independently.</summary>
        /// <returns>True when the total score is a new personal record.</returns>
        public bool Submit(string trackId, string trackNameKey, in ScoreSummary summary, DateTime utcNow)
        {
            if (string.IsNullOrEmpty(trackId))
            {
                throw new ArgumentException("Track id is required.", nameof(trackId));
            }

            TrackRecord? record = Find(trackId);
            if (record == null)
            {
                record = new TrackRecord { TrackId = trackId };
                _records.Add(record);
            }

            record.TrackNameKey = trackNameKey;
            record.BestDrift = Math.Max(record.BestDrift, summary.BestDrift);
            record.MaxCombo = Math.Max(record.MaxCombo, summary.MaxCombo);
            if (summary.TotalScore <= record.BestScore)
            {
                return false;
            }

            record.BestScore = summary.TotalScore;
            record.AchievedAtUtc = utcNow;
            return true;
        }

        /// <summary>Removes broken entries and merges duplicates in place.</summary>
        public static void Sanitize(List<TrackRecord> records)
        {
            records.RemoveAll(r => r == null || string.IsNullOrEmpty(r.TrackId));
            var seen = new Dictionary<string, TrackRecord>();
            for (int i = 0; i < records.Count; i++)
            {
                TrackRecord record = records[i];
                record.TrackNameKey ??= string.Empty;
                record.BestScore = Math.Max(0, record.BestScore);
                record.BestDrift = Math.Max(0, record.BestDrift);
                record.MaxCombo = Math.Max(0, record.MaxCombo);
                if (!seen.TryGetValue(record.TrackId, out TrackRecord? first))
                {
                    seen.Add(record.TrackId, record);
                    continue;
                }

                first.BestScore = Math.Max(first.BestScore, record.BestScore);
                first.BestDrift = Math.Max(first.BestDrift, record.BestDrift);
                first.MaxCombo = Math.Max(first.MaxCombo, record.MaxCombo);
                records.RemoveAt(i--);
            }
        }
    }
}
