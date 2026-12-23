using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;

namespace Redline.Input.Model
{
    /// <summary>Unprocessed value of one physical axis at one moment.</summary>
    public readonly struct AxisReading
    {
        public AxisReading(string device, string control, float value)
        {
            Device = device;
            Control = control;
            Value = value;
        }

        public string Device { get; }
        public string Control { get; }
        public float Value { get; }
    }

    /// <summary>Wheels, pedals, handbrakes and shifters that are connected now. Implemented by the input backend.</summary>
    public interface IRigDevices
    {
        /// <summary>Names of connected devices, without keyboards, mice and gamepads.</summary>
        IReadOnlyList<string> Devices { get; }
        event Action DevicesChanged;
        /// <summary>Replaces the content of the list with all current axis values.</summary>
        void ReadAxes(List<AxisReading> result);
        /// <summary>Finds a button that went down in this frame.</summary>
        bool TryGetPressedButton(out string device, out string control);
        /// <summary>Raw value of an assigned axis. False when its device is not connected.</summary>
        bool TryRead(AxisAssignment axis, out float raw);
        bool IsPressed(ButtonAssignment button);
    }

    public static class AxisCalibration
    {
        private const float MinRange = 0.02f;
        /// <summary>Hides sensor noise at rest and lets worn pedals reach the full value.</summary>
        private const float Edge = 0.02f;

        /// <summary>Pedal or handbrake: 0 released, 1 pressed.</summary>
        public static float Pedal(AxisAssignment axis, float raw)
        {
            float range = axis.High - axis.Low;
            return Math.Abs(range) < MinRange ? 0f
                : MathUtil.Clamp01((((MathUtil.Finite(raw, axis.Low) - axis.Low) / range) - Edge) / (1f - (2f * Edge)));
        }

        /// <summary>Physical position of the wheel: -1 full left, 0 straight, 1 full right.</summary>
        public static float Wheel(AxisAssignment axis, float raw)
        {
            float offset = MathUtil.Finite(raw, axis.Center) - axis.Center;
            float right = axis.High - axis.Center;
            float side = offset * right >= 0f ? right : axis.Center - axis.Low;
            return Math.Abs(side) < MinRange ? 0f : MathUtil.Clamp(offset / side, -1f, 1f);
        }

        public static bool IsValid(AxisAssignment axis)
        {
            bool finite = MathUtil.IsFinite(axis.Low) && MathUtil.IsFinite(axis.Center) && MathUtil.IsFinite(axis.High);
            if (!finite || string.IsNullOrEmpty(axis.Device) || string.IsNullOrEmpty(axis.Control))
            {
                return false;
            }

            float left = axis.Center - axis.Low;
            float right = axis.High - axis.Center;
            return axis.Role == AxisRole.Steering
                ? Math.Abs(left) >= MinRange && Math.Abs(right) >= MinRange && Math.Sign(left) == Math.Sign(right)
                : Math.Abs(axis.High - axis.Low) >= MinRange;
        }
    }

    public enum CaptureStep { Rest = 0, Full, OtherSide, Done, Failed }

    /// <summary>
    /// Finds and calibrates an axis: the player shows the rest position, then the end positions. The axis with the
    /// longest travel is chosen, so the player does not need to know its number.
    /// </summary>
    public sealed class AxisCapture
    {
        private const float MinTravel = 0.2f;

        private readonly List<AxisReading> _rest = new List<AxisReading>();
        private AxisReading _restAxis;
        private AxisReading _fullAxis;

        public AxisCapture(AxisRole role) => Role = role;

        public AxisRole Role { get; }
        /// <summary>Position the player has to show next.</summary>
        public CaptureStep Step { get; private set; } = CaptureStep.Rest;
        /// <summary>Set when <see cref="Step"/> is Done.</summary>
        public AxisAssignment? Result { get; private set; }

        /// <summary>Accepts the position shown now. For steering Full is the left lock and OtherSide the right one.</summary>
        public CaptureStep Confirm(IReadOnlyList<AxisReading> readings)
        {
            switch (Step)
            {
                case CaptureStep.Rest:
                    _rest.Clear();
                    _rest.AddRange(readings);
                    return Step = readings.Count > 0 ? CaptureStep.Full : CaptureStep.Failed;
                case CaptureStep.Full:
                    if (!FindMoved(readings))
                    {
                        return Step = CaptureStep.Failed;
                    }

                    return Role == AxisRole.Steering ? Step = CaptureStep.OtherSide : Complete(_restAxis.Value, _fullAxis.Value);
                case CaptureStep.OtherSide:
                    return TryFind(readings, _fullAxis, out AxisReading right)
                        ? Complete(_fullAxis.Value, right.Value) : Step = CaptureStep.Failed;
                default:
                    return Step;
            }
        }

        private CaptureStep Complete(float low, float high)
        {
            var axis = new AxisAssignment
            {
                Role = Role,
                Device = _fullAxis.Device,
                Control = _fullAxis.Control,
                Low = low,
                Center = _restAxis.Value,
                High = high,
            };
            Result = AxisCalibration.IsValid(axis) ? axis : null;
            return Step = Result != null ? CaptureStep.Done : CaptureStep.Failed;
        }

        private bool FindMoved(IReadOnlyList<AxisReading> readings)
        {
            float longest = MinTravel;
            bool found = false;
            foreach (AxisReading reading in readings)
            {
                if (TryFind(_rest, reading, out AxisReading rest) && Math.Abs(reading.Value - rest.Value) >= longest)
                {
                    longest = Math.Abs(reading.Value - rest.Value);
                    _restAxis = rest;
                    _fullAxis = reading;
                    found = true;
                }
            }

            return found;
        }

        private static bool TryFind(IReadOnlyList<AxisReading> readings, in AxisReading wanted, out AxisReading found)
        {
            foreach (AxisReading reading in readings)
            {
                if (reading.Device == wanted.Device && reading.Control == wanted.Control)
                {
                    found = reading;
                    return true;
                }
            }

            found = default;
            return false;
        }
    }

    /// <summary>
    /// H-pattern lever: each gear holds its own button, no button means neutral. A change counts only after the
    /// contacts have settled.
    /// </summary>
    public sealed class HPatternShifter
    {
        private const float SettleSeconds = 0.03f;

        private int _candidate;
        private float _heldFor;
        private bool _isKnown;

        public int Gear { get; private set; }

        /// <returns>True when <see cref="Gear"/> changed.</returns>
        public bool Tick(int pressedGear, float deltaTime)
        {
            if (pressedGear != _candidate)
            {
                _candidate = pressedGear;
                _heldFor = 0f;
                return false;
            }

            _heldFor += deltaTime;
            if ((_isKnown && _candidate == Gear) || _heldFor < SettleSeconds)
            {
                return false;
            }

            Gear = _candidate;
            _isKnown = true;
            return true;
        }

        /// <summary>The next settled position is reported even if the lever did not move.</summary>
        public void Reset()
        {
            _isKnown = false;
            _heldFor = 0f;
        }

        /// <summary>Gear of a shifter button, or null for other buttons.</summary>
        public static int? GearOf(RigButton button) => button == RigButton.GearReverse ? -1
            : button >= RigButton.Gear1 && button <= RigButton.Gear7 ? button - RigButton.Gear1 + 1 : (int?)null;
    }
}
