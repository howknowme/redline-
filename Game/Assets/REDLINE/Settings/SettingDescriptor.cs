using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;

namespace Redline.Settings
{
    public enum SettingsSection { Graphics = 0, Audio, Controls, Interface, Gameplay }

    public enum SettingKind { Slider, Toggle, Choice }

    public enum ValueFormat { Number, Percent, Multiplier, Degrees }

    public readonly struct OptionLabel
    {
        private OptionLabel(string text, bool isKey)
        {
            Text = text;
            IsKey = isKey;
        }

        public string Text { get; }
        /// <summary>True when <see cref="Text"/> is a localization key, false when it is shown as is.</summary>
        public bool IsKey { get; }

        public static OptionLabel Key(string key) => new OptionLabel(key, true);
        public static OptionLabel Literal(string text) => new OptionLabel(text, false);
    }

    /// <summary>One setting: how to read, write, limit and present it. Values travel as float; choices use the option index.</summary>
    public sealed class SettingDescriptor
    {
        private readonly Func<SettingsData, float> _get;
        private readonly Action<SettingsData, float> _set;

        internal SettingDescriptor(string id, SettingsSection section, SettingKind kind, FeatureId feature,
            float min, float max, float step, ValueFormat format, IReadOnlyList<OptionLabel> options,
            Func<SettingsData, float> get, Action<SettingsData, float> set)
        {
            Id = id;
            Section = section;
            Kind = kind;
            Feature = feature;
            Min = min;
            Max = max;
            Step = step;
            Format = format;
            Options = options;
            _get = get;
            _set = set;
        }

        public string Id { get; }
        public string LabelKey => "settings." + Id;
        public SettingsSection Section { get; }
        public SettingKind Kind { get; }
        /// <summary>System this setting depends on. The row is disabled while the feature is missing.</summary>
        public FeatureId Feature { get; }
        public float Min { get; }
        public float Max { get; }
        public float Step { get; }
        public ValueFormat Format { get; }
        public IReadOnlyList<OptionLabel> Options { get; }

        public float Get(SettingsData data) => _get(data);

        /// <summary>Writes a value after limiting it to the allowed range and step.</summary>
        public void Set(SettingsData data, float value, SettingsData defaults)
        {
            float safe = MathUtil.IsFinite(value) ? value : _get(defaults);
            _set(data, MathUtil.Snap(safe, Min, Max, Step));
        }

        public void Sanitize(SettingsData data, SettingsData defaults)
        {
            float value = _get(data);
            bool unknownChoice = Kind == SettingKind.Choice && (value < Min || value > Max);
            Set(data, unknownChoice ? _get(defaults) : value, defaults);
        }
    }
}
