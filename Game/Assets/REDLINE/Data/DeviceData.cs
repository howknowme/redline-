using System.Collections.Generic;

namespace Redline.Data
{
    /// <summary>Wheels, pedals, handbrakes and shifters configured by the player.</summary>
    public sealed class DeviceData
    {
        public string ActiveProfileId { get; set; } = string.Empty;
        public List<DeviceProfile> Profiles { get; set; } = new List<DeviceProfile>();
    }

    /// <summary>One set of equipment. Its parts may come from different devices.</summary>
    public sealed class DeviceProfile
    {
        public string Id { get; set; } = string.Empty;
        /// <summary>Lock-to-lock rotation set in the wheel driver.</summary>
        public int WheelDegrees { get; set; } = 900;
        public List<AxisAssignment> Axes { get; set; } = new List<AxisAssignment>();
        public List<ButtonAssignment> Buttons { get; set; } = new List<ButtonAssignment>();
    }

    /// <summary>
    /// Calibrated axis. Pedals: Low is released, High is pressed. Steering: Low is full left, High is full right.
    /// Low may be greater than High when the device reports an inverted axis.
    /// </summary>
    public sealed class AxisAssignment
    {
        public AxisRole Role { get; set; }
        public string Device { get; set; } = string.Empty;
        public string Control { get; set; } = string.Empty;
        public float Low { get; set; }
        /// <summary>Straight-ahead position. Used by steering only.</summary>
        public float Center { get; set; }
        public float High { get; set; } = 1f;
    }

    public sealed class ButtonAssignment
    {
        public RigButton Button { get; set; }
        public string Device { get; set; } = string.Empty;
        public string Control { get; set; } = string.Empty;
    }
}
