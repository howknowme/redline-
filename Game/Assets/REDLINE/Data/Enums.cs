namespace Redline.Data
{
    public enum CollisionState { None = 0, Light = 1, Heavy = 2 }

    /// <summary>Direction change inside one continuous drift.</summary>
    public enum TransitionState { None = 0, LeftToRight = 1, RightToLeft = 2 }

    public enum DisplayMode { Windowed = 0, Borderless = 1, ExclusiveFullscreen = 2 }

    public enum QualityTier { Off = 0, Low = 1, Medium = 2, High = 3 }

    public enum AntiAliasing { Off = 0, Msaa2x = 1, Msaa4x = 2, Msaa8x = 3 }

    public enum SpeedUnit { KilometersPerHour = 0, MilesPerHour = 1 }

    public enum AudioBus { Master = 0, Engine = 1, Tyres = 2, Environment = 3, Music = 4, Interface = 5 }

    public enum UiSound { Navigate = 0, Confirm = 1, Back = 2, Error = 3 }

    public enum InputContext { None = 0, Gameplay = 1, UI = 2 }

    /// <summary>Functions that stay disabled in the UI until the matching game system is registered.</summary>
    public enum FeatureId
    {
        None = 0,
        Vehicle,
        VehicleTuning,
        MotionBlur,
        Smoke,
        GameplayCamera,
        EngineAudio,
        TyreAudio,
        EnvironmentAudio,
        Music,
        SteeringWheel,
    }
}
