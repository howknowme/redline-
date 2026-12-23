using System;
using Redline.Contracts;
using Redline.Data;
using Redline.Input.Model;
using UnityEngine;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Redline.Input
{
    /// <summary>Reads devices, shapes axes and switches between driving and menu controls.</summary>
    public sealed class UnityInputProvider : IInputProvider, IDisposable
    {
        private const float LookSpeed = 1.2f;

        private readonly InputActionAsset _asset;
        private readonly RigReader _rig;
        private readonly KeyboardSteering _keyboardSteering = new KeyboardSteering();
        private readonly InputActionMap _gameplay;
        private readonly InputActionMap _ui;
        private readonly InputActionMap _global;
        private readonly InputAction _throttle;
        private readonly InputAction _brake;
        private readonly InputAction _steerLeft;
        private readonly InputAction _steerRight;
        private readonly InputAction _steerAxis;
        private readonly InputAction _handbrake;
        private readonly InputAction _clutch;
        private readonly InputAction _look;
        private ControlSettings _settings = new ControlSettings();
        private InputDevice _drivingDevice;
        private bool _rigConnected;
        private InputContext _wanted = InputContext.None;
        private bool _suspended;
        private int _resumeFrame = -1;
        private Vector2 _lookDelta;

        public UnityInputProvider(InputActionAsset asset, RigReader rig)
        {
            _asset = asset != null ? asset : throw new ArgumentNullException(nameof(asset));
            _rig = rig ?? throw new ArgumentNullException(nameof(rig));
            _gameplay = asset.FindActionMap(ActionMaps.Gameplay, true);
            _ui = asset.FindActionMap(ActionMaps.UI, true);
            _global = asset.FindActionMap(ActionMaps.Global, true);
            _throttle = _gameplay.FindAction(ActionIds.Throttle, true);
            _brake = _gameplay.FindAction(ActionIds.Brake, true);
            _steerLeft = _gameplay.FindAction(ActionIds.SteerLeft, true);
            _steerRight = _gameplay.FindAction(ActionIds.SteerRight, true);
            _steerAxis = _gameplay.FindAction(ActionIds.SteerAxis, true);
            _handbrake = _gameplay.FindAction(ActionIds.Handbrake, true);
            _clutch = _gameplay.FindAction(ActionIds.Clutch, true);
            _look = _global.FindAction(ActionIds.Look, true);

            On(_gameplay, ActionIds.ShiftUp, () => ShiftRequested?.Invoke(1));
            On(_gameplay, ActionIds.ShiftDown, () => ShiftRequested?.Invoke(-1));
            On(_gameplay, ActionIds.Camera, () => CameraRequested?.Invoke());
            On(_gameplay, ActionIds.Recover, () => RecoverRequested?.Invoke());
            On(_gameplay, ActionIds.Headlights, () => HeadlightsRequested?.Invoke());
            On(_gameplay, ActionIds.ToggleHud, () => HudToggleRequested?.Invoke());
            On(_gameplay, ActionIds.PhotoMode, () => PhotoModeRequested?.Invoke());
            On(_gameplay, ActionIds.Pause, () => PauseRequested?.Invoke());
            On(_global, ActionIds.Telemetry, () => TelemetryToggleRequested?.Invoke());
            On(_ui, ActionIds.Cancel, () => CancelRequested?.Invoke());
            On(_ui, ActionIds.PreviousTab, () => TabRequested?.Invoke(-1));
            On(_ui, ActionIds.NextTab, () => TabRequested?.Invoke(1));
            _throttle.performed += RememberDevice;
            _steerAxis.performed += RememberDevice;
            _steerLeft.performed += RememberDevice;
            _steerRight.performed += RememberDevice;
            _rig.ShiftRequested += direction => ShiftRequested?.Invoke(direction);
            _rig.GearSelected += gear => GearSelected?.Invoke(gear);
            InputSystem.onDeviceChange += OnDeviceChange;
        }

        public event Action<int> ShiftRequested;
        public event Action<int> GearSelected;
        public event Action CameraRequested;
        public event Action RecoverRequested;
        public event Action HeadlightsRequested;
        public event Action HudToggleRequested;
        public event Action PhotoModeRequested;
        public event Action PauseRequested;
        public event Action TelemetryToggleRequested;
        public event Action CancelRequested;
        public event Action<int> TabRequested;
        public event Action ActiveDeviceLost;

        public InputContext Context { get; private set; } = InputContext.None;
        public VehicleControls Vehicle { get; private set; }

        public void ApplySettings(ControlSettings settings) =>
            _settings = settings ?? throw new ArgumentNullException(nameof(settings));

        /// <summary>
        /// Takes effect on the next <see cref="Tick"/>. Switching maps inside an action callback would let
        /// the same key press trigger an action of the newly enabled map.
        /// </summary>
        public void SetContext(InputContext context) => _wanted = context;

        /// <summary>Releases all actions while a new binding is being captured.</summary>
        public void SetSuspended(bool suspended)
        {
            if (suspended)
            {
                _suspended = true;
                _resumeFrame = -1;
                _asset.Disable();
            }
            else
            {
                _resumeFrame = Time.frameCount + 1;
            }
        }

        public void Tick(float unscaledDeltaTime)
        {
            if (_suspended && _resumeFrame >= 0 && Time.frameCount > _resumeFrame)
            {
                _suspended = false;
                _resumeFrame = -1;
                Context = InputContext.None;
            }

            if (_suspended)
            {
                Vehicle = default;
                return;
            }

            if (Context != _wanted)
            {
                EnableContext(_wanted);
            }

            _lookDelta = _look.ReadValue<Vector2>() * (LookSpeed * _settings.CameraSensitivity * unscaledDeltaTime);
            if (Context != InputContext.Gameplay)
            {
                _keyboardSteering.Reset();
                _rigConnected = false;
                Vehicle = default;
                return;
            }

            float keys = _keyboardSteering.Tick(_steerRight.ReadValue<float>() - _steerLeft.ReadValue<float>(),
                _settings.SteeringSensitivity, unscaledDeltaTime);
            float stick = AxisProcessor.Signed(ReadRawAxis(_steerAxis), _settings.StickDeadZone,
                _settings.SteeringLinearity, _settings.SteeringSensitivity);
            VehicleControls rig = _rig.Read(_settings.WheelRotationDegrees);
            _rig.TickShifter(unscaledDeltaTime);
            // All devices work together: the one that is pressed further wins.
            Vehicle = new VehicleControls(
                Mathf.Max(Trigger(_throttle), rig.Throttle),
                Mathf.Max(Trigger(_brake), rig.Brake),
                Further(Further(keys, stick), rig.Steering),
                Mathf.Max(Trigger(_clutch), rig.Clutch),
                Mathf.Max(_handbrake.IsPressed() ? 1f : 0f, rig.Handbrake));

            bool rigLost = _rigConnected && !_rig.IsConnected;
            _rigConnected = _rig.IsConnected;
            if (rigLost)
            {
                ActiveDeviceLost?.Invoke();
            }
        }

        public void ReadLook(out float x, out float y, out float zoom)
        {
            x = _lookDelta.x;
            y = _lookDelta.y;
            zoom = 0f;
        }

        public void Dispose()
        {
            InputSystem.onDeviceChange -= OnDeviceChange;
            _asset.Disable();
        }

        private static float Further(float a, float b) => Mathf.Abs(b) > Mathf.Abs(a) ? b : a;

        private float Trigger(InputAction action) => AxisProcessor.Unsigned(action.ReadValue<float>(), _settings.TriggerDeadZone);

        private static void On(InputActionMap map, string id, Action handler) =>
            map.FindAction(id, true).performed += _ => handler();

        /// <summary>Stick axes carry a built-in dead zone; the raw value keeps the player's own setting exact.</summary>
        private static float ReadRawAxis(InputAction action)
        {
            float result = 0f;
            for (int i = 0; i < action.controls.Count; i++)
            {
                if (action.controls[i] is AxisControl axis)
                {
                    float value = axis.ReadUnprocessedValue();
                    if (Mathf.Abs(value) > Mathf.Abs(result))
                    {
                        result = value;
                    }
                }
            }

            return result;
        }

        private void EnableContext(InputContext context)
        {
            Context = context;
            _rig.ResetShifter();
            SetEnabled(_gameplay, context == InputContext.Gameplay);
            SetEnabled(_ui, context == InputContext.UI);
            SetEnabled(_global, context != InputContext.None);
        }

        private static void SetEnabled(InputActionMap map, bool enabled)
        {
            if (enabled)
            {
                map.Enable();
            }
            else
            {
                map.Disable();
            }
        }

        private void RememberDevice(InputAction.CallbackContext context) => _drivingDevice = context.control.device;

        private void OnDeviceChange(InputDevice device, InputDeviceChange change)
        {
            bool lost = change == InputDeviceChange.Removed || change == InputDeviceChange.Disconnected;
            if (lost && device == _drivingDevice)
            {
                _drivingDevice = null;
                ActiveDeviceLost?.Invoke();
            }
        }
    }
}
