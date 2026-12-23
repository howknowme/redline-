using System;
using Redline.Data;

namespace Redline.Replay
{
    public readonly struct ReplayFrame
    {
        public ReplayFrame(float time, in ReplayState state)
        {
            Time = time;
            State = state;
        }

        /// <summary>Seconds since the start of the run, without pauses.</summary>
        public float Time { get; }
        public ReplayState State { get; }
    }

    /// <summary>Description that can be read without loading the frames.</summary>
    public sealed class ReplayHeader
    {
        public ReplayHeader(string trackId, DateTime recordedAtUtc, float durationSeconds, long score)
        {
            TrackId = trackId ?? throw new ArgumentNullException(nameof(trackId));
            RecordedAtUtc = recordedAtUtc;
            DurationSeconds = durationSeconds;
            Score = score;
        }

        public string TrackId { get; }
        public DateTime RecordedAtUtc { get; }
        public float DurationSeconds { get; }
        public long Score { get; }
    }

    /// <summary>One recorded run. Frames are ordered by time and there is at least one.</summary>
    public sealed class ReplayData
    {
        private readonly ReplayFrame[] _frames;

        public ReplayData(ReplayHeader header, ReplayFrame[] frames)
        {
            Header = header ?? throw new ArgumentNullException(nameof(header));
            _frames = frames ?? throw new ArgumentNullException(nameof(frames));
            if (frames.Length == 0)
            {
                throw new ArgumentException("A replay needs at least one frame.", nameof(frames));
            }

            for (int i = 1; i < frames.Length; i++)
            {
                if (!(frames[i].Time >= frames[i - 1].Time))
                {
                    throw new ArgumentException("Frame " + i + " goes back in time.", nameof(frames));
                }
            }
        }

        public ReplayHeader Header { get; }
        public int FrameCount => _frames.Length;
        public float Duration => _frames[_frames.Length - 1].Time;
        public ref readonly ReplayFrame this[int index] => ref _frames[index];
    }
}
