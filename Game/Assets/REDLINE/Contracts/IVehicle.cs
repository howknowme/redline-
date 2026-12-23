using Redline.Data;

namespace Redline.Contracts
{
    /// <summary>Read-only dashboard values. Implemented by the vehicle simulation, consumed by the HUD.</summary>
    public interface IVehicleTelemetry
    {
        /// <summary>False until a real vehicle feeds data. Consumers must hide readouts instead of showing zeros.</summary>
        bool IsAvailable { get; }
        float SpeedKmh { get; }
        float Rpm { get; }
        float RedlineRpm { get; }
        float MaxRpm { get; }
        /// <summary>-1 reverse, 0 neutral, 1..n forward.</summary>
        int Gear { get; }
        bool HandbrakeEngaged { get; }
    }

    public interface IDriftTelemetry
    {
        bool IsAvailable { get; }
        DriftSample Sample { get; }
    }

    public interface IVehicleController
    {
        bool IsAvailable { get; }
        void SetControls(in VehicleControls controls);
        /// <summary>Positive shifts up, negative shifts down.</summary>
        void RequestShift(int direction);
        /// <summary>H-pattern shifter: -1 reverse, 0 neutral, 1..7 forward.</summary>
        void SelectGear(int gear);
        void ToggleHeadlights();
        /// <summary>Puts the vehicle back on the track, upright, near its last valid position.</summary>
        void Recover();
        /// <summary>Returns the vehicle to the start position and clears its motion.</summary>
        void ResetToStart();
        void SetFrozen(bool frozen);
    }

    /// <summary>Appearance of the visible car model.</summary>
    public interface IVehicleCustomization
    {
        bool IsAvailable { get; }
        void ApplyAppearance(VehicleSetup setup);
    }

    /// <summary>Numeric tuning consumed by the physics model.</summary>
    public interface IVehicleTuning
    {
        bool IsAvailable { get; }
        void ApplyTuning(VehicleSetup setup);
    }
}
