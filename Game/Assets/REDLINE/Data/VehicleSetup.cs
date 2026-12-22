using System.Collections.Generic;

namespace Redline.Data
{
    /// <summary>Complete vehicle configuration: appearance ids plus numeric tuning values keyed by parameter id.</summary>
    public sealed class VehicleSetup
    {
        public string BodyColor { get; set; } = string.Empty;
        public string WheelColor { get; set; } = string.Empty;
        public string Livery { get; set; } = string.Empty;
        public Dictionary<string, float> Parameters { get; set; } = new Dictionary<string, float>();

        public VehicleSetup Clone() => new VehicleSetup
        {
            BodyColor = BodyColor,
            WheelColor = WheelColor,
            Livery = Livery,
            Parameters = new Dictionary<string, float>(Parameters),
        };
    }

    public sealed class VehiclePreset
    {
        public string Id { get; set; } = string.Empty;
        /// <summary>User presets are numbered; the visible name is localized at display time.</summary>
        public int Number { get; set; }
        public VehicleSetup Setup { get; set; } = new VehicleSetup();
    }

    public sealed class GarageData
    {
        public VehicleSetup Current { get; set; } = new VehicleSetup();
        public List<VehiclePreset> Presets { get; set; } = new List<VehiclePreset>();
    }
}
