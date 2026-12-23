using System;
using System.Collections.Generic;
using System.Globalization;
using SkiaSharp;
using TMPro;
using UnityEngine;

namespace HeadlessPreview
{
    /// <summary>
    /// Approximates TextMesh Pro layout with the real font files: advances, tracking, wrapping, capline
    /// alignment and the size tags used by the project. Kerning is not applied.
    /// </summary>
    internal static class TextMeasure
    {
        private static readonly Dictionary<string, SKTypeface> Faces = new Dictionary<string, SKTypeface>();

        internal readonly struct Glyph
        {
            public Glyph(string text, float advance, float shift)
            {
                Text = text;
                Advance = advance;
                Shift = shift;
            }

            public string Text { get; }
            public float Advance { get; }
            public float Shift { get; }
        }

        internal sealed class Line
        {
            public readonly List<Glyph> Glyphs = new List<Glyph>();

            /// <summary>Without spaces at the end, which take no room.</summary>
            public float Width;
            public float Total;
        }

        public static bool HasGlyph(TMP_FontAsset font, char c) => Face(font).GetGlyph(c) != 0;

        public static SKFont Font(TMP_Text text) => new SKFont(Face(text.font), text.fontSize)
        {
            Edging = SKFontEdging.Antialias,
            Subpixel = true,
            LinearMetrics = true,
            Hinting = SKFontHinting.None,
        };

        public static Vector2 Preferred(TMP_Text text)
        {
            if (string.IsNullOrEmpty(text.text) || text.font == null)
            {
                return Vector2.zero;
            }

            using SKFont font = Font(text);
            List<Line> lines = Break(text, font, float.PositiveInfinity);
            float width = 0f;
            foreach (Line line in lines)
            {
                width = Mathf.Max(width, line.Width);
            }

            return new Vector2(width, lines.Count * LineHeight(font));
        }

        public static float LineHeight(SKFont font) => font.Metrics.Descent - font.Metrics.Ascent + font.Metrics.Leading;

        public static float CapHeight(SKFont font) => font.Metrics.CapHeight;

        public static List<Line> Break(TMP_Text text, SKFont font, float maxWidth)
        {
            var lines = new List<Line> { new Line() };
            float em = text.fontSize;
            float tracking = text.characterSpacing * em * 0.01f;
            float mono = 0f;
            string value = text.text;
            int wordStart = 0;
            float widthBeforeWord = 0f;
            for (int i = 0; i < value.Length; i++)
            {
                char c = value[i];
                int close = c == '<' ? value.IndexOf('>', i) : -1;
                if (close > 0 && TryTag(value.Substring(i + 1, close - i - 1), em, ref mono, out float gap))
                {
                    Add(lines[lines.Count - 1], new Glyph(string.Empty, gap, 0f));
                    i = close;
                    continue;
                }

                if (c == '\n')
                {
                    lines.Add(new Line());
                    wordStart = 0;
                    continue;
                }

                string glyph = c.ToString();
                float natural = font.MeasureText(glyph);
                Line line = lines[lines.Count - 1];
                Add(line, mono > 0f
                    ? new Glyph(glyph, mono + tracking, (mono - natural) * 0.5f)
                    : new Glyph(glyph, natural + tracking, 0f));
                if (c == ' ')
                {
                    widthBeforeWord = line.Width;
                    wordStart = line.Glyphs.Count;
                }
                else if (line.Width > maxWidth && wordStart > 0)
                {
                    var next = new Line();
                    foreach (Glyph moved in line.Glyphs.GetRange(wordStart, line.Glyphs.Count - wordStart))
                    {
                        Add(next, moved);
                    }

                    line.Glyphs.RemoveRange(wordStart, line.Glyphs.Count - wordStart);
                    line.Width = widthBeforeWord;
                    lines.Add(next);
                    wordStart = 0;
                }
            }

            return lines;
        }

        private static void Add(Line line, Glyph glyph)
        {
            line.Glyphs.Add(glyph);
            line.Total += glyph.Advance;
            if (glyph.Text != " ")
            {
                line.Width = line.Total;
            }
        }

        private static bool TryTag(string tag, float em, ref float mono, out float gap)
        {
            gap = 0f;
            if (tag == "/mspace")
            {
                mono = 0f;
                return true;
            }

            int equals = tag.IndexOf('=');
            if (equals < 0 || !tag.EndsWith("em", StringComparison.Ordinal))
            {
                return false;
            }

            float size = em * float.Parse(tag.Substring(equals + 1, tag.Length - equals - 3), CultureInfo.InvariantCulture);
            switch (tag.Substring(0, equals))
            {
                case "mspace":
                    mono = size;
                    return true;
                case "space":
                    gap = size;
                    return true;
                default:
                    return false;
            }
        }

        private static SKTypeface Face(TMP_FontAsset font)
        {
            string file = font.sourceFontFile.File;
            if (!Faces.TryGetValue(file, out SKTypeface face))
            {
                face = SKTypeface.FromFile(file);
                Faces[file] = face;
            }

            return face;
        }
    }
}
