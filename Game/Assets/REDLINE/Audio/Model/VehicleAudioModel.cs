using System;
using Redline.Core;
using Redline.Core.Motion;

namespace Redline.Audio.Model
{
    /// <summary>Telemetry used by vehicle sounds in one frame.</summary>
    public readonly struct VehicleAudioInput
    {
        public VehicleAudioInput(float speedKmh, float rpm, float maxRpm, float throttle, float driftAngle)
        {
            SpeedKmh = speedKmh;
            Rpm = rpm;
            MaxRpm = maxRpm;
            Throttle = throttle;
            DriftAngle = driftAngle;
        }

        public float SpeedKmh { get; }
        public float Rpm { get; }
        public float MaxRpm { get; }
        public float Throttle { get; }
        public float DriftAngle { get; }
    }

    /// <summary>
    /// Turns telemetry into smooth volumes and pitches. It creates no sound: clips belong to a VehicleSoundBank.
    /// The boost is estimated from engine speed and throttle until the physics provides a real one.
    /// </summary>
    public sealed class VehicleAudioModel
    {
        private const float RpmRate = 30f;
        private const float LoadRate = 14f;
        private const float SpoolUpRate = 1.6f;
        private const float SpoolDownRate = 5f;
        private const float SurfaceRate = 10f;
        private const float WindRate = 3f;
        private const float BlowOffBoost = 0.55f;
        private const float BlowOffThrottle = 0.2f;

        private SmoothedValue _rpm;
        private SmoothedValue _load;
        private SmoothedValue _boost;
        private SmoothedValue _slip;
        private SmoothedValue _wind;
        private bool _blowOffArmed;

        public float Rpm => _rpm.Value;
        /// <summary>Volume of recordings made under load.</summary>
        public float LoadGain => LayerBlend.FadeIn(_load.Value);
        /// <summary>Volume of recordings made with the throttle closed.</summary>
        public float CoastGain => LayerBlend.FadeOut(_load.Value);
        /// <summary>0..1, used as the volume of the turbo whistle.</summary>
        public float Boost => _boost.Value;
        public float TurboPitch => MathUtil.Lerp(0.6f, 1.3f, _boost.Value);
        /// <summary>True in the single frame when the throttle was closed under boost.</summary>
        public bool BlowOff { get; private set; }
        public float TyreGain => _slip.Value;
        public float TyrePitch => MathUtil.Lerp(0.85f, 1.15f, _slip.Value);
        public float WindGain => _wind.Value;
        public float WindPitch => MathUtil.Lerp(0.8f, 1.25f, _wind.Value);

        /// <summary>Call after a restart, so old values do not fade into the new run.</summary>
        public void Reset()
        {
            _rpm.Reset();
            _load.Reset();
            _boost.Reset();
            _slip.Reset();
            _wind.Reset();
            _blowOffArmed = false;
            BlowOff = false;
        }

        public void Tick(in VehicleAudioInput input, float deltaTime)
        {
            float throttle = MathUtil.Clamp01(MathUtil.Finite(input.Throttle));
            float maxRpm = Math.Max(1f, MathUtil.Finite(input.MaxRpm));
            float speed = Math.Abs(MathUtil.Finite(input.SpeedKmh));
            float angle = Math.Abs(MathUtil.Finite(input.DriftAngle));

            _rpm.Tick(MathUtil.Clamp(MathUtil.Finite(input.Rpm), 0f, maxRpm), RpmRate, deltaTime);
            _load.Tick(throttle, LoadRate, deltaTime);

            float target = throttle * LayerBlend.Ramp(_rpm.Value / maxRpm, 0.25f, 0.7f);
            _boost.Tick(target, target > _boost.Value ? SpoolUpRate : SpoolDownRate, deltaTime);
            _blowOffArmed |= _boost.Value >= BlowOffBoost && throttle > BlowOffThrottle;
            BlowOff = _blowOffArmed && throttle <= BlowOffThrottle;
            _blowOffArmed &= !BlowOff;

            // A sliding tyre needs both an angle and speed.
            _slip.Tick(LayerBlend.Ramp(angle, 6f, 35f) * LayerBlend.Ramp(speed, 8f, 45f), SurfaceRate, deltaTime);
            float air = LayerBlend.Ramp(speed, 40f, 220f);
            _wind.Tick(air * air, WindRate, deltaTime);
        }
    }
}
