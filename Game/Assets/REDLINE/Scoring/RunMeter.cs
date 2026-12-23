using System;
using Redline.Core;
using Redline.Data;

namespace Redline.Scoring
{
    /// <summary>Accumulates distance, slide time and peak values of one run.</summary>
    internal struct RunMeter
    {
        private double _distance;
        private double _driftSeconds;
        private float _slide;
        private float _longestSlide;
        private float _maxAngle;
        private float _maxSpeed;

        public RunStatistics Result => new RunStatistics(_distance, _driftSeconds, _longestSlide, _maxAngle, _maxSpeed);

        public void Tick(float speedKmh, float driftAngle, bool isDrifting, float deltaTime)
        {
            float speed = Math.Abs(MathUtil.Finite(speedKmh));
            _distance += speed / 3.6d * deltaTime;
            _maxSpeed = Math.Max(_maxSpeed, speed);
            if (!isDrifting)
            {
                _slide = 0f;
                return;
            }

            _slide += deltaTime;
            _driftSeconds += deltaTime;
            _longestSlide = Math.Max(_longestSlide, _slide);
            _maxAngle = Math.Max(_maxAngle, Math.Abs(MathUtil.Finite(driftAngle)));
        }
    }
}
