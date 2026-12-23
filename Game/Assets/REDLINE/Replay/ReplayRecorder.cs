using System;
using System.Collections.Generic;
using Redline.Contracts;
using Redline.Data;

namespace Redline.Replay
{
    /// <summary>Samples the car at a fixed rate. Each frame keeps its real time, so a frame drop does not shift the run.</summary>
    public sealed class ReplayRecorder
    {
        public const float DefaultRate = 30f;
        /// <summary>Protects memory in an endless session: the frames after this moment are not recorded.</summary>
        public const float MaxSeconds = 1200f;

        private readonly float _rate;
        private readonly List<ReplayFrame> _frames = new List<ReplayFrame>(4096);
        private IReplaySource? _source;
        // Double: thousands of short frames would add up a visible error in float.
        private double _time;
        private int _lastSample;

        public ReplayRecorder(float samplesPerSecond = DefaultRate)
        {
            if (!(samplesPerSecond > 0f))
            {
                throw new ArgumentOutOfRangeException(nameof(samplesPerSecond));
            }

            _rate = samplesPerSecond;
        }

        public bool IsRecording => _source != null;
        public int FrameCount => _frames.Count;

        /// <summary>Drops an unfinished recording and captures the first frame.</summary>
        public void Begin(IReplaySource source)
        {
            _source = source ?? throw new ArgumentNullException(nameof(source));
            _frames.Clear();
            _time = 0d;
            _lastSample = 0;
            Capture(_source);
        }

        /// <summary>Called once per simulated frame. Skip the call while the run is paused.</summary>
        public void Tick(float deltaTime)
        {
            if (_source == null || !(deltaTime > 0f) || _time >= MaxSeconds)
            {
                return;
            }

            _time += deltaTime;
            // Stays on the grid; after a long frame the missed samples are skipped.
            int sample = (int)((_time * _rate) + 0.001d);
            if (sample > _lastSample)
            {
                _lastSample = sample;
                Capture(_source);
            }
        }

        public ReplayData Finish(string trackId, long score, DateTime utcNow)
        {
            if (_source == null)
            {
                throw new InvalidOperationException("Nothing is being recorded.");
            }

            if (_frames[_frames.Count - 1].Time < (float)_time)
            {
                Capture(_source);
            }

            _source = null;
            ReplayFrame[] frames = _frames.ToArray();
            _frames.Clear();
            return new ReplayData(new ReplayHeader(trackId, utcNow, (float)_time, score), frames);
        }

        public void Cancel()
        {
            _source = null;
            _frames.Clear();
        }

        private void Capture(IReplaySource source)
        {
            source.Capture(out ReplayState state);
            _frames.Add(new ReplayFrame((float)_time, state));
        }
    }
}
