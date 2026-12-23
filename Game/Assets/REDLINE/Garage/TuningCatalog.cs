using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;

namespace Redline.Garage
{
    public enum GarageCategory { Appearance = 0, Suspension, Wheels, Transmission, Engine, Steering }

    public sealed class TuningParameter
    {
        internal TuningParameter(string id, GarageCategory category, float min, float max, float step, float defaultValue,
            int decimals, string unitKey)
        {
            Id = id;
            Category = category;
            Min = min;
            Max = max;
            Step = step;
            DefaultValue = defaultValue;
            Decimals = decimals;
            UnitKey = unitKey;
        }

        public string Id { get; }
        public string LabelKey => "tuning." + Id;
        public GarageCategory Category { get; }
        public float Min { get; }
        public float Max { get; }
        public float Step { get; }
        public float DefaultValue { get; }
        public int Decimals { get; }
        /// <summary>Localization key of the unit, or empty for a dimensionless value.</summary>
        public string UnitKey { get; }

        public float Limit(float value) => MathUtil.Snap(MathUtil.Finite(value, DefaultValue), Min, Max, Step);
    }

    public sealed class PaintOption
    {
        internal PaintOption(string id, string hex)
        {
            Id = id;
            Hex = hex;
        }

        /// <summary>Stable id stored in the save file.</summary>
        public string Id { get; }
        /// <summary>#RRGGBB</summary>
        public string Hex { get; }
        public string LabelKey => "paint." + Id;
    }

    /// <summary>Allowed tuning parameters, paints, liveries and built-in presets.</summary>
    public static class TuningCatalog
    {
        public const int GearCount = 6;
        private const float MinGearGap = 0.05f;

        public static readonly IReadOnlyList<TuningParameter> Parameters = new[]
        {
            new TuningParameter("ride_height", GarageCategory.Suspension, 50f, 150f, 1f, 85f, 0, "unit.mm"),
            new TuningParameter("stiffness_front", GarageCategory.Suspension, 20f, 180f, 2f, 90f, 0, "unit.n_per_mm"),
            new TuningParameter("stiffness_rear", GarageCategory.Suspension, 20f, 180f, 2f, 60f, 0, "unit.n_per_mm"),
            new TuningParameter("camber_front", GarageCategory.Wheels, -8f, 0f, 0.1f, -3f, 1, "unit.degree"),
            new TuningParameter("camber_rear", GarageCategory.Wheels, -5f, 0f, 0.1f, -1f, 1, "unit.degree"),
            new TuningParameter("diff_lock", GarageCategory.Transmission, 0f, 100f, 5f, 80f, 0, "unit.percent"),
            new TuningParameter("final_drive", GarageCategory.Transmission, 2.5f, 6f, 0.05f, 4.1f, 2, string.Empty),
            new TuningParameter("gear_1", GarageCategory.Transmission, 0.5f, 4.5f, 0.01f, 3.32f, 2, string.Empty),
            new TuningParameter("gear_2", GarageCategory.Transmission, 0.5f, 4.5f, 0.01f, 1.9f, 2, string.Empty),
            new TuningParameter("gear_3", GarageCategory.Transmission, 0.5f, 4.5f, 0.01f, 1.31f, 2, string.Empty),
            new TuningParameter("gear_4", GarageCategory.Transmission, 0.5f, 4.5f, 0.01f, 1f, 2, string.Empty),
            new TuningParameter("gear_5", GarageCategory.Transmission, 0.5f, 4.5f, 0.01f, 0.76f, 2, string.Empty),
            new TuningParameter("gear_6", GarageCategory.Transmission, 0.5f, 4.5f, 0.01f, 0.6f, 2, string.Empty),
            new TuningParameter("steering_angle", GarageCategory.Steering, 35f, 65f, 1f, 56f, 0, "unit.degree"),
        };

        public static readonly IReadOnlyList<PaintOption> BodyPaints = new[]
        {
            new PaintOption("olive", "#777041"),
            new PaintOption("silver", "#8A8D93"),
            new PaintOption("white", "#D9D8D3"),
            new PaintOption("red", "#A31A17"),
            new PaintOption("graphite", "#24262A"),
        };

        public static readonly IReadOnlyList<PaintOption> WheelPaints = new[]
        {
            new PaintOption("gold", "#B58943"),
            new PaintOption("silver", "#8A8D93"),
            new PaintOption("white", "#D9D8D3"),
            new PaintOption("graphite", "#24262A"),
        };

        public static readonly IReadOnlyList<string> Liveries = new[] { "redline", "stripe", "none" };

        public static readonly IReadOnlyList<string> BuiltInPresets = new[] { "drift", "street", "grip" };

        private static readonly Dictionary<string, TuningParameter> ById = BuildIndex();

        public static bool TryGet(string id, out TuningParameter? parameter) => ById.TryGetValue(id, out parameter);

