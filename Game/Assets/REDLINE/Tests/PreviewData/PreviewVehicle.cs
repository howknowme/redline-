using Redline.Contracts;
using Redline.Data;
using UnityEngine;

namespace Redline.PreviewData
{
    /// <summary>
    /// Scripted dashboard signal for checking the interface. It is not physics: values follow fixed curves
    /// and ignore the controls.
    /// </summary>
    public sealed class PreviewVehicle : IVehicleTelemetry, IDriftTelemetry, IVehicleController
    {
        private const float CycleSeconds = 14f;
        private const float LapSeconds = 60f;
        private const float Idle = 1100f;

        private float _time;
        private float _driftTime;
        private bool _frozen;

        public bool IsAvailable => true;
        public float SpeedKmh { get; private set; }
        public float Rpm { get; private set; }
        public float RedlineRpm => 7500f;
        public float MaxRpm => 9000f;
        public int Gear { get; private set; }
        public bool HandbrakeEngaged { get; private set; }
        public DriftSample Sample { get; private set; }

        public void Advance(float deltaTime)
        {
            if (_frozen)
            {
                return;
            }

            _time += deltaTime;
            float phase = _time % CycleSeconds;
            SpeedKmh = 88f + (34f * Mathf.Sin(_time * 0.45f));
            Gear = SpeedKmh < 70f ? 2 : SpeedKmh < 105f ? 3 : 4;
            float gearTop = Gear == 2 ? 82f : Gear == 3 ? 118f : 160f;
            Rpm = Mathf.Clamp((SpeedKmh / gearTop * 7600f) + (120f * Mathf.Sin(_time * 21f)), Idle, MaxRpm);

            // Two linked slides, then a straight.
            float angle = phase < 4.5f ? 42f * Mathf.Sin(phase / 4.5f * Mathf.PI)
                : phase < 9f ? -38f * Mathf.Sin((phase - 4.5f) / 4.5f * Mathf.PI)
                : 0f;
            bool sliding = phase < 9f;
            _driftTime = sliding ? _driftTime + deltaTime : 0f;
            HandbrakeEngaged = phase < 0.6f;
            TransitionState transition = phase >= 4.5f && phase < 4.8f ? TransitionState.LeftToRight : TransitionState.None;
            Sample = new DriftSample(SpeedKmh, angle, _driftTime, CollisionState.None,
                sliding ? 0.4f : 0f, transition, _time / LapSeconds);
        }

        public void ResetToStart()
        {
            _time = 0f;
            _driftTime = 0f;
            Sample = default;
        }

        public void SetFrozen(bool frozen) => _frozen = frozen;

        // The scripted signal does not react to driving commands.
        public void SetControls(in VehicleControls controls) { }
        public void RequestShift(int direction) { }
        public void SelectGear(int gear) { }
        public void ToggleHeadlights() { }
        public void Recover() { }
    }
}
