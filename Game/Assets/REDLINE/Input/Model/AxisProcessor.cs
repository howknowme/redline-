using System;
using Redline.Core;

namespace Redline.Input.Model
{
    public static class AxisProcessor
    {
        /// <summary>Signed axis: dead zone, rescale to full range, response curve, sensitivity, limit.</summary>
        public static float Signed(float raw, float deadZone, float linearity, float sensitivity)
        {
            float value = MathUtil.Clamp(MathUtil.Finite(raw), -1f, 1f);
            float magnitude = Unsigned(Math.Abs(value), deadZone);
            float shaped = (float)Math.Pow(magnitude, Math.Max(1f, linearity)) * sensitivity;
            return Math.Sign(value) * MathUtil.Clamp01(shaped);
        }

        /// <summary>Pedal or trigger: dead zone and rescale.</summary>
        public static float Unsigned(float raw, float deadZone)
        {
            float value = MathUtil.Clamp01(MathUtil.Finite(raw));
            float zone = MathUtil.Clamp(deadZone, 0f, 0.95f);
            return value <= zone ? 0f : (value - zone) / (1f - zone);
        }

        /// <summary>Maps physical wheel rotation to steering input, for example 900° lock-to-lock.</summary>
        public static float Wheel(float raw, float deviceRangeDegrees, float wantedRangeDegrees)
        {
            float range = Math.Max(1f, wantedRangeDegrees);
            return MathUtil.Clamp(MathUtil.Finite(raw) * deviceRangeDegrees / range, -1f, 1f);
        }
    }

    /// <summary>Turns digital key steering into a rate-limited axis. Time based, so independent of FPS.</summary>
    public sealed class KeyboardSteering
    {
        private const float TurnPerSecond = 3.2f;
        private const float ReturnPerSecond = 5f;

        public float Value { get; private set; }

        public float Tick(float target, float sensitivity, float deltaTime)
        {
            target = MathUtil.Clamp(MathUtil.Finite(target), -1f, 1f);
            bool returning = target == 0f || (Value != 0f && Math.Sign(target) != Math.Sign(Value));
            float rate = (returning ? ReturnPerSecond : TurnPerSecond) * Math.Max(0.01f, sensitivity);
            float delta = MathUtil.Clamp(target - Value, -rate * deltaTime, rate * deltaTime);
            Value += delta;
            return Value;
        }

        public void Reset() => Value = 0f;
    }
}
