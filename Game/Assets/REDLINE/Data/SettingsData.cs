namespace Redline.Data
{
    public sealed class SettingsData
    {
        public GraphicsSettings Graphics { get; set; } = new GraphicsSettings();
        public AudioSettings Audio { get; set; } = new AudioSettings();
        public ControlSettings Controls { get; set; } = new ControlSettings();
        public InterfaceSettings Interface { get; set; } = new InterfaceSettings();
        public GameplaySettings Gameplay { get; set; } = new GameplaySettings();

        public SettingsData Clone() => new SettingsData
        {
            Graphics = Graphics.Clone(),
            Audio = Audio.Clone(),
            Controls = Controls.Clone(),
            Interface = Interface.Clone(),
            Gameplay = Gameplay.Clone(),
        };
    }

    public sealed class GraphicsSettings
    {
        public int Width { get; set; } = 1920;
        public int Height { get; set; } = 1080;
        public DisplayMode DisplayMode { get; set; } = DisplayMode.Borderless;
        public bool VSync { get; set; } = true;
        /// <summary>0 means unlimited.</summary>
        public int FpsLimit { get; set; }
        public QualityTier Shadows { get; set; } = QualityTier.High;
        public QualityTier Textures { get; set; } = QualityTier.High;
        public AntiAliasing AntiAliasing { get; set; } = AntiAliasing.Msaa4x;
        public bool MotionBlur { get; set; } = true;
        public QualityTier Smoke { get; set; } = QualityTier.High;

        public GraphicsSettings Clone() => (GraphicsSettings)MemberwiseClone();

        public bool SameDisplay(GraphicsSettings other) =>
            Width == other.Width && Height == other.Height && DisplayMode == other.DisplayMode;

        public void CopyDisplayFrom(GraphicsSettings other)
        {
            Width = other.Width;
            Height = other.Height;
            DisplayMode = other.DisplayMode;
        }
    }

    public sealed class AudioSettings
    {
        public float Master { get; set; } = 0.8f;
        public float Engine { get; set; } = 0.8f;
        public float Tyres { get; set; } = 0.8f;
        public float Environment { get; set; } = 0.7f;
        public float Music { get; set; } = 0.6f;
        public float Interface { get; set; } = 0.7f;

        public AudioSettings Clone() => (AudioSettings)MemberwiseClone();
    }

    public sealed class ControlSettings
    {
        public float SteeringSensitivity { get; set; } = 1f;
        public float SteeringLinearity { get; set; } = 1.4f;
        public float StickDeadZone { get; set; } = 0.12f;
        public float TriggerDeadZone { get; set; } = 0.05f;
        public float CameraSensitivity { get; set; } = 1f;
        public int WheelRotationDegrees { get; set; } = 900;
        /// <summary>Opaque payload owned by the input module. Empty means default bindings.</summary>
        public string BindingOverrides { get; set; } = string.Empty;

        public ControlSettings Clone() => (ControlSettings)MemberwiseClone();
    }

    public sealed class InterfaceSettings
    {
        public string Language { get; set; } = "ru";
        public float HudScale { get; set; } = 1f;
        public float HudOpacity { get; set; } = 1f;
        public SpeedUnit SpeedUnit { get; set; } = SpeedUnit.KilometersPerHour;
        public bool ShowScore { get; set; } = true;
        public bool ShowTachometer { get; set; } = true;
        public bool ShowDriftAngle { get; set; } = true;
        public bool ReducedMotion { get; set; }

        public InterfaceSettings Clone() => (InterfaceSettings)MemberwiseClone();
    }

    public sealed class GameplaySettings
    {
        public bool PauseOnFocusLoss { get; set; } = true;
        public bool AutomaticTransmission { get; set; }
        public bool CounterSteerAssist { get; set; }
        public bool ShowGhost { get; set; } = true;

        public GameplaySettings Clone() => (GameplaySettings)MemberwiseClone();
    }
}
