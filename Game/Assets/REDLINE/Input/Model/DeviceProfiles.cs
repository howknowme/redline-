using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;

namespace Redline.Input.Model
{
    /// <summary>Stored sets of racing equipment and the one in use.</summary>
    public sealed class DeviceProfiles
    {
        public const int MaxProfiles = 8;
        public const int MinWheelDegrees = 180;
        public const int MaxWheelDegrees = 1080;

        private readonly DeviceData _data;

        public DeviceProfiles(DeviceData data)
        {
            _data = data ?? throw new ArgumentNullException(nameof(data));
            Sanitize(_data);
        }

        /// <summary>The active profile or its content changed and must be stored.</summary>
        public event Action? Changed;

        public IReadOnlyList<DeviceProfile> All => _data.Profiles;
        public DeviceProfile Active
        {
            get
            {
                // Read every frame by the controls screen, so there is no lambda.
                foreach (DeviceProfile profile in _data.Profiles)
                {
                    if (profile.Id == _data.ActiveProfileId)
                    {
                        return profile;
                    }
                }

                return _data.Profiles[0];
            }
        }

        public bool CanCreate => _data.Profiles.Count < MaxProfiles;
        public bool CanDelete => _data.Profiles.Count > 1;

        public AxisAssignment? FindAxis(AxisRole role)
        {
            foreach (AxisAssignment axis in Active.Axes)
            {
                if (axis.Role == role)
                {
                    return axis;
                }
            }

            return null;
        }

        public ButtonAssignment? FindButton(RigButton button) => Active.Buttons.Find(b => b.Button == button);

        public void SetAxis(AxisAssignment axis)
        {
            if (!AxisCalibration.IsValid(axis))
            {
                throw new ArgumentException("Axis is not calibrated.", nameof(axis));
            }

            // One physical axis cannot steer and brake at the same time.
            Active.Axes.RemoveAll(a => a.Role == axis.Role || (a.Device == axis.Device && a.Control == axis.Control));
            Active.Axes.Add(axis);
            Changed?.Invoke();
        }

        public void SetButton(RigButton button, string device, string control)
        {
            Active.Buttons.RemoveAll(b => b.Button == button || (b.Device == device && b.Control == control));
            Active.Buttons.Add(new ButtonAssignment { Button = button, Device = device, Control = control });
            Changed?.Invoke();
        }

        public void SetWheelDegrees(int degrees)
        {
            Active.WheelDegrees = Limit(degrees);
            Changed?.Invoke();
        }

        /// <summary>Removes all assignments of the active profile.</summary>
        public void ClearActive()
        {
            Active.Axes.Clear();
            Active.Buttons.Clear();
            Changed?.Invoke();
        }

        /// <summary>Adds an empty profile and makes it active.</summary>
        public void Create()
        {
            if (!CanCreate)
            {
                return;
            }

            DeviceProfile profile = Empty(_data.Profiles);
            _data.Profiles.Add(profile);
            _data.ActiveProfileId = profile.Id;
            Changed?.Invoke();
        }

        public void DeleteActive()
        {
            if (CanDelete)
            {
                _data.Profiles.Remove(Active);
                _data.ActiveProfileId = _data.Profiles[0].Id;
                Changed?.Invoke();
            }
        }

        public void Select(int index)
        {
            if (index >= 0 && index < _data.Profiles.Count && _data.Profiles[index] != Active)
            {
                _data.ActiveProfileId = _data.Profiles[index].Id;
                Changed?.Invoke();
            }
        }

        /// <summary>
        /// Switches to the first profile whose equipment is fully connected. Keeps the active one when it fits or
        /// when nothing does.
        /// </summary>
        public void SelectFor(IReadOnlyList<string> connected)
        {
            if (Fits(Active, connected))
            {
                return;
            }

            int index = _data.Profiles.FindIndex(p => Fits(p, connected));
            if (index >= 0)
            {
                Select(index);
            }
        }

        public static void Sanitize(DeviceData data)
        {
            data.Profiles ??= new List<DeviceProfile>();
            data.Profiles.RemoveAll(p => p == null);
            if (data.Profiles.Count > MaxProfiles)
            {
                data.Profiles.RemoveRange(MaxProfiles, data.Profiles.Count - MaxProfiles);
            }

            var ids = new HashSet<string>();
            foreach (DeviceProfile profile in data.Profiles)
            {
                if (string.IsNullOrEmpty(profile.Id) || !ids.Add(profile.Id))
                {
                    profile.Id = FreeId(data.Profiles);
                    ids.Add(profile.Id);
                }

                profile.WheelDegrees = Limit(profile.WheelDegrees);
                profile.Axes ??= new List<AxisAssignment>();
                profile.Buttons ??= new List<ButtonAssignment>();
                var roles = new HashSet<AxisRole>();
                profile.Axes.RemoveAll(a => a == null || !AxisCalibration.IsValid(a) || !roles.Add(a.Role));
                var buttons = new HashSet<RigButton>();
                profile.Buttons.RemoveAll(b => b == null || string.IsNullOrEmpty(b.Device) || string.IsNullOrEmpty(b.Control)
                    || !Enum.IsDefined(typeof(RigButton), b.Button) || !buttons.Add(b.Button));
            }

            if (data.Profiles.Count == 0)
            {
                data.Profiles.Add(Empty(data.Profiles));
            }

            if (!data.Profiles.Exists(p => p.Id == data.ActiveProfileId))
            {
                data.ActiveProfileId = data.Profiles[0].Id;
            }
        }

        private static bool Fits(DeviceProfile profile, IReadOnlyList<string> connected)
        {
            foreach (AxisAssignment axis in profile.Axes)
            {
                if (!Contains(connected, axis.Device))
                {
                    return false;
                }
            }

            return profile.Axes.Count > 0;
        }

        private static bool Contains(IReadOnlyList<string> devices, string name)
        {
            for (int i = 0; i < devices.Count; i++)
            {
                if (devices[i] == name)
                {
                    return true;
                }
            }

            return false;
        }

        private static DeviceProfile Empty(List<DeviceProfile> existing) => new DeviceProfile { Id = FreeId(existing) };

        private static string FreeId(List<DeviceProfile> existing)
        {
            int number = 1;
            while (existing.Exists(p => p.Id == "rig" + number))
            {
                number++;
            }

            return "rig" + number;
        }

        private static int Limit(int degrees) => (int)MathUtil.Clamp(degrees, MinWheelDegrees, MaxWheelDegrees);
    }
}
