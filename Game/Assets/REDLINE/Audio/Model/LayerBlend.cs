using System;
using System.Collections.Generic;
using Redline.Core;

namespace Redline.Audio.Model
{
    /// <summary>Mixing rules shared by all layered sounds.</summary>
    public static class LayerBlend
    {
        /// <summary>
        /// Splits the volume between the two layers around the value. The sum of squares stays 1, so the loudness
        /// does not dip in the middle of a transition.
        /// </summary>
        /// <param name="centers">Values the layers were recorded at, in ascending order.</param>
        public static void Crossfade(IReadOnlyList<float> centers, float value, float[] gains)
        {
            Array.Clear(gains, 0, gains.Length);
            int last = centers.Count - 1;
            if (last < 0)
            {
                return;
            }

            if (value <= centers[0])
            {
                gains[0] = 1f;
                return;
            }

            for (int i = 0; i < last; i++)
            {
                if (value < centers[i + 1])
                {
                    float t = (value - centers[i]) / (centers[i + 1] - centers[i]);
                    gains[i] = FadeOut(t);
                    gains[i + 1] = FadeIn(t);
                    return;
                }
            }

            gains[last] = 1f;
        }

        public static float FadeIn(float t) => (float)Math.Sin(MathUtil.Clamp01(t) * Math.PI * 0.5);

        public static float FadeOut(float t) => FadeIn(1f - MathUtil.Clamp01(t));

        /// <summary>Playback speed that moves a recording to the current engine speed.</summary>
        public static float Pitch(float value, float center) => center > 0f ? MathUtil.Clamp(value / center, 0.5f, 2f) : 1f;

        /// <summary>0 below the first value, 1 above the second, linear between.</summary>
        public static float Ramp(float value, float from, float to) => MathUtil.Clamp01((value - from) / (to - from));
    }
}
