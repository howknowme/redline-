using System;
using Redline.Core;
using Redline.Data;

namespace Redline.Replay
{
    /// <summary>Playback clock: play, pause, seek and speed. The owner applies <see cref="Current"/> to a car.</summary>
    public sealed class ReplayPlayer
    {
        public const float MinSpeed = 0.1f;
        public const float MaxSpeed = 4f;

        private readonly ReplayCursor _cursor;
        private float _speed = 1f;

        public ReplayPlayer(ReplayData data)
        {
            _cursor = new ReplayCursor(data);
            Duration = data.Duration;
            Current = _cursor.At(0f);
        }

        /// <summary>The end was reached by playing, not by seeking.</summary>
        public event Action? Finished;

        public ReplayState Current { get; private set; }
        public bool IsPlaying { get; private set; }
        public float Position { get; private set; }
        public float Duration { get; }

        public float Speed
        {
            get => _speed;
            set => _speed = MathUtil.Clamp(MathUtil.Finite(value, 1f), MinSpeed, MaxSpeed);
        }

        /// <summary>Starts again from the beginning when the end was reached.</summary>
        public void Play()
        {
            if (Position >= Duration)
            {
                Seek(0f);
            }

            IsPlaying = true;
        }

        public void Pause() => IsPlaying = false;

        /// <summary>Works both while playing and while paused.</summary>
        public void Seek(float seconds)
        {
            Position = MathUtil.Clamp(MathUtil.Finite(seconds), 0f, Duration);
            Current = _cursor.At(Position);
        }

        /// <param name="deltaTime">Real time of the frame. The speed is applied here.</param>
        public void Tick(float deltaTime)
        {
            if (!IsPlaying || !(deltaTime > 0f))
            {
                return;
            }

            Seek(Position + (deltaTime * _speed));
            if (Position >= Duration)
            {
                IsPlaying = false;
                Finished?.Invoke();
            }
        }
    }
}
