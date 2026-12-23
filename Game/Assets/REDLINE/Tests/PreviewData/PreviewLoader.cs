using System;
using Redline.Contracts;
using UnityEngine;

namespace Redline.PreviewData
{
    /// <summary>Counts to one in a fixed time, so the loading screen can be checked without assets.</summary>
    public sealed class PreviewLoader : IRunLoader
    {
        private const float Seconds = 1.2f;

        private readonly Action _loaded;

        public PreviewLoader(Action loaded) => _loaded = loaded ?? throw new ArgumentNullException(nameof(loaded));

        public bool IsAvailable => true;
        public RunLoadState State { get; private set; }
        public float Progress { get; private set; }

        public void Begin()
        {
            if (State != RunLoadState.Ready)
            {
                Progress = 0f;
                State = RunLoadState.Loading;
            }
        }

        public void Cancel()
        {
            if (State == RunLoadState.Loading)
            {
                State = RunLoadState.Idle;
            }
        }

        public void Advance(float deltaTime)
        {
            if (State != RunLoadState.Loading)
            {
                return;
            }

            Progress = Mathf.Min(1f, Progress + (deltaTime / Seconds));
            if (Progress >= 1f)
            {
                _loaded();
                State = RunLoadState.Ready;
            }
        }
    }
}
