using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using SkiaSharp;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace HeadlessPreview
{
    /// <summary>Draws the open scene: the project's own meshes with vertex colors, and text with the real fonts.</summary>
    internal static class CanvasPainter
    {
        private static readonly List<(Transform Target, float Alpha)> Popups = new List<(Transform, float)>();

        public static void Save(string path)
        {
            using var surface = SKSurface.Create(new SKImageInfo(Screen.width, Screen.height));
            SKCanvas canvas = surface.Canvas;
            Camera camera = World.Roots.Select(r => r.GetComponentInChildren<Camera>()).FirstOrDefault(c => c != null);
            canvas.Clear(ToSkia(camera != null ? camera.backgroundColor : Color.black, 1f));
            // Unity's Y axis points up.
            canvas.Translate(0f, Screen.height);
            canvas.Scale(1f, -1f);
            foreach (GameObject root in World.Roots)
            {
                if (root.GetComponent<Canvas>() != null)
                {
                    Draw(canvas, root.transform, 1f);
                }
            }

            // Canvases with their own sorting are drawn above everything and are not cut by parent masks.
            (Transform Target, float Alpha)[] popups = Popups.ToArray();
            Popups.Clear();
            foreach ((Transform target, float alpha) in popups)
            {
                Draw(canvas, target, alpha, true);
            }

            Directory.CreateDirectory(Path.GetDirectoryName(path));
            using SKImage image = surface.Snapshot();
            using SKData data = image.Encode(SKEncodedImageFormat.Png, 100);
            using FileStream stream = File.Create(path);
            data.SaveTo(stream);
        }

        /// <summary>Visible text whose content is larger than its rectangle.</summary>
        public static IEnumerable<string> FindOverflow()
        {
            foreach (TMP_Text text in VisibleTexts())
            {
                Rect area = text.rectTransform.rect;
                using SKFont font = TextMeasure.Font(text);
                bool wraps = text.textWrappingMode == TextWrappingModes.Normal;
                List<TextMeasure.Line> lines = TextMeasure.Break(text, font, wraps ? area.width : float.PositiveInfinity);
                float width = lines.Max(l => l.Width);
                float height = lines.Count * TextMeasure.LineHeight(font);
                if (width > area.width + 1f)
                {
                    yield return PathOf(text.transform) + ": width " + width.ToString("0") + " > " + area.width.ToString("0") + " \"" + text.text + "\"";
                }
                else if (wraps && height > area.height + 1f)
                {
                    yield return PathOf(text.transform) + ": height " + height.ToString("0") + " > " + area.height.ToString("0") + " \"" + text.text + "\"";
                }
            }
        }

        /// <summary>Visible text that crosses the edge of the screen.</summary>
        public static IEnumerable<string> FindOffScreen()
        {
            var corners = new Vector3[4];
            foreach (TMP_Text text in VisibleTexts())
            {
                if (text.GetComponentInParent<RectMask2D>() != null)
                {
                    continue;
                }

                text.rectTransform.GetWorldCorners(corners);
                float width = TextMeasure.Preferred(text).x * text.canvas.rootCanvas.scaleFactor;
                bool right = ((int)text.alignment & 4) != 0;
                float left = right ? corners[3].x - width : corners[0].x;
                if (left < -1f || left + Mathf.Min(width, corners[3].x - corners[0].x) > Screen.width + 1f
                    || corners[0].y < -1f || corners[1].y > Screen.height + 1f)
                {
                    yield return PathOf(text.transform) + " \"" + text.text + "\"";
                }
            }
        }

        public static string PathOf(Transform transform) =>
            transform.parent == null ? transform.name : PathOf(transform.parent) + "/" + transform.name;

        private static IEnumerable<TMP_Text> VisibleTexts() => World.Roots
            .SelectMany(r => r.GetComponentsInChildren<TMP_Text>())
            .Where(t => !string.IsNullOrEmpty(t.text) && t.color.a > 0f && IsVisible(t.transform));

        private static bool IsVisible(Transform transform)
        {
            for (Transform t = transform; t != null; t = t.parent)
            {
                Canvas canvas = t.GetComponent<Canvas>();
                CanvasGroup group = t.GetComponent<CanvasGroup>();
                if ((canvas != null && !canvas.enabled) || (group != null && group.alpha <= 0f))
                {
                    return false;
                }
            }

            return true;
        }

        private static void Draw(SKCanvas canvas, Transform target, float alpha, bool popup = false)
        {
            Canvas own = target.GetComponent<Canvas>();
            if (!target.gameObject.activeSelf || (own != null && !own.enabled))
            {
                return;
            }

            if (own != null && own.overrideSorting && !popup)
            {
                Popups.Add((target, alpha));
                return;
            }

            CanvasGroup group = target.GetComponent<CanvasGroup>();
            alpha *= group != null ? group.alpha : 1f;
            if (alpha <= 0f)
            {
                return;
            }

            int state = canvas.Save();
            if (target.GetComponent<RectMask2D>() != null)
            {
                var corners = new Vector3[4];
                ((RectTransform)target).GetWorldCorners(corners);
                canvas.ClipRect(new SKRect(corners[0].x, corners[0].y, corners[2].x, corners[2].y), SKClipOperation.Intersect, false);
            }

            Graphic graphic = target.GetComponent<Graphic>();
            if (graphic is TMP_Text text)
            {
                DrawText(canvas, text, alpha);
            }
            else if (graphic != null && graphic.enabled)
            {
                DrawMesh(canvas, graphic, alpha);
            }

            foreach (Transform child in target.Children)
            {
                Draw(canvas, child, alpha);
            }

            canvas.RestoreToCount(state);
        }

        private static void DrawMesh(SKCanvas canvas, Graphic graphic, float alpha)
        {
            var mesh = new VertexHelper();
            graphic.Populate(mesh);
            if (mesh.Indices.Count == 0)
            {
                return;
            }

            Pose pose = Pose.Of(graphic.transform);
            SKPoint[] points = mesh.Positions.Select(p => pose.Apply(p)).Select(p => new SKPoint(p.x, p.y)).ToArray();
            SKColor[] colors = mesh.Colors.Select(c => Multiply(c, graphic.Tint, alpha)).ToArray();
            using SKVertices vertices = SKVertices.CreateCopy(SKVertexMode.Triangles, points, null, colors, mesh.Indices.ToArray());
            using var paint = new SKPaint { IsAntialias = false };
            canvas.DrawVertices(vertices, SKBlendMode.Dst, paint);
        }

        private static SKColor Multiply(Color32 color, Color tint, float alpha) => new SKColor(
            (byte)(color.r * tint.r), (byte)(color.g * tint.g), (byte)(color.b * tint.b), (byte)(color.a * tint.a * alpha));

        private static void DrawText(SKCanvas canvas, TMP_Text text, float alpha)
        {
            if (string.IsNullOrEmpty(text.text) || text.font == null)
            {
                return;
            }

            using SKFont font = TextMeasure.Font(text);
            font.SkewX = (text.fontStyle & FontStyles.Italic) != 0 ? -text.font.italicStyle * 0.01f : 0f;
            using var paint = new SKPaint { Color = ToSkia(text.color, alpha), IsAntialias = true };
            Rect area = text.rectTransform.rect;
            bool wraps = text.textWrappingMode == TextWrappingModes.Normal;
            List<TextMeasure.Line> lines = TextMeasure.Break(text, font, wraps ? area.width : float.PositiveInfinity);
            float lineHeight = TextMeasure.LineHeight(font);
            int align = (int)text.alignment;
            float baseline = (align & 0xF00) == 0x100 ? area.yMax + font.Metrics.Ascent
                : align >= 0x2000 ? area.center.y - (TextMeasure.CapHeight(font) * 0.5f)
                : area.center.y + (lines.Count * lineHeight * 0.5f) + font.Metrics.Ascent;

            canvas.Save();
            (float a, float b, float c, float d) = Pose.Of(text.transform).Matrix;
            Vector2 origin = Pose.Of(text.transform).Origin;
            canvas.Concat(new SKMatrix(a, b, origin.x, c, d, origin.y, 0f, 0f, 1f));
            canvas.Scale(1f, -1f);
            foreach (TextMeasure.Line line in lines)
            {
                float x = (align & 4) != 0 ? area.xMax - line.Width : (align & 2) != 0 ? area.center.x - (line.Width * 0.5f) : area.xMin;
                foreach (TextMeasure.Glyph glyph in line.Glyphs)
                {
                    if (glyph.Text.Length > 0)
                    {
                        canvas.DrawText(glyph.Text, x + glyph.Shift, -baseline, font, paint);
                    }

                    x += glyph.Advance;
                }

                baseline -= lineHeight;
            }

            canvas.Restore();
        }

        private static SKColor ToSkia(Color color, float alpha)
        {
            Color32 c = color;
            return new SKColor(c.r, c.g, c.b, (byte)(c.a * Mathf.Clamp01(alpha)));
        }
    }
}
