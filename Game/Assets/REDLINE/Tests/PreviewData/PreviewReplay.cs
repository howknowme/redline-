using Redline.Contracts;
using Redline.Data;
using UnityEngine;

namespace Redline.PreviewData
{
    /// <summary>
    /// Scripted poses for checking recording and storage: a point runs along a circle with the speed of
    /// <see cref="PreviewVehicle"/>. The ghost only remembers what it was given.
    /// </summary>
    public sealed class PreviewReplay : IReplaySource, IReplayTarget
    {
        private const float Radius = 60f;

        private readonly PreviewVehicle _vehicle;
        private float _angle;

        public PreviewReplay(PreviewVehicle vehicle) => _vehicle = vehicle;

        public bool IsAvailable => true;
        public bool IsGhostVisible { get; private set; }
        public ReplayState GhostState { get; private set; }

        public void Advance(float deltaTime) => _angle += _vehicle.SpeedKmh / 3.6f / Radius * deltaTime;

        public void Capture(out ReplayState state)
        {
            DriftSample sample = _vehicle.Sample;
            float halfYaw = ((sample.DriftAngle * Mathf.Deg2Rad) - _angle) * 0.5f;
            state = new ReplayState
            {
                X = Mathf.Cos(_angle) * Radius,
                Z = Mathf.Sin(_angle) * Radius,
                RotationY = Mathf.Sin(halfYaw),
                RotationW = Mathf.Cos(halfYaw),
                SpeedKmh = _vehicle.SpeedKmh,
                Rpm = _vehicle.Rpm,
                DriftAngle = sample.DriftAngle,
                Handbrake = _vehicle.HandbrakeEngaged ? 1f : 0f,
                Gear = _vehicle.Gear,
            };
        }

        public void Apply(in ReplayState state) => GhostState = state;

        public void SetVisible(bool visible) => IsGhostVisible = visible;
    }
}
