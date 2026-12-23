using System;
using System.Collections.Generic;
using Redline.Data;

namespace Redline.Settings
{
    /// <summary>Declarative list of all settings. The UI, validation and reset are generated from it.</summary>
    public sealed class SettingsCatalog
    {
        public const string ResolutionId = "resolution";

        public static readonly IReadOnlyList<DisplayResolution> SupportedResolutions = new[]
        {
            new DisplayResolution(1920, 1080),
            new DisplayResolution(2560, 1440),
            new DisplayResolution(3440, 1440),
            new DisplayResolution(3840, 2160),
        };

        private static readonly int[] FpsLimits = { 0, 60, 90, 120, 144, 165, 240 };
        private static readonly string[] LanguageIds = { "ru", "en" };
        private static readonly IReadOnlyList<OptionLabel> NoOptions = Array.Empty<OptionLabel>();
        private static readonly string[] TierKeys = { "option.off", "option.low", "option.medium", "option.high" };

        private readonly List<SettingDescriptor> _items = new List<SettingDescriptor>();
        private readonly Dictionary<string, SettingDescriptor> _byId = new Dictionary<string, SettingDescriptor>();

        /// <param name="resolutions">Modes the current display can show, sorted ascending.</param>
        public SettingsCatalog(IReadOnlyList<DisplayResolution> resolutions)
        {
            if (resolutions == null || resolutions.Count == 0)
            {
                throw new ArgumentException("At least one resolution is required.", nameof(resolutions));
            }

            AddGraphics(resolutions);
            AddAudio();
            AddControls();
            AddInterface();
            AddGameplay();
        }

        public IReadOnlyList<SettingDescriptor> Items => _items;

        public SettingDescriptor this[string id] => _byId[id];

        /// <summary>Repairs every value in place. Never throws on damaged data.</summary>
        public void Sanitize(SettingsData data)
        {
            var defaults = new SettingsData();
            foreach (SettingDescriptor item in _items)
            {
                item.Sanitize(data, defaults);
            }

            data.Controls.BindingOverrides ??= string.Empty;
        }

        public void ResetSection(SettingsData data, SettingsSection section)
        {
            var defaults = new SettingsData();
            foreach (SettingDescriptor item in _items)
            {
                if (item.Section == section)
                {
                    item.Set(data, item.Get(defaults), defaults);
                }
            }

            if (section == SettingsSection.Controls)
            {
                data.Controls.BindingOverrides = string.Empty;
            }
        }

        public bool AreEqual(SettingsData a, SettingsData b)
        {
            foreach (SettingDescriptor item in _items)
            {
                if (Math.Abs(item.Get(a) - item.Get(b)) > 0.0001f)
                {
                    return false;
                }
            }

            return a.Controls.BindingOverrides == b.Controls.BindingOverrides;
        }

        private void AddGraphics(IReadOnlyList<DisplayResolution> resolutions)
        {
            const SettingsSection s = SettingsSection.Graphics;
            var labels = new OptionLabel[resolutions.Count];
            for (int i = 0; i < labels.Length; i++)
            {
                labels[i] = OptionLabel.Literal(resolutions[i].ToString());
            }

            Choice(ResolutionId, s, labels, d => FindResolution(resolutions, d.Graphics), (d, v) =>
            {
                d.Graphics.Width = resolutions[v].Width;
                d.Graphics.Height = resolutions[v].Height;
            });
            Choice("display_mode", s, Keys("option.windowed", "option.borderless", "option.fullscreen"),
                d => (int)d.Graphics.DisplayMode, (d, v) => d.Graphics.DisplayMode = (DisplayMode)v);
            Toggle("vsync", s, d => d.Graphics.VSync, (d, v) => d.Graphics.VSync = v);

            var fps = new OptionLabel[FpsLimits.Length];
            for (int i = 0; i < fps.Length; i++)
            {
                fps[i] = i == 0 ? OptionLabel.Key("option.unlimited") : OptionLabel.Literal(FpsLimits[i].ToString());
            }

            Choice("fps_limit", s, fps, d => Array.IndexOf(FpsLimits, d.Graphics.FpsLimit),
                (d, v) => d.Graphics.FpsLimit = FpsLimits[v]);
            Choice("shadows", s, Keys(TierKeys), d => (int)d.Graphics.Shadows,
                (d, v) => d.Graphics.Shadows = (QualityTier)v);
            Choice("textures", s, Keys("option.low", "option.medium", "option.high"), d => (int)d.Graphics.Textures - 1,
                (d, v) => d.Graphics.Textures = (QualityTier)(v + 1));
            Choice("antialiasing", s, new[]
            {
                OptionLabel.Key("option.off"), OptionLabel.Literal("MSAA 2×"),
                OptionLabel.Literal("MSAA 4×"), OptionLabel.Literal("MSAA 8×"),
            }, d => (int)d.Graphics.AntiAliasing, (d, v) => d.Graphics.AntiAliasing = (AntiAliasing)v);
            Toggle("motion_blur", s, d => d.Graphics.MotionBlur, (d, v) => d.Graphics.MotionBlur = v, FeatureId.MotionBlur);
            Choice("smoke", s, Keys(TierKeys), d => (int)d.Graphics.Smoke,
                (d, v) => d.Graphics.Smoke = (QualityTier)v, FeatureId.Smoke);
        }