        public static VehicleSetup CreateDefault() => CreatePreset("drift");

        public static VehicleSetup CreatePreset(string id)
        {
            var setup = new VehicleSetup
            {
                BodyColor = BodyPaints[0].Id,
                WheelColor = WheelPaints[0].Id,
                Livery = Liveries[0],
            };
            foreach (TuningParameter parameter in Parameters)
            {
                setup.Parameters[parameter.Id] = parameter.DefaultValue;
            }

            switch (id)
            {
                case "drift":
                    break;
                case "street":
                    Override(setup, 110f, 50f, 40f, -1f, -0.5f, 40f, 3.7f, 42f);
                    break;
                case "grip":
                    Override(setup, 75f, 120f, 100f, -2.5f, -1.8f, 55f, 4.3f, 40f);
                    break;
                default:
                    throw new ArgumentException("Unknown preset: " + id, nameof(id));
            }

            return setup;
        }

        /// <summary>Repairs damaged or outdated data in place: unknown ids, missing values, ranges, gear order.</summary>
        public static void Sanitize(VehicleSetup setup)
        {
            setup.BodyColor = KnownPaint(BodyPaints, setup.BodyColor);
            setup.WheelColor = KnownPaint(WheelPaints, setup.WheelColor);
            setup.Livery = Contains(Liveries, setup.Livery) ? setup.Livery : Liveries[0];

            var clean = new Dictionary<string, float>(Parameters.Count);
            foreach (TuningParameter parameter in Parameters)
            {
                bool stored = setup.Parameters != null && setup.Parameters.TryGetValue(parameter.Id, out _);
                clean[parameter.Id] = parameter.Limit(stored ? setup.Parameters![parameter.Id] : parameter.DefaultValue);
            }

            setup.Parameters = clean;
            if (!HasValidGearOrder(setup))
            {
                for (int gear = 1; gear <= GearCount; gear++)
                {
                    setup.Parameters[GearId(gear)] = ById[GearId(gear)].DefaultValue;
                }
            }
        }

        public static string GearId(int gear) => "gear_" + gear;

        /// <summary>Every next gear must be longer than the previous one.</summary>
        public static bool HasValidGearOrder(VehicleSetup setup)
        {
            for (int gear = 2; gear <= GearCount; gear++)
            {
                if (setup.Parameters[GearId(gear)] > setup.Parameters[GearId(gear - 1)] - MinGearGap + 0.0001f)
                {
                    return false;
                }
            }

            return true;
        }

        /// <summary>Limits a gear ratio by its neighbours, so an invalid order cannot be entered.</summary>
        internal static float LimitGear(VehicleSetup setup, string id, float value)
        {
            for (int gear = 1; gear <= GearCount; gear++)
            {
                if (GearId(gear) != id)
                {
                    continue;
                }

                if (gear > 1)
                {
                    value = Math.Min(value, setup.Parameters[GearId(gear - 1)] - MinGearGap);
                }

                if (gear < GearCount)
                {
                    value = Math.Max(value, setup.Parameters[GearId(gear + 1)] + MinGearGap);
                }

                return ById[id].Limit(value);
            }

            return value;
        }

        public static string BodyHex(VehicleSetup setup) => FindHex(BodyPaints, setup.BodyColor);

        public static string WheelHex(VehicleSetup setup) => FindHex(WheelPaints, setup.WheelColor);

        private static string FindHex(IReadOnlyList<PaintOption> paints, string id)
        {
            foreach (PaintOption paint in paints)
            {
                if (paint.Id == id)
                {
                    return paint.Hex;
                }
            }

            return paints[0].Hex;
        }

        private static string KnownPaint(IReadOnlyList<PaintOption> paints, string id)
        {
            foreach (PaintOption paint in paints)
            {
                if (paint.Id == id)
                {
                    return id;
                }
            }

            return paints[0].Id;
        }

        internal static bool Contains(IReadOnlyList<string> values, string value)
        {
            foreach (string item in values)
            {
                if (item == value)
                {
                    return true;
                }
            }

            return false;
        }

        private static void Override(VehicleSetup setup, float height, float front, float rear, float camberFront,
            float camberRear, float diff, float finalDrive, float angle)
        {
            setup.Parameters["ride_height"] = height;
            setup.Parameters["stiffness_front"] = front;
            setup.Parameters["stiffness_rear"] = rear;
            setup.Parameters["camber_front"] = camberFront;
            setup.Parameters["camber_rear"] = camberRear;
            setup.Parameters["diff_lock"] = diff;
            setup.Parameters["final_drive"] = finalDrive;
            setup.Parameters["steering_angle"] = angle;
        }

        private static Dictionary<string, TuningParameter> BuildIndex()
        {
            var index = new Dictionary<string, TuningParameter>();
            foreach (TuningParameter parameter in Parameters)
            {
                index.Add(parameter.Id, parameter);
            }

            return index;
        }
    }
}
