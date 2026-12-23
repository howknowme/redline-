using System;

namespace Redline.Scoring
{
    /// <summary>All tunable scoring coefficients.</summary>
    [Serializable]
    public sealed class ScoringConfig
    {
        public float PointsPerSecond = 220f;

        public float MinSpeedKmh = 25f;
        public float FullSpeedKmh = 120f;
        public float MaxSpeedFactor = 1.6f;

        public float MinAngle = 12f;
        public float FullAngle = 45f;
        /// <summary>Beyond this angle the car is spinning, not drifting.</summary>
        public float SpinAngle = 110f;
        public float MaxAngleFactor = 1.5f;
        /// <summary>Short twitches do not score.</summary>
        public float MinDriftSeconds = 0.3f;

        /// <summary>Extra share at Proximity == 1.</summary>
        public float ProximityBonus = 0.5f;

        public int MaxMultiplier = 8;
        public float SecondsPerMultiplier = 3f;
        /// <summary>Share of one multiplier level granted by a direction change.</summary>
        public float TransitionBonus = 0.5f;
        /// <summary>Time to start the next drift before the combo is banked.</summary>
        public float ComboGraceSeconds = 3f;

        public float LightCollisionChainLoss = 0.25f;
        public float HeavyCollisionPenalty = 500f;

        /// <summary>Drifting without new track progress pays in full only this long (anti-donut).</summary>
        public float FarmGraceSeconds = 4f;
        public float FarmFadeSeconds = 4f;
        /// <summary>Smallest new share of a lap that counts as progress.</summary>
        public float MinProgressStep = 0.002f;
        public bool RequireProgress = true;
    }
}
