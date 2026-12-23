using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Antialiased line segments for procedural UI meshes.</summary>
    internal static class MeshLines
    {
        /// <summary>Size of one screen pixel in canvas units.</summary>
        public static float PixelSize(Canvas canvas) =>
            canvas != null ? 1f / Mathf.Max(0.01f, canvas.rootCanvas.scaleFactor) : 1f;

        /// <summary>Adds a solid core with a transparent feather on both sides.</summary>
        public static void Add(VertexHelper vh, Vector2 from, Vector2 to, float thickness, float feather, Color color)
        {
            Vector2 direction = to - from;
            float length = direction.magnitude;
            if (length < 0.001f)
            {
                return;
            }

            direction /= length;
            var normal = new Vector2(-direction.y, direction.x);
            Strip(vh, from, to, normal, normal, thickness * 0.5f, feather, color);
        }

        /// <summary>Segment whose ends follow given normals, so neighbouring segments join without gaps.</summary>
        public static void Strip(VertexHelper vh, Vector2 from, Vector2 to, Vector2 fromNormal, Vector2 toNormal,
            float half, float feather, Color color)
        {
            Color clear = UiTokens.Palette.WithAlpha(color, 0f);
            int start = vh.currentVertCount;
            AddRow(vh, from, fromNormal, half, feather, color, clear);
            AddRow(vh, to, toNormal, half, feather, color, clear);
            for (int i = 0; i < 3; i++)
            {
                vh.AddTriangle(start + i, start + i + 4, start + i + 5);
                vh.AddTriangle(start + i + 5, start + i + 1, start + i);
            }
        }

        private static void AddRow(VertexHelper vh, Vector2 point, Vector2 normal, float half, float feather,
            Color color, Color clear)
        {
            vh.AddVert(point + (normal * (half + feather)), clear, Vector2.zero);
            vh.AddVert(point + (normal * half), color, Vector2.zero);
            vh.AddVert(point - (normal * half), color, Vector2.zero);
            vh.AddVert(point - (normal * (half + feather)), clear, Vector2.zero);
        }
    }
}
