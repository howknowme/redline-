using System;
using System.Collections.Generic;
using NUnit.Framework;
using Redline.Contracts;
using Redline.Data;
using Redline.Scoring;

namespace Redline.Tests
{
    public sealed class ScoringTests
    {
        private static DriftSample Drift(float progress, float speed = 100f, float angle = 40f, float duration = 5f,
            CollisionState collision = CollisionState.None, TransitionState transition = TransitionState.None,
            float proximity = 0f) =>
            new DriftSample(speed, angle, duration, collision, proximity, transition, progress);

        private static DriftScoringService Create() => new DriftScoringService(new ScoringConfig());

        /// <summary>Drives a steady drift with track progress.</summary>
        private static void Run(DriftScoringService scoring, float seconds, float fps, float from = 0f, float angle = 40f)
        {
            int frames = (int)Math.Round(seconds * fps);
            for (int i = 0; i <= frames; i++)
            {
                scoring.Tick(Drift(from + (i / fps / 60f), angle: angle), i == 0 ? 0f : 1f / fps);
            }
        }

        private static ScoreSummary Simulate(Func<double, DriftSample> signal, double seconds, Func<int, double> frameTime)
        {
            DriftScoringService scoring = Create();
            double time = 0d;
            scoring.Tick(signal(0d), 0f);
            for (int frame = 0; time < seconds - 1e-9; frame++)
            {
                double step = Math.Min(frameTime(frame), seconds - time);
                time += step;
                scoring.Tick(signal(time), (float)step);
            }

            return scoring.Finish();
        }

        private static DriftSample LinkedDrifts(double time)
        {
            // Two linked slides, a straight, then the cycle repeats.
            double phase = time % 10d;
            float angle = phase < 4d ? (float)(45d * Math.Sin(phase / 4d * Math.PI))
                : phase < 8d ? (float)(-40d * Math.Sin((phase - 4d) / 4d * Math.PI)) : 0f;
            float duration = phase < 8d ? (float)phase : 0f;
            TransitionState transition = phase >= 4d && phase < 4.2d ? TransitionState.LeftToRight : TransitionState.None;
            return new DriftSample((float)(90d + (25d * Math.Sin(time * 0.7d))), angle, duration, CollisionState.None,
                0.5f, transition, (float)(time / 60d));
        }

        [Test]
        public void SameSignalGivesSameScoreAt30_60_120Fps()
        {
            ScoreSummary at30 = Simulate(LinkedDrifts, 30d, _ => 1d / 30d);
            ScoreSummary at60 = Simulate(LinkedDrifts, 30d, _ => 1d / 60d);
            ScoreSummary at120 = Simulate(LinkedDrifts, 30d, _ => 1d / 120d);

            Assert.That(at120.TotalScore, Is.GreaterThan(1000));
            Assert.That(at30.TotalScore, Is.EqualTo(at120.TotalScore).Within(0.5).Percent);
            Assert.That(at60.TotalScore, Is.EqualTo(at120.TotalScore).Within(0.5).Percent);
            Assert.That(at30.MaxCombo, Is.EqualTo(at120.MaxCombo));
            Assert.That(at60.MaxCombo, Is.EqualTo(at120.MaxCombo));
        }

        [Test]
        public void UnevenFrameTimesDoNotChangeScore()
        {
            double[] frames = { 0.004, 0.033, 0.011, 0.05, 0.007, 0.02 };
            ScoreSummary uneven = Simulate(LinkedDrifts, 30d, i => frames[i % frames.Length]);
            ScoreSummary steady = Simulate(LinkedDrifts, 30d, _ => 1d / 120d);
            Assert.That(uneven.TotalScore, Is.EqualTo(steady.TotalScore).Within(0.5).Percent);
        }

        [Test]
        public void ConstantDriftIsExactlyEqualAcrossFps()
        {
            var totals = new List<long>();
            foreach (float fps in new[] { 30f, 60f, 120f })
            {
                DriftScoringService scoring = Create();
                Run(scoring, 6f, fps);
                totals.Add(scoring.Finish().TotalScore);
            }

            Assert.That(totals[0], Is.EqualTo(totals[2]).Within(2));
            Assert.That(totals[1], Is.EqualTo(totals[2]).Within(2));
        }

