using System;

namespace Redline.Core
{
    public static class MathUtil
    {
        public static float Clamp(float value, float min, float max) => value < min ? min : value > max ? max : value;

        public static float Clamp01(float value) => Clamp(value, 0f, 1f);

        public static float Lerp(float from, float to, float t) => from + ((to - from) * t);

        public static bool IsFinite(float value) => !float.IsNaN(value) && !float.IsInfinity(value);

        /// <summary>Replaces NaN and infinity coming from external simulation or files.</summary>
        public static float Finite(float value, float fallback = 0f) => IsFinite(value) ? value : fallback;

        /// <summary>Clamps and snaps to a step grid without accumulating binary noise.</summary>
        public static float Snap(float value, float min, float max, float step)
        {
            float clamped = Clamp(value, min, max);
            if (step <= 0f)
            {
                return clamped;
            }

            double steps = Math.Round((clamped - (double)min) / step, MidpointRounding.AwayFromZero);
            double snapped = Math.Round(min + (steps * step), 4);
            return Clamp((float)snapped, min, max);
        }
    }
}
