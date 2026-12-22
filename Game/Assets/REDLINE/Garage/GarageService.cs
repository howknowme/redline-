using System;
using System.Collections.Generic;
using Redline.Data;

namespace Redline.Garage
{
    /// <summary>
    /// Edit session of the garage. Stores and validates values and raises events for the model and physics;
    /// it does not simulate anything itself.
    /// </summary>
    public sealed class GarageService
    {
        public const int MaxUserPresets = 8;

        private readonly GarageData _data;

        public GarageService(GarageData data)
        {
            _data = data ?? throw new ArgumentNullException(nameof(data));
            Sanitize(_data);
            Draft = _data.Current.Clone();
        }

        /// <summary>Setup accepted by the player and stored in the save file.</summary>
        public VehicleSetup Applied => _data.Current;

        public VehicleSetup Draft { get; private set; }

        public IReadOnlyList<VehiclePreset> UserPresets => _data.Presets;

        public bool IsDirty => !AreEqual(Applied, Draft);

        /// <summary>Live appearance preview: raised on every paint or livery change.</summary>
        public event Action<VehicleSetup>? AppearanceChanged;
        /// <summary>Arguments: parameter id, new value.</summary>
        public event Action<string, float>? ParameterChanged;
        /// <summary>The whole draft was replaced (reset, preset, cancel).</summary>
        public event Action? DraftReplaced;
        /// <summary>The setup is accepted; physics and save should take it.</summary>
        public event Action<VehicleSetup>? SetupApplied;
        public event Action? PresetsChanged;

        public static void Sanitize(GarageData data)
        {
            data.Current ??= TuningCatalog.CreateDefault();
            data.Presets ??= new List<VehiclePreset>();
            TuningCatalog.Sanitize(data.Current);
            data.Presets.RemoveAll(p => p == null || string.IsNullOrEmpty(p.Id) || p.Setup == null);
            if (data.Presets.Count > MaxUserPresets)
            {
                data.Presets.RemoveRange(MaxUserPresets, data.Presets.Count - MaxUserPresets);
            }

            foreach (VehiclePreset preset in data.Presets)
            {
                TuningCatalog.Sanitize(preset.Setup);
            }
        }

        /// <returns>The value that was actually stored after limiting.</returns>
        public float SetParameter(string id, float value)
        {
            if (!TuningCatalog.TryGet(id, out TuningParameter? parameter))
            {
                throw new ArgumentException("Unknown tuning parameter: " + id, nameof(id));
            }

            float limited = TuningCatalog.LimitGear(Draft, id, parameter!.Limit(value));
            if (Math.Abs(Draft.Parameters[id] - limited) > 0.00001f)
            {
                Draft.Parameters[id] = limited;
                ParameterChanged?.Invoke(id, limited);
            }

            return limited;
        }

        public void SetBodyColor(string id) => ChangeAppearance(() => Draft.BodyColor = id);

        public void SetWheelColor(string id) => ChangeAppearance(() => Draft.WheelColor = id);

        public void SetLivery(string id) => ChangeAppearance(() => Draft.Livery = id);

        public void Apply()
        {
            TuningCatalog.Sanitize(Draft);
            _data.Current = Draft.Clone();
            SetupApplied?.Invoke(_data.Current);
        }

        public void CancelDraft() => ReplaceDraft(Applied.Clone());

        /// <summary>Restores factory values in the draft. Nothing is stored until <see cref="Apply"/>.</summary>
        public void Reset() => ReplaceDraft(TuningCatalog.CreateDefault());

        public void LoadBuiltInPreset(string id)
        {
            VehicleSetup setup = TuningCatalog.CreatePreset(id);
            // A built-in preset describes handling, so the player's paint stays.
            setup.BodyColor = Draft.BodyColor;
            setup.WheelColor = Draft.WheelColor;
            setup.Livery = Draft.Livery;
            ReplaceDraft(setup);
        }

        public bool LoadUserPreset(string id)
        {
            VehiclePreset? preset = _data.Presets.Find(p => p.Id == id);
            if (preset == null)
            {
                return false;
            }

            ReplaceDraft(preset.Setup.Clone());
            return true;
        }

        /// <returns>The new preset, or null when the limit is reached.</returns>
        public VehiclePreset? SavePreset()
        {
            if (_data.Presets.Count >= MaxUserPresets)
            {
                return null;
            }

            int number = 1;
            while (_data.Presets.Exists(p => p.Number == number))
            {
                number++;
            }

            var preset = new VehiclePreset { Id = "user_" + Guid.NewGuid().ToString("N"), Number = number, Setup = Draft.Clone() };
            _data.Presets.Add(preset);
            PresetsChanged?.Invoke();
            return preset;
        }

        public bool DeletePreset(string id)
        {
            if (_data.Presets.RemoveAll(p => p.Id == id) == 0)
            {
                return false;
            }

            PresetsChanged?.Invoke();
            return true;
        }

        private void ChangeAppearance(Action change)
        {
            change();
            TuningCatalog.Sanitize(Draft);
            AppearanceChanged?.Invoke(Draft);
        }

        private void ReplaceDraft(VehicleSetup setup)
        {
            Draft = setup;
            DraftReplaced?.Invoke();
            AppearanceChanged?.Invoke(Draft);
        }

        private static bool AreEqual(VehicleSetup a, VehicleSetup b)
        {
            if (a.BodyColor != b.BodyColor || a.WheelColor != b.WheelColor || a.Livery != b.Livery)
            {
                return false;
            }

            foreach (TuningParameter parameter in TuningCatalog.Parameters)
            {
                if (Math.Abs(a.Parameters[parameter.Id] - b.Parameters[parameter.Id]) > 0.00001f)
                {
                    return false;
                }
            }

            return true;
        }
    }
}
