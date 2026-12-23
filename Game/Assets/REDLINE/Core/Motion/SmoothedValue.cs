using System;

namespace Redline.Core.Motion
{
    /// <summary>Follows a changing signal without overshoot. The result does not depend on the frame rate.</summary>
    public struct SmoothedValue
    {
        private bool _hasValue;

        public float Value { get; private set; }

        /// <param name="rate">Response rate, 1/s. The gap shrinks to 37% in 1/rate seconds.</param>
        public float Tick(float target, float rate, float deltaTime)
        {
            target = MathUtil.Finite(target);
            Value = _hasValue ? MathUtil.Lerp(Value, target, 1f - (float)Math.Exp(-rate * Math.Max(0f, deltaTime))) : target;
            _hasValue = true;
            return Value;
        }

        /// <summary>The next target is taken at once, for example after a restart.</summary>
        public void Reset() => _hasValue = false;
    }
}
