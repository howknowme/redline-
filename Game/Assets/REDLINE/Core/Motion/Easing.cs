using System;

namespace Redline.Core.Motion
{
    public enum Ease { Linear = 0, OutQuad, OutCubic, OutQuart, OutBack }

    public static class Easing
    {
        public static float Evaluate(Ease ease, float t)
        {
            t = MathUtil.Clamp01(t);
            float inverse = 1f - t;
            switch (ease)
            {
                case Ease.OutQuad:
                    return 1f - (inverse * inverse);
                case Ease.OutCubic:
                    return 1f - (inverse * inverse * inverse);
                case Ease.OutQuart:
                    return 1f - (inverse * inverse * inverse * inverse);
                case Ease.OutBack:
                    const float overshoot = 1.70158f;
                    float shifted = t - 1f;
                    return 1f + ((overshoot + 1f) * shifted * shifted * shifted) + (overshoot * shifted * shifted);
                case Ease.Linear:
                    return t;
                default:
                    throw new ArgumentOutOfRangeException(nameof(ease), ease, null);
            }
        }
    }
}
