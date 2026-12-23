using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;

namespace Redline.Scoring
{
    /// <summary>
    /// Turns ready-made drift metrics into points. Integrates on a fixed 240 Hz grid over interpolated samples,
    /// so the result does not depend on the frame rate.
    /// </summary>
    public sealed class DriftScoringService : IScoringService
    {
        private const double Step = 1d / 240d;
        /// <summary>A longer hitch is not simulated: the player had no control during it.</summary>
        private const float MaxFrameTime = 0.25f;

        private readonly ScoringConfig _config;

        private DriftSample _previous;
        private bool _hasPrevious;
        private double _pendingTime;

        private double _total;
        private double _chain;
        private double _heat;
        private double _comboTime;
        private double _sinceProgress;
        private float _progressMark;
        private float _progressAtTransition;
        private long _bestDrift;
        private int _maxCombo;
        private bool _isDrifting;

        public DriftScoringService(ScoringConfig config)
        {
            _config = config ?? throw new ArgumentNullException(nameof(config));
            Begin();
        }

        public event Action<ComboEnded>? ComboEnded;

        public ScoreSnapshot Current => new ScoreSnapshot(
            (long)Math.Floor(_total),
            (long)Math.Floor(_chain),
            Multiplier,
            _comboTime > 0d ? MathUtil.Clamp01((float)(_comboTime / _config.ComboGraceSeconds)) : 0f,
            _isDrifting,
            _isDrifting && FarmFactor < 1d);

        private int Multiplier => Math.Min(_config.MaxMultiplier, 1 + (int)Math.Floor(_heat + 1e-6));

        private double FarmFactor
        {
            get
            {
                if (!_config.RequireProgress || _sinceProgress <= _config.FarmGraceSeconds)
                {
                    return 1d;
                }

                double over = _sinceProgress - _config.FarmGraceSeconds;
                return _config.FarmFadeSeconds <= 0f ? 0d : Math.Max(0d, 1d - (over / _config.FarmFadeSeconds));
            }
        }

        public void Begin()
        {
            _previous = default;
            _hasPrevious = false;
            _pendingTime = 0d;
            _total = 0d;
            _bestDrift = 0;
            _maxCombo = 1;
            _progressMark = 0f;
            _progressAtTransition = -1f;
            _sinceProgress = 0d;
            _isDrifting = false;
            ClearChain();
        }

        public void Tick(in DriftSample sample, float deltaTime)
        {
            DriftSample current = Clean(sample);
            if (!_hasPrevious)
            {
                _previous = current;
                _hasPrevious = true;
                _progressMark = current.CheckpointProgress;
            }

            float frame = MathUtil.Clamp(MathUtil.Finite(deltaTime), 0f, MaxFrameTime);
            if (frame <= 0f)
            {
                // Zero-length frames must not swallow a collision or transition edge.
                return;
            }

            // The unsimulated remainder of the last frame lies before the current frame starts.
            double frameStart = -_pendingTime;
            _pendingTime += frame;
            double time = frameStart;
            while (_pendingTime >= Step - 1e-9)
            {
                time += Step;
                _pendingTime -= Step;
                float t = MathUtil.Clamp01((float)(time / frame));
                Integrate(
                    MathUtil.Lerp(_previous.SpeedKmh, current.SpeedKmh, t),
                    MathUtil.Lerp(_previous.DriftAngle, current.DriftAngle, t),
                    MathUtil.Lerp(_previous.DriftDuration, current.DriftDuration, t),
                    MathUtil.Lerp(_previous.Proximity, current.Proximity, t),
                    MathUtil.Lerp(_previous.CheckpointProgress, current.CheckpointProgress, t));
            }

            // Events are edges: a state held for many frames counts once.
            if (current.Transition != TransitionState.None && current.Transition != _previous.Transition)
            {
                AddTransition(current.CheckpointProgress);
            }

            if (current.Collision != CollisionState.None && current.Collision > _previous.Collision)
            {
                ApplyCollision(current.Collision);
            }

            _previous = current;
        }

        public ScoreSummary Finish()
        {
            Bank(ComboEndReason.RunFinished);
            _isDrifting = false;
            return new ScoreSummary((long)Math.Floor(_total), _bestDrift, _maxCombo);
        }

        private void Integrate(float speed, float signedAngle, float duration, float proximity, float progress)
        {
            if (progress >= _progressMark + _config.MinProgressStep)
            {
                _progressMark = progress;
                _sinceProgress = 0d;
            }
            else
            {
                _sinceProgress += Step;
            }

            float angle = Math.Abs(signedAngle);
            _isDrifting = speed >= _config.MinSpeedKmh && angle >= _config.MinAngle && angle <= _config.SpinAngle
                && duration >= _config.MinDriftSeconds;

            double farm = FarmFactor;
            if (_isDrifting && farm > 0d)
            {
                float speedFactor = Math.Min(_config.MaxSpeedFactor, speed / _config.FullSpeedKmh);
                float angleFactor = Math.Min(_config.MaxAngleFactor, angle / _config.FullAngle);
                double rate = _config.PointsPerSecond * speedFactor * angleFactor * (1f + (proximity * _config.ProximityBonus));
                _chain += rate * farm * Step;
                _heat = Math.Min(_config.MaxMultiplier - 1, _heat + (Step / _config.SecondsPerMultiplier * farm));
                _comboTime = _config.ComboGraceSeconds;
                _maxCombo = Math.Max(_maxCombo, Multiplier);
                return;
            }

            if (_comboTime > 0d)
            {
                _comboTime -= Step;
                if (_comboTime <= 0d)
                {
                    Bank(ComboEndReason.TimedOut);
                }
            }
        }

        private void AddTransition(float progress)
        {
            bool moved = !_config.RequireProgress || progress >= _progressAtTransition + _config.MinProgressStep;
            if (_comboTime <= 0d || !moved)
            {
                return;
            }

            _progressAtTransition = progress;
            _heat = Math.Min(_config.MaxMultiplier - 1, _heat + _config.TransitionBonus);
            _maxCombo = Math.Max(_maxCombo, Multiplier);
        }

        private void ApplyCollision(CollisionState collision)
        {
            if (collision == CollisionState.Light)
            {
                _chain *= 1f - _config.LightCollisionChainLoss;
                _heat = Math.Max(0d, _heat - 1d);
                return;
            }

            bool hadCombo = _comboTime > 0d;
            _total = Math.Max(0d, _total - _config.HeavyCollisionPenalty);
            ClearChain();
            if (hadCombo)
            {
                ComboEnded?.Invoke(new ComboEnded(ComboEndReason.HeavyCollision, 0));
            }
        }

        private void Bank(ComboEndReason reason)
        {
            if (_chain <= 0d)
            {
                ClearChain();
                return;
            }

            long points = (long)Math.Floor(Math.Floor(_chain) * Multiplier);
            _total += points;
            _bestDrift = Math.Max(_bestDrift, points);
            ClearChain();
            ComboEnded?.Invoke(new ComboEnded(reason, points));
        }

        private void ClearChain()
        {
            _chain = 0d;
            _heat = 0d;
            _comboTime = 0d;
        }

        private static DriftSample Clean(in DriftSample s) => new DriftSample(
            Math.Max(0f, MathUtil.Finite(s.SpeedKmh)),
            MathUtil.Clamp(MathUtil.Finite(s.DriftAngle), -180f, 180f),
            Math.Max(0f, MathUtil.Finite(s.DriftDuration)),
            s.Collision,
            MathUtil.Clamp01(MathUtil.Finite(s.Proximity)),
            s.Transition,
            MathUtil.Finite(s.CheckpointProgress));
    }
}
