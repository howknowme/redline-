using System;
using Redline.Contracts;
using Redline.Data;
using Redline.Input.Model;

namespace Redline.Input
{
    /// <summary>Turns the active equipment profile into driving input. Allocation-free while driving.</summary>
    public sealed class RigReader
    {
        private static readonly int RoleCount = Enum.GetValues(typeof(AxisRole)).Length;

        private readonly IRigDevices _devices;
        private readonly DeviceProfiles _profiles;
        private readonly AxisAssignment[] _axes = new AxisAssignment[RoleCount];
        private readonly HPatternShifter _shifter = new HPatternShifter();
        private DeviceProfile _profile;
        private bool _shiftUp;
        private bool _shiftDown;

        public RigReader(IRigDevices devices, DeviceProfiles profiles)
        {
            _devices = devices ?? throw new ArgumentNullException(nameof(devices));
            _profiles = profiles ?? throw new ArgumentNullException(nameof(profiles));
            // The reader and the profiles live as long as the game.
            _profiles.Changed += OnProfileChanged;
            OnProfileChanged();
        }

        public event Action<int> ShiftRequested;
        public event Action<int> GearSelected;

        /// <summary>The steering axis or a pedal of the active profile is connected.</summary>
        public bool IsConnected { get; private set; }

        public VehicleControls Read(int wantedWheelDegrees)
        {
            IsConnected = false;
            float steering = 0f;
            AxisAssignment wheel = _axes[(int)AxisRole.Steering];
            if (_devices.TryRead(wheel, out float raw))
            {
                IsConnected = true;
                steering = AxisProcessor.Wheel(AxisCalibration.Wheel(wheel, raw), _profile.WheelDegrees, wantedWheelDegrees);
            }

            float throttle = Pedal(AxisRole.Throttle);
            float brake = Pedal(AxisRole.Brake);
            float clutch = Pedal(AxisRole.Clutch);
            float handbrake = Pedal(AxisRole.Handbrake);
            return new VehicleControls(throttle, brake, steering, clutch, IsPressed(RigButton.Handbrake) ? 1f : handbrake);
        }

        /// <summary>Raises shift events. Call only while driving.</summary>
        public void TickShifter(float deltaTime)
        {
            Edge(RigButton.ShiftUp, ref _shiftUp, 1);
            Edge(RigButton.ShiftDown, ref _shiftDown, -1);

            bool hasShifter = false;
            int gear = 0;
            foreach (ButtonAssignment button in _profile.Buttons)
            {
                int? value = HPatternShifter.GearOf(button.Button);
                if (value.HasValue)
                {
                    hasShifter = true;
                    gear = _devices.IsPressed(button) ? value.Value : gear;
                }
            }

            if (hasShifter && _shifter.Tick(gear, deltaTime))
            {
                GearSelected?.Invoke(_shifter.Gear);
            }
        }

        /// <summary>The lever position is reported again when driving continues.</summary>
        public void ResetShifter()
        {
            _shifter.Reset();
            _shiftUp = IsPressed(RigButton.ShiftUp);
            _shiftDown = IsPressed(RigButton.ShiftDown);
        }

        private float Pedal(AxisRole role)
        {
            AxisAssignment axis = _axes[(int)role];
            if (!_devices.TryRead(axis, out float raw))
            {
                return 0f;
            }

            IsConnected = true;
            return AxisCalibration.Pedal(axis, raw);
        }

        private void Edge(RigButton button, ref bool wasPressed, int direction)
        {
            bool pressed = IsPressed(button);
            if (pressed && !wasPressed)
            {
                ShiftRequested?.Invoke(direction);
            }

            wasPressed = pressed;
        }

        private bool IsPressed(RigButton wanted)
        {
            foreach (ButtonAssignment button in _profile.Buttons)
            {
                if (button.Button == wanted)
                {
                    return _devices.IsPressed(button);
                }
            }

            return false;
        }

        private void OnProfileChanged()
        {
            _profile = _profiles.Active;
            Array.Clear(_axes, 0, _axes.Length);
            foreach (AxisAssignment axis in _profile.Axes)
            {
                _axes[(int)axis.Role] = axis;
            }
        }
    }
}
