using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>
    /// Parallelogram with an optional horizontal gradient or outline. Edges are feathered by one pixel,
    /// because an overlay canvas has no MSAA. With zero skew it is a plain gradient rectangle.
    /// </summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class SkewedGraphic : MaskableGraphic
    {
        [SerializeField, Range(-1f, 1f)] private float skew;
        [SerializeField, Min(0f)] private float outline;
        [SerializeField] private Color endColor = Color.white;
        [SerializeField] private bool useGradient;

        public float Skew
        {
            get => skew;
            set { skew = value; SetVerticesDirty(); }
        }

        /// <summary>Outline thickness. 0 fills the shape.</summary>
        public float Outline
        {
            get => outline;
            set { outline = Mathf.Max(0f, value); SetVerticesDirty(); }
        }

        public void SetGradient(Color start, Color end)
        {
            useGradient = true;
            endColor = end;
            color = start;
            SetVerticesDirty();
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            Rect rect = GetPixelAdjustedRect();
            if (rect.width <= 0f || rect.height <= 0f)
            {
                return;
            }

            float offset = rect.height * skew * 0.5f;
            var bottomLeft = new Vector2(rect.xMin - offset, rect.yMin);
            var topLeft = new Vector2(rect.xMin + offset, rect.yMax);
            var topRight = new Vector2(rect.xMax + offset, rect.yMax);
            var bottomRight = new Vector2(rect.xMax - offset, rect.yMin);
            float feather = MeshLines.PixelSize(canvas);

            if (outline > 0f)
            {
                Vector2 side = Normal(bottomLeft, topLeft);
                Vector2 top = Normal(topLeft, topRight);
                Vector2 rising = Joint(side, top);
                Vector2 falling = Joint(top, -side);
                AddLine(vh, bottomLeft, topLeft, -falling, rising, feather);
                AddLine(vh, topLeft, topRight, rising, falling, feather);
                AddLine(vh, topRight, bottomRight, falling, -rising, feather);
                AddLine(vh, bottomRight, bottomLeft, -rising, -falling, feather);
                return;
            }

            Color end = useGradient ? endColor : color;
            AddQuad(vh, bottomLeft, topLeft, topRight, bottomRight, color, color, end, end);
            if (Mathf.Approximately(skew, 0f))
            {
                return;
            }

            // Only the slanted sides need smoothing; horizontal edges are pixel aligned.
            var shift = new Vector2(feather, 0f);
            Color startClear = UiTokens.Palette.WithAlpha(color, 0f);
            Color endClear = UiTokens.Palette.WithAlpha(end, 0f);
            AddQuad(vh, bottomLeft - shift, topLeft - shift, topLeft, bottomLeft, startClear, startClear, color, color);
            AddQuad(vh, bottomRight, topRight, topRight + shift, bottomRight + shift, end, end, endClear, endClear);
        }

        private void AddLine(VertexHelper vh, Vector2 from, Vector2 to, Vector2 fromJoint, Vector2 toJoint, float feather) =>
            MeshLines.Strip(vh, from, to, fromJoint, toJoint, outline * 0.5f, feather, color);

        private static Vector2 Normal(Vector2 from, Vector2 to)
        {
            Vector2 direction = (to - from).normalized;
            return new Vector2(-direction.y, direction.x);
        }

        /// <summary>Mitre between two edges, so the corners stay sharp and closed.</summary>
        private static Vector2 Joint(Vector2 a, Vector2 b)
        {
            Vector2 middle = (a + b).normalized;
            return middle / Mathf.Max(0.3f, Vector2.Dot(middle, a));
        }

        private static void AddQuad(VertexHelper vh, Vector2 a, Vector2 b, Vector2 c, Vector2 d,
            Color colorA, Color colorB, Color colorC, Color colorD)
        {
            int start = vh.currentVertCount;
            vh.AddVert(a, colorA, Vector2.zero);
            vh.AddVert(b, colorB, Vector2.up);
            vh.AddVert(c, colorC, Vector2.one);
            vh.AddVert(d, colorD, Vector2.right);
            vh.AddTriangle(start, start + 1, start + 2);
            vh.AddTriangle(start + 2, start + 3, start);
        }
    }
}
