using System.Collections.Generic;
using Redline.Data;

namespace Redline.Contracts
{
    public interface ICameraController
    {
        bool IsAvailable { get; }
        void CycleView();
        void SetPhotoMode(bool enabled);
        /// <summary>Garage and photo orbit in normalized screen units.</summary>
        void Orbit(float deltaX, float deltaY);
        void Zoom(float delta);
    }

    public interface ITrackProvider
    {
        bool IsAvailable { get; }
        /// <summary>Stable id used as the record key.</summary>
        string TrackId { get; }
        /// <summary>Localization key of the visible name.</summary>
        string NameKey { get; }
        /// <summary>Spline length. 0 when unknown.</summary>
        float LengthMeters { get; }
        bool IsClosed { get; }
        /// <summary>Top-down projection of the real route.</summary>
        IReadOnlyList<TrackPoint> Outline { get; }
    }
}
