using System;
using System.Collections.Generic;
using Redline.Contracts;
using Redline.Data;

namespace Redline.Core
{
    /// <summary>
    /// Connection point for systems built in later stages (physics, camera, track, effects).
    /// Everything starts as <see cref="MissingSystem"/>; see Documentation/INTEGRATION.md.
    /// </summary>
    public sealed class RuntimeSystems
    {
        private readonly HashSet<FeatureId> _features = new HashSet<FeatureId>();

        public IVehicleTelemetry Vehicle { get; private set; } = MissingSystem.Instance;
        public IDriftTelemetry Drift { get; private set; } = MissingSystem.Instance;
        public IVehicleController Controller { get; private set; } = MissingSystem.Instance;
        public IVehicleCustomization Customization { get; private set; } = MissingSystem.Instance;
        public IVehicleTuning Tuning { get; private set; } = MissingSystem.Instance;
        public ICameraController Camera { get; private set; } = MissingSystem.Instance;
        public ITrackProvider Track { get; private set; } = MissingSystem.Instance;

        public IRunLoader Loader { get; private set; } = MissingSystem.Instance;
        public IReplaySource ReplaySource { get; private set; } = MissingSystem.Instance;
        public IReplayTarget Ghost { get; private set; } = MissingSystem.Instance;

        public event Action? Changed;

        /// <summary>A run needs a track to key records and a vehicle to produce data.</summary>
        public bool CanStartRun => Vehicle.IsAvailable && Drift.IsAvailable && Track.IsAvailable;

        public void RegisterVehicle(IVehicleTelemetry telemetry, IDriftTelemetry drift, IVehicleController controller)
        {
            Vehicle = telemetry ?? throw new ArgumentNullException(nameof(telemetry));
            Drift = drift ?? throw new ArgumentNullException(nameof(drift));
            Controller = controller ?? throw new ArgumentNullException(nameof(controller));
            Changed?.Invoke();
        }

        public void UnregisterVehicle() =>
            RegisterVehicle(MissingSystem.Instance, MissingSystem.Instance, MissingSystem.Instance);

        public void RegisterCustomization(IVehicleCustomization? customization)
        {
            Customization = customization ?? MissingSystem.Instance;
            Changed?.Invoke();
        }

        public void RegisterTuning(IVehicleTuning? tuning)
        {
            Tuning = tuning ?? MissingSystem.Instance;
            Changed?.Invoke();
        }

        public void RegisterCamera(ICameraController? camera)
        {
            Camera = camera ?? MissingSystem.Instance;
            Changed?.Invoke();
        }

        public void RegisterTrack(ITrackProvider? track)
        {
            Track = track ?? MissingSystem.Instance;
            Changed?.Invoke();
        }

        public void RegisterLoader(IRunLoader? loader)
        {
            Loader = loader ?? MissingSystem.Instance;
            Changed?.Invoke();
        }

        /// <param name="source">State of the player's car for recording.</param>
        /// <param name="ghost">Second visible car that repeats a recording.</param>
        public void RegisterReplay(IReplaySource? source, IReplayTarget? ghost)
        {
            ReplaySource = source ?? MissingSystem.Instance;
            Ghost = ghost ?? MissingSystem.Instance;
            Changed?.Invoke();
        }

        /// <summary>Unlocks a setting whose system has no contract of its own (smoke, motion blur, audio buses).</summary>
        public void SetFeature(FeatureId feature, bool available)
        {
            bool changed = available ? _features.Add(feature) : _features.Remove(feature);
            if (changed)
            {
                Changed?.Invoke();
            }
        }

        public bool IsFeatureAvailable(FeatureId feature)
        {
            switch (feature)
            {
                case FeatureId.None:
                    return true;
                case FeatureId.Vehicle:
                    return Controller.IsAvailable;
                case FeatureId.VehicleTuning:
                    return Tuning.IsAvailable;
                case FeatureId.GameplayCamera:
                    return Camera.IsAvailable;
                case FeatureId.Ghost:
                    return Ghost.IsAvailable && ReplaySource.IsAvailable;
                default:
                    return _features.Contains(feature);
            }
        }
    }
}
