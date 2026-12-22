using System.Collections.Generic;
using Redline.Data;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Line through a list of points: track outline, check mark, technical marks.</summary>
    [RequireComponent(typeof(CanvasRenderer))]
    public sealed class PolylineGraphic : MaskableGraphic
    {
        private const float MiterLimit = 2.5f;

        [SerializeField, Min(0.5f)] private float thickness = 4f;
        [SerializeField] private bool closed;
        [Tooltip("Points in 0..1 of the rectangle.")]
        [SerializeField] private List<Vector2> points = new List<Vector2>();

        public float Thickness
        {
            get => thickness;
            set { thickness = Mathf.Max(0.5f, value); SetVerticesDirty(); }
        }

        public int PointCount => points.Count;

        public void SetPoints(IReadOnlyList<Vector2> normalized, bool isClosed)
        {
            points.Clear();
            points.AddRange(normalized);
            closed = isClosed;
            SetVerticesDirty();
        }

        /// <summary>Fits a track projection into the rectangle keeping its proportions.</summary>
        public void SetTrack(IReadOnlyList<TrackPoint> track, bool isClosed)
        {
            points.Clear();
            closed = isClosed;
            if (track.Count >= 2)
            {
                float minX = float.MaxValue, minY = float.MaxValue, maxX = float.MinValue, maxY = float.MinValue;
                for (int i = 0; i < track.Count; i++)
                {
                    minX = Mathf.Min(minX, track[i].X);
                    maxX = Mathf.Max(maxX, track[i].X);
                    minY = Mathf.Min(minY, track[i].Y);
                    maxY = Mathf.Max(maxY, track[i].Y);
                }

                Vector2 size = rectTransform.rect.size;
                float scale = Mathf.Min(size.x / Mathf.Max(0.0001f, maxX - minX), size.y / Mathf.Max(0.0001f, maxY - minY));
                for (int i = 0; i < track.Count; i++)
                {
                    points.Add(new Vector2(
                        0.5f + ((track[i].X - ((minX + maxX) * 0.5f)) * scale / size.x),
                        0.5f + ((track[i].Y - ((minY + maxY) * 0.5f)) * scale / size.y)));
                }
            }

            SetVerticesDirty();
        }

        /// <summary>Local position of a point, used for the start marker.</summary>
        public Vector2 GetLocalPoint(int index)
        {
            Rect rect = rectTransform.rect;
            return new Vector2(rect.xMin + (points[index].x * rect.width), rect.yMin + (points[index].y * rect.height));
        }

        protected override void OnPopulateMesh(VertexHelper vh)
        {
            vh.Clear();
            int count = points.Count;
            if (count < 2)
            {
                return;
            }

            float feather = canvas != null ? 1f / Mathf.Max(0.01f, canvas.scaleFactor) : 1f;
            int segments = closed ? count : count - 1;
            for (int i = 0; i < segments; i++)
            {
                int next = (i + 1) % count;
                MeshLines.Strip(vh, GetLocalPoint(i), GetLocalPoint(next), JointNormal(i), JointNormal(next),
                    thickness * 0.5f, feather, color);
            }
        }

        private Vector2 JointNormal(int index)
        {
            int count = points.Count;
            bool hasPrevious = closed || index > 0;
            bool hasNext = closed || index < count - 1;
            Vector2 current = GetLocalPoint(index);
            Vector2 previous = hasPrevious ? Normal(GetLocalPoint((index + count - 1) % count), current) : Vector2.zero;
            Vector2 next = hasNext ? Normal(current, GetLocalPoint((index + 1) % count)) : Vector2.zero;
            if (!hasPrevious)
            {
                return next;
            }

            if (!hasNext)
            {
                return previous;
            }

            Vector2 joint = (previous + next).normalized;
            float projection = Vector2.Dot(joint, previous);
            return projection < 1f / MiterLimit ? joint * MiterLimit : joint / projection;
        }

        private static Vector2 Normal(Vector2 from, Vector2 to)
        {
            Vector2 direction = (to - from).normalized;
            return new Vector2(-direction.y, direction.x);
        }
    }
}