        private void AddAudio()
        {
            const SettingsSection s = SettingsSection.Audio;
            Volume("volume_master", d => d.Audio.Master, (d, v) => d.Audio.Master = v, FeatureId.None);
            Volume("volume_engine", d => d.Audio.Engine, (d, v) => d.Audio.Engine = v, FeatureId.EngineAudio);
            Volume("volume_tyres", d => d.Audio.Tyres, (d, v) => d.Audio.Tyres = v, FeatureId.TyreAudio);
            Volume("volume_environment", d => d.Audio.Environment, (d, v) => d.Audio.Environment = v, FeatureId.EnvironmentAudio);
            Volume("volume_music", d => d.Audio.Music, (d, v) => d.Audio.Music = v, FeatureId.Music);
            Volume("volume_interface", d => d.Audio.Interface, (d, v) => d.Audio.Interface = v, FeatureId.None);

            void Volume(string id, Func<SettingsData, float> get, Action<SettingsData, float> set, FeatureId feature) =>
                Slider(id, s, 0f, 1f, 0.05f, ValueFormat.Percent, get, set, feature);
        }

        private void AddControls()
        {
            const SettingsSection s = SettingsSection.Controls;
            Slider("steering_sensitivity", s, 0.2f, 3f, 0.1f, ValueFormat.Multiplier,
                d => d.Controls.SteeringSensitivity, (d, v) => d.Controls.SteeringSensitivity = v);
            Slider("steering_linearity", s, 1f, 3f, 0.1f, ValueFormat.Multiplier,
                d => d.Controls.SteeringLinearity, (d, v) => d.Controls.SteeringLinearity = v);
            Slider("stick_deadzone", s, 0f, 0.5f, 0.01f, ValueFormat.Percent,
                d => d.Controls.StickDeadZone, (d, v) => d.Controls.StickDeadZone = v);
            Slider("trigger_deadzone", s, 0f, 0.5f, 0.01f, ValueFormat.Percent,
                d => d.Controls.TriggerDeadZone, (d, v) => d.Controls.TriggerDeadZone = v);
            Slider("camera_sensitivity", s, 0.2f, 3f, 0.1f, ValueFormat.Multiplier,
                d => d.Controls.CameraSensitivity, (d, v) => d.Controls.CameraSensitivity = v, FeatureId.GameplayCamera);
            Slider("wheel_rotation", s, 180f, 1080f, 30f, ValueFormat.Degrees,
                d => d.Controls.WheelRotationDegrees, (d, v) => d.Controls.WheelRotationDegrees = (int)Math.Round(v),
                FeatureId.SteeringWheel);
        }

