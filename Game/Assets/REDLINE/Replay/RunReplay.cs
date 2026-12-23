using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;

namespace Redline.Replay
{
    /// <summary>Distance and angle between the player and the ghost: the basis of tandem scoring.</summary>
    public readonly struct TandemGap
    {
        public TandemGap(in ReplayState player, in ReplayState ghost)
        {
            float x = ghost.X - player.X;
            float y = ghost.Y - player.Y;
            float z = ghost.Z - player.Z;
            DistanceMeters = (float)Math.Sqrt((x * x) + (y * y) + (z * z));
            AngleDifference = Math.Abs(ghost.DriftAngle - player.DriftAngle);
        }

        public float DistanceMeters { get; }
        /// <summary>Difference of the slip angles in degrees. 0 is a perfect copy of the slide.</summary>
        public float AngleDifference { get; }
    }

    /// <summary>Records the current run and leads the ghost of the best run on the same clock.</summary>
    public sealed class RunReplay
    {
        private readonly RuntimeSystems _systems;
        private readonly IReplayStorage _storage;
        private readonly Func<DateTime> _utcNow;
        private readonly ReplayRecorder _recorder = new ReplayRecorder();
        private ReplayCursor? _ghost;
        private double _time;

        public RunReplay(RuntimeSystems systems, IReplayStorage storage, Func<DateTime> utcNow)
        {
            _systems = systems ?? throw new ArgumentNullException(nameof(systems));
            _storage = storage ?? throw new ArgumentNullException(nameof(storage));
            _utcNow = utcNow ?? throw new ArgumentNullException(nameof(utcNow));
        }

        /// <summary>Player setting. Takes effect at the next start.</summary>
        public bool GhostEnabled { get; set; } = true;
        /// <summary>Positive: the ghost leads by this many seconds. Negative: it chases.</summary>
        public float GhostLeadSeconds { get; set; }
        public bool HasGhost => _ghost != null;
        /// <summary>Null without a ghost.</summary>
        public TandemGap? Gap { get; private set; }
        /// <summary>The run finished last, also when it could not be written.</summary>
        public ReplayData? Last { get; private set; }

        /// <summary>Does nothing while no recordable car is connected.</summary>
        public void Begin()
        {
            Stop();
            if (!_systems.ReplaySource.IsAvailable)
            {
                return;
            }

            _time = 0d;
            _recorder.Begin(_systems.ReplaySource);
            if (GhostEnabled && _systems.Ghost.IsAvailable)
            {
                ReplayData? best = _storage.LoadBest(_systems.Track.TrackId);
                _ghost = best == null ? null : new ReplayCursor(best);
                _systems.Ghost.SetVisible(_ghost != null);
                MoveGhost();
            }
        }

        public void Tick(float deltaTime)
        {
            if (!_recorder.IsRecording)
            {
                return;
            }

            _time += Math.Max(0f, deltaTime);
            _recorder.Tick(deltaTime);
            MoveGhost();
        }

        /// <returns>False when a recording exists but could not be stored.</returns>
        public bool Complete(RunResult result)
        {
            if (result == null)
            {
                throw new ArgumentNullException(nameof(result));
            }

            if (!_recorder.IsRecording)
            {
                return true;
            }

            Last = _recorder.Finish(result.TrackId, result.TotalScore, _utcNow());
            Stop();
            return _storage.Save(Last);
        }

        /// <summary>The run was left without a result.</summary>
        public void Stop()
        {
            _recorder.Cancel();
            Gap = null;
            if (_ghost != null)
            {
                _ghost = null;
                _systems.Ghost.SetVisible(false);
            }
        }

        private void MoveGhost()
        {
            if (_ghost == null)
            {
                return;
            }

            ReplayState ghost = _ghost.At((float)_time + GhostLeadSeconds);
            _systems.Ghost.Apply(ghost);
            _systems.ReplaySource.Capture(out ReplayState player);
            Gap = new TandemGap(player, ghost);
        }
    }
}
