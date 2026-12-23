using System;
using System.Collections.Generic;
using Redline.Data;
using Redline.Input.Model;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;

namespace Redline.Input
{
    /// <summary>
    /// Reads every device that is not a keyboard, mouse or gamepad. The Input System describes wheels, pedals and
    /// shifters by their HID report, so controls have generic names and get a meaning only from a player profile.
    /// </summary>
    public sealed class UnityRigDevices : IRigDevices, IDisposable
    {
        private readonly List<string> _names = new List<string>();
        private readonly List<InputDevice> _devices = new List<InputDevice>();
        private readonly HashSet<InputDevice> _reported = new HashSet<InputDevice>();
        private readonly Dictionary<(string, string), AxisControl> _axes = new Dictionary<(string, string), AxisControl>();
        private readonly Dictionary<(string, string), ButtonControl> _buttons =
            new Dictionary<(string, string), ButtonControl>();

        public UnityRigDevices()
        {
            InputSystem.onDeviceChange += OnDeviceChange;
            Refresh();
        }

        public event Action DevicesChanged;

        public IReadOnlyList<string> Devices => _names;

        /// <summary>
        /// Called every frame. A pedal reports nothing before it is touched, and its default value may mean
        /// "half pressed", so a device is trusted only after its first report.
        /// </summary>
        public void Tick()
        {
            foreach (InputDevice device in _devices)
            {
                if (device.wasUpdatedThisFrame)
                {
                    _reported.Add(device);
                }
            }
        }

        public void ReadAxes(List<AxisReading> result)
        {
            result.Clear();
            foreach (KeyValuePair<(string, string), AxisControl> pair in _axes)
            {
                result.Add(new AxisReading(pair.Key.Item1, pair.Key.Item2, pair.Value.ReadUnprocessedValue()));
            }
        }

        public bool TryGetPressedButton(out string device, out string control)
        {
            foreach (KeyValuePair<(string, string), ButtonControl> pair in _buttons)
            {
                if (pair.Value.wasPressedThisFrame)
                {
                    (device, control) = pair.Key;
                    return true;
                }
            }

            device = control = string.Empty;
            return false;
        }

        public bool TryRead(AxisAssignment axis, out float raw)
        {
            if (axis != null && _axes.TryGetValue((axis.Device, axis.Control), out AxisControl control)
                && _reported.Contains(control.device))
            {
                raw = control.ReadUnprocessedValue();
                return true;
            }

            raw = 0f;
            return false;
        }

        public bool IsPressed(ButtonAssignment button) =>
            _buttons.TryGetValue((button.Device, button.Control), out ButtonControl control) && control.isPressed;

        public void Dispose() => InputSystem.onDeviceChange -= OnDeviceChange;

        private static bool IsRigDevice(InputDevice device) =>
            !(device is Keyboard) && !(device is Pointer) && !(device is Gamepad);

        private void OnDeviceChange(InputDevice device, InputDeviceChange change)
        {
            bool relevant = change == InputDeviceChange.Added || change == InputDeviceChange.Removed
                || change == InputDeviceChange.Disconnected || change == InputDeviceChange.Reconnected;
            if (relevant && IsRigDevice(device))
            {
                _reported.Remove(device);
                Refresh();
                DevicesChanged?.Invoke();
            }
        }

        private void Refresh()
        {
            _names.Clear();
            _devices.Clear();
            _axes.Clear();
            _buttons.Clear();
            foreach (InputDevice device in InputSystem.devices)
            {
                if (IsRigDevice(device))
                {
                    Add(device);
                }
            }
        }

        private void Add(InputDevice device)
        {
            string name = UniqueName(device);
            int prefix = device.path.Length + 1;
            bool useful = false;
            foreach (InputControl control in device.allControls)
            {
                if (control.synthetic || control.noisy)
                {
                    continue;
                }

                if (control is ButtonControl button)
                {
                    _buttons[(name, control.path.Substring(prefix))] = button;
                    useful = true;
                }
                else if (control is AxisControl axis)
                {
                    _axes[(name, control.path.Substring(prefix))] = axis;
                    useful = true;
                }
            }

            if (useful)
            {
                _names.Add(name);
                _devices.Add(device);
            }
        }

        /// <summary>Product name; two equal devices are told apart by the order of connection.</summary>
        private string UniqueName(InputDevice device)
        {
            string product = device.description.product;
            string name = string.IsNullOrWhiteSpace(product) ? device.displayName : product.Trim();
            string result = name;
            for (int number = 2; _names.Contains(result); number++)
            {
                result = name + " #" + number;
            }

            return result;
        }
    }
}
