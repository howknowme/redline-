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

    public enum RunLoadState { Idle = 0, Loading, Ready, Failed }

    /// <summary>Loads the track and the car before a run. Optional: without it a run starts at once.</summary>
    public interface IRunLoader
    {
        bool IsAvailable { get; }
        RunLoadState State { get; }
        /// <summary>Real progress from 0 to 1.</summary>
        float Progress { get; }
        /// <summary>Must register the vehicle and the track before State becomes Ready. Instant when already loaded.</summary>
        void Begin();
        void Cancel();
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