        [Test]
        public void StraightDrivingScoresNothing()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 5f, 60f, angle: 3f);
            Assert.That(scoring.Current.HasCombo, Is.False);
            Assert.That(scoring.Finish().TotalScore, Is.Zero);
        }

        [Test]
        public void SpinAndLowSpeedDoNotScore()
        {
            DriftScoringService spin = Create();
            Run(spin, 3f, 60f, angle: 160f);
            Assert.That(spin.Finish().TotalScore, Is.Zero);

            DriftScoringService slow = Create();
            for (int i = 0; i < 180; i++)
            {
                slow.Tick(Drift(i / 3600f, speed: 10f), 1f / 60f);
            }

            Assert.That(slow.Finish().TotalScore, Is.Zero);
        }

        [Test]
        public void MultiplierGrowsAndIsCapped()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 3.1f, 60f);
            Assert.That(scoring.Current.Multiplier, Is.EqualTo(2));
            Run(scoring, 60f, 60f, 3.1f / 60f);
            Assert.That(scoring.Current.Multiplier, Is.EqualTo(new ScoringConfig().MaxMultiplier));
        }

        [Test]
        public void ComboDrainsSmoothlyAndIsBankedWithMultiplier()
        {
            DriftScoringService scoring = Create();
            var ended = new List<ComboEnded>();
            scoring.ComboEnded += ended.Add;
            Run(scoring, 4f, 60f);
            ScoreSnapshot during = scoring.Current;
            Assert.That(during.ComboTime01, Is.EqualTo(1f).Within(0.02f));

            float previous = 1f;
            for (int i = 0; i < 170; i++)
            {
                scoring.Tick(Drift(4f / 60f, angle: 0f, duration: 0f), 1f / 60f);
                Assert.That(scoring.Current.ComboTime01, Is.LessThanOrEqualTo(previous));
                Assert.That(previous - scoring.Current.ComboTime01, Is.LessThan(0.02f));
                previous = scoring.Current.ComboTime01;
            }

            Assert.That(ended, Is.Empty);
            for (int i = 0; i < 20; i++)
            {
                scoring.Tick(Drift(4f / 60f, angle: 0f, duration: 0f), 1f / 60f);
            }

            Assert.That(ended, Has.Count.EqualTo(1));
            Assert.That(ended[0].Reason, Is.EqualTo(ComboEndReason.TimedOut));
            Assert.That(ended[0].BankedPoints, Is.EqualTo(during.Chain * during.Multiplier).Within(10));
            Assert.That(scoring.Current.Total, Is.EqualTo(ended[0].BankedPoints));
            Assert.That(scoring.Current.Multiplier, Is.EqualTo(1));
        }

        [Test]
        public void NextDriftWithinGraceContinuesCombo()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 4f, 60f);
            for (int i = 0; i < 60; i++)
            {
                scoring.Tick(Drift(4f / 60f, angle: 0f, duration: 0f), 1f / 60f);
            }

            long chain = scoring.Current.Chain;
            Run(scoring, 1f, 60f, 4.1f / 60f);
            Assert.That(scoring.Current.Chain, Is.GreaterThan(chain));
            Assert.That(scoring.Current.ComboTime01, Is.EqualTo(1f).Within(0.02f));
        }

        [Test]
        public void HeavyCollisionLosesComboAndCostsPointsOnce()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 5f, 60f);
            for (int i = 0; i < 200; i++)
            {
                scoring.Tick(Drift(5f / 60f, angle: 0f, duration: 0f), 1f / 60f);
            }

            long total = scoring.Current.Total;
            Run(scoring, 2f, 60f, 6f / 60f);
            for (int i = 0; i < 30; i++)
            {
                scoring.Tick(Drift(8f / 60f, collision: CollisionState.Heavy, angle: 0f), 1f / 60f);
            }

            Assert.That(scoring.Current.Total, Is.EqualTo(total - 500));
            Assert.That(scoring.Current.HasCombo, Is.False);
        }

        [Test]
        public void LightCollisionKeepsPartOfCombo()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 7f, 60f);
            ScoreSnapshot before = scoring.Current;
            scoring.Tick(Drift(7f / 60f, collision: CollisionState.Light, angle: 0f), 0.0001f);
            Assert.That(scoring.Current.Chain, Is.EqualTo(before.Chain * 0.75).Within(3));
            Assert.That(scoring.Current.Multiplier, Is.EqualTo(before.Multiplier - 1));
        }

        [Test]
        public void ScoreNeverBecomesNegative()
        {
            DriftScoringService scoring = Create();
            scoring.Tick(Drift(0f, angle: 0f), 0.01f);
            scoring.Tick(Drift(0f, collision: CollisionState.Heavy), 0.01f);
            Assert.That(scoring.Finish().TotalScore, Is.Zero);
        }

        [Test]
        public void DonutsWithoutProgressStopPaying()
        {
            DriftScoringService scoring = Create();
            for (int i = 0; i < 60 * 9; i++)
            {
                scoring.Tick(Drift(0.3f), 1f / 60f);
            }

            long afterFade = scoring.Current.Chain;
            for (int i = 0; i < 60; i++)
            {
                scoring.Tick(Drift(0.3f), 1f / 60f);
            }

            Assert.That(scoring.Current.Chain, Is.EqualTo(afterFade));
            for (int i = 0; i < 60 * 600; i++)
            {
                scoring.Tick(Drift(0.3f), 1f / 60f);
            }

            long total = scoring.Finish().TotalScore;
            for (int i = 0; i < 60 * 600; i++)
            {
                scoring.Tick(Drift(0.3f), 1f / 60f);
            }

            Assert.That(scoring.Finish().TotalScore, Is.EqualTo(total), "Ten more minutes of donuts must not pay.");
        }

        [Test]
        public void DrivingBackAndForthIsNotProgress()
        {
            DriftScoringService scoring = Create();
            for (int i = 0; i < 60 * 12; i++)
            {
                float progress = 0.3f + (0.01f * (float)Math.Sin(i * 0.05));
                scoring.Tick(Drift(progress), 1f / 60f);
            }

            Assert.That(scoring.Current.IsFarmLimited || !scoring.Current.HasCombo, Is.True);
        }

        [Test]
        public void TransitionRaisesMultiplierOnceAndNeedsProgress()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 2.5f, 60f);
            Assert.That(scoring.Current.Multiplier, Is.EqualTo(1));
            for (int i = 0; i < 10; i++)
            {
                scoring.Tick(Drift(2.5f / 60f, transition: TransitionState.LeftToRight), 0.001f);
            }

            Assert.That(scoring.Current.Multiplier, Is.EqualTo(2));
            for (int i = 0; i < 40; i++)
            {
                TransitionState state = i % 2 == 0 ? TransitionState.RightToLeft : TransitionState.LeftToRight;
                scoring.Tick(Drift(2.5f / 60f, transition: state), 0.001f);
            }

            Assert.That(scoring.Current.Multiplier, Is.EqualTo(2), "Swinging on one spot must not raise the multiplier.");
        }

        [Test]
        public void DamagedTelemetryIsIgnored()
        {
            DriftScoringService scoring = Create();
            scoring.Tick(new DriftSample(float.NaN, float.PositiveInfinity, float.NaN, CollisionState.None, float.NaN,
                TransitionState.None, float.NaN), 0.016f);
            scoring.Tick(Drift(0f), float.NaN);
            scoring.Tick(Drift(0f), -1f);
            Assert.That(scoring.Finish().TotalScore, Is.Zero);
        }

        [Test]
        public void ZeroLengthFrameDoesNotSwallowCollision()
        {
            DriftScoringService scoring = Create();
            Run(scoring, 5f, 60f);
            scoring.Tick(Drift(5f / 60f, collision: CollisionState.Heavy), 0f);
            scoring.Tick(Drift(5f / 60f, collision: CollisionState.Heavy), 0.016f);
            Assert.That(scoring.Current.HasCombo, Is.False);
        }

        [Test]
        public void ProximityPaysMore()
        {
            DriftScoringService far = Create();
            DriftScoringService near = Create();
            for (int i = 0; i < 120; i++)
            {
                far.Tick(Drift(i / 3600f), 1f / 60f);
                near.Tick(Drift(i / 3600f, proximity: 1f), 1f / 60f);
            }

            Assert.That(near.Current.Chain, Is.EqualTo(far.Current.Chain * 1.5).Within(3));
        }
    }
}
