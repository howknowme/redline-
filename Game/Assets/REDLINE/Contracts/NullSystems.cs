using System;
using System.Collections.Generic;
using Redline.Data;

namespace Redline.Contracts
{
    /// <summary>
    /// Stand-in for every game system that is not connected yet. It reports IsAvailable == false,
    /// so callers disable the matching function instead of showing invented data.
    /// </summary>
    public sealed class MissingSystem : IVehicleTelemetry, IDriftTelemetry, IVehicleController,
        IVehicleCustomization, IVehicleTuning, ICameraController, ITrackProvider, IRunLoader, IReplaySource, IReplayTarget
    {
        public static readonly MissingSystem Instance = new MissingSystem();

        private MissingSystem()
        {
        }

        public bool IsAvailable => false;
        public float SpeedKmh => 0f;
        public float Rpm => 0f;
        public float RedlineRpm => 0f;
        public float MaxRpm => 0f;
        public int Gear => 0;
        public bool HandbrakeEngaged => false;
        public DriftSample Sample => default;
        public RunLoadState State => RunLoadState.Idle;
        public float Progress => 0f;
        public string TrackId => string.Empty;
        public string NameKey => string.Empty;
        public float LengthMeters => 0f;
        public bool IsClosed => false;
        public IReadOnlyList<TrackPoint> Outline => Array.Empty<TrackPoint>();

        // Commands to an absent system are intentionally ignored.
        public void SetControls(in VehicleControls controls) { }
        public void RequestShift(int direction) { }
        public void SelectGear(int gear) { }
        public void ToggleHeadlights() { }
        public void Recover() { }
        public void ResetToStart() { }
        public void SetFrozen(bool frozen) { }
        public void ApplyAppearance(VehicleSetup setup) { }
        public void ApplyTuning(VehicleSetup setup) { }
        public void CycleView() { }
        public void SetPhotoMode(bool enabled) { }
        public void Orbit(float deltaX, float deltaY) { }
        public void Zoom(float delta) { }
        public void Begin() { }
        public void Cancel() { }
        public void Capture(out ReplayState state) => state = default;
        public void Apply(in ReplayState state) { }
        public void SetVisible(bool visible) { }
    }
}
