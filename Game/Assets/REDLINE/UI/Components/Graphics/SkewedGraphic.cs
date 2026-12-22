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
            float feather = canvas != null ? 1f / Mathf.Max(0.01f, canvas.scaleFactor) : 1f;

            if (outline > 0f)
            {
                AddLine(vh, bottomLeft, topLeft, feather);
                AddLine(vh, topLeft, topRight, feather);
                AddLine(vh, topRight, bottomRight, feather);
                AddLine(vh, bottomRight, bottomLeft, feather);
                return;
            }

            Color end = useGradient ? endColor * new Color(1f, 1f, 1f, color.a) : color;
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

        private void AddLine(VertexHelper vh, Vector2 from, Vector2 to, float feather) =>
            MeshLines.Add(vh, from, to, outline, feather, color);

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