        private void AddInterface()
        {
            const SettingsSection s = SettingsSection.Interface;
            Choice("language", s, new[] { OptionLabel.Literal("Русский"), OptionLabel.Literal("English") },
                d => Array.IndexOf(LanguageIds, d.Interface.Language), (d, v) => d.Interface.Language = LanguageIds[v]);
            Choice("speed_unit", s, Keys("unit.kmh", "unit.mph"), d => (int)d.Interface.SpeedUnit,
                (d, v) => d.Interface.SpeedUnit = (SpeedUnit)v);
            Slider("hud_scale", s, 0.8f, 1.3f, 0.05f, ValueFormat.Percent,
                d => d.Interface.HudScale, (d, v) => d.Interface.HudScale = v);
            Slider("hud_opacity", s, 0.3f, 1f, 0.05f, ValueFormat.Percent,
                d => d.Interface.HudOpacity, (d, v) => d.Interface.HudOpacity = v);
            Toggle("show_score", s, d => d.Interface.ShowScore, (d, v) => d.Interface.ShowScore = v);
            Toggle("show_tachometer", s, d => d.Interface.ShowTachometer, (d, v) => d.Interface.ShowTachometer = v);
            Toggle("show_drift_angle", s, d => d.Interface.ShowDriftAngle, (d, v) => d.Interface.ShowDriftAngle = v);
            Toggle("reduced_motion", s, d => d.Interface.ReducedMotion, (d, v) => d.Interface.ReducedMotion = v);
        }

        private void AddGameplay()
        {
            const SettingsSection s = SettingsSection.Gameplay;
            Toggle("pause_on_focus_loss", s, d => d.Gameplay.PauseOnFocusLoss, (d, v) => d.Gameplay.PauseOnFocusLoss = v);
            Toggle("automatic_transmission", s, d => d.Gameplay.AutomaticTransmission,
                (d, v) => d.Gameplay.AutomaticTransmission = v, FeatureId.Vehicle);
            Toggle("countersteer_assist", s, d => d.Gameplay.CounterSteerAssist,
                (d, v) => d.Gameplay.CounterSteerAssist = v, FeatureId.Vehicle);
            Toggle("show_ghost", s, d => d.Gameplay.ShowGhost, (d, v) => d.Gameplay.ShowGhost = v, FeatureId.Ghost);
        }

        /// <summary>Unknown stored resolution falls back to the largest available mode that is not bigger than it.</summary>
        private static int FindResolution(IReadOnlyList<DisplayResolution> list, GraphicsSettings graphics)
        {
            int fallback = 0;
            for (int i = 0; i < list.Count; i++)
            {
                if (list[i].Width == graphics.Width && list[i].Height == graphics.Height)
                {
                    return i;
                }

                if (list[i].Width <= graphics.Width && list[i].Height <= graphics.Height)
                {
                    fallback = i;
                }
            }

            return fallback;
        }

        private static OptionLabel[] Keys(params string[] keys)
        {
            var labels = new OptionLabel[keys.Length];
            for (int i = 0; i < keys.Length; i++)
            {
                labels[i] = OptionLabel.Key(keys[i]);
            }

            return labels;
        }

        private void Slider(string id, SettingsSection section, float min, float max, float step, ValueFormat format,
            Func<SettingsData, float> get, Action<SettingsData, float> set, FeatureId feature = FeatureId.None) =>
            Add(new SettingDescriptor(id, section, SettingKind.Slider, feature, min, max, step, format, NoOptions, get, set));

        private void Toggle(string id, SettingsSection section, Func<SettingsData, bool> get,
            Action<SettingsData, bool> set, FeatureId feature = FeatureId.None) =>
            Add(new SettingDescriptor(id, section, SettingKind.Toggle, feature, 0f, 1f, 1f, ValueFormat.Number, NoOptions,
                d => get(d) ? 1f : 0f, (d, v) => set(d, v > 0.5f)));

        private void Choice(string id, SettingsSection section, IReadOnlyList<OptionLabel> options,
            Func<SettingsData, int> get, Action<SettingsData, int> set, FeatureId feature = FeatureId.None) =>
            Add(new SettingDescriptor(id, section, SettingKind.Choice, feature, 0f, options.Count - 1, 1f,
                ValueFormat.Number, options, d => get(d), (d, v) => set(d, (int)Math.Round(v))));

        private void Add(SettingDescriptor item)
        {
            _items.Add(item);
            _byId.Add(item.Id, item);
        }
    }
}
