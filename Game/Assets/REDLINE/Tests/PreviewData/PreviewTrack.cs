using System.Collections.Generic;
using Redline.Contracts;
using Redline.Data;
using UnityEngine;

namespace Redline.PreviewData
{
    /// <summary>Invented outline for checking the results layout. Not a real track.</summary>
    public sealed class PreviewTrack : ITrackProvider
    {
        private static readonly Vector2[] Corners =
        {
            new Vector2(10f, 22f), new Vector2(2f, 40f), new Vector2(6f, 58f), new Vector2(24f, 66f),
            new Vector2(48f, 60f), new Vector2(66f, 72f), new Vector2(84f, 88f), new Vector2(99f, 78f),
            new Vector2(96f, 58f), new Vector2(76f, 50f), new Vector2(72f, 34f), new Vector2(54f, 28f),
            new Vector2(30f, 14f),
        };

        public PreviewTrack() => Outline = Smooth(Corners, 8);

        public bool IsAvailable => true;
        public string TrackId => "preview_track";
        public string NameKey => "preview.track";
        public float LengthMeters => 4720f;
        public bool IsClosed => true;
        public IReadOnlyList<TrackPoint> Outline { get; }

        /// <summary>Closed Catmull-Rom curve.</summary>
        private static List<TrackPoint> Smooth(Vector2[] points, int subdivisions)
        {
            var result = new List<TrackPoint>(points.Length * subdivisions);
            for (int i = 0; i < points.Length; i++)
            {
                Vector2 a = points[(i + points.Length - 1) % points.Length];
                Vector2 b = points[i];
                Vector2 c = points[(i + 1) % points.Length];
                Vector2 d = points[(i + 2) % points.Length];
                for (int step = 0; step < subdivisions; step++)
                {
                    float t = (float)step / subdivisions;
                    Vector2 p = 0.5f * ((2f * b) + ((c - a) * t) + (((2f * a) - (5f * b) + (4f * c) - d) * (t * t))
                        + (((3f * b) - a - (3f * c) + d) * (t * t * t)));
                    result.Add(new TrackPoint(p.x, p.y));
                }
            }

            return result;
        }
    }
}
