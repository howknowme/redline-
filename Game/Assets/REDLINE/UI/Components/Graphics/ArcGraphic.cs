using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Circular arc with optional ticks pointing to the center. Angles: 0 is right, 90 is up, drawn clockwise.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class ArcGraphic : MaskableGraphic
    {
        private const float DegreesPerSegment = 4f;

        [SerializeField] private float startAngle = 200f;
        [SerializeField] private float endAngle = -20f;
        [SerializeField, Min(0.5f)] private float thickness = 4f;
        [SerializeField, Min(0)] private int majorTicks;
        [SerializeField, Min(0)] private int minorPerMajor;
        [SerializeField] private float tickLength = 16f;

        public float StartAngle => startAngle;
        public float EndAngle => endAngle;

        public void SetArc(float start, float end, float lineThickness)
        {
            if (Mathf.Approximately(start, startAngle) && Mathf.Approximately(end, endAngle)
                && Mathf.Approximately(lineThickness, thickness))
            {
                return;
            }

            startAngle = start;
            endAngle = end;
            thickness = lineThickness;
            SetVerticesDirty();
        }

        public void SetTicks(int major, int minor, float length)
        {
            majorTicks = major;
            minorPerMajor = minor;
            tickLength = length;
            SetVerticesDirty();
        }

        public static Vector2 Direction(float degrees)
        {
            float radians = degrees * Mathf.Deg2Rad;
            return new Vector2(Mathf.Cos(radians), Mathf.Sin(radians));
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            Rect rect = rectTransform.rect;
            Vector2 center = rect.center;
            float radius = (Mathf.Min(rect.width, rect.height) * 0.5f) - (thickness * 0.5f);
            float sweep = startAngle - endAngle;
            if (radius <= 0f || sweep <= 0f)
            {
                return;
            }

            float feather = canvas != null ? 1f / Mathf.Max(0.01f, canvas.scaleFactor) : 1f;
            int segments = Mathf.Max(1, Mathf.CeilToInt(sweep / DegreesPerSegment));
            Vector2 previous = Direction(startAngle);
            for (int i = 1; i <= segments; i++)
            {
                Vector2 next = Direction(startAngle - (sweep * i / segments));
                MeshLines.Strip(vh, center + (previous * radius), center + (next * radius), previous, next,
                    thickness * 0.5f, feather, color);
                previous = next;
            }

            if (majorTicks <= 0)
            {
                return;
            }

            int steps = majorTicks * (minorPerMajor + 1);
            for (int i = 0; i <= steps; i++)
            {
                bool major = i % (minorPerMajor + 1) == 0;
                Vector2 direction = Direction(startAngle - (sweep * i / steps));
                float length = major ? tickLength : tickLength * 0.5f;
                MeshLines.Add(vh, center + (direction * radius), center + (direction * (radius - length)),
                    major ? 3f : 2f, feather, major ? color : UiTokens.Palette.WithAlpha(color, color.a * 0.6f));
            }
        }
    }
}
