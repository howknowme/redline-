using Redline.Core.Motion;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Design tokens. The only place for interface colors, sizes, spacing and timing.</summary>
    public static class UiTokens
    {
        public static class Palette
        {
            public static readonly Color GraphiteBlack = Rgb(0x10, 0x11, 0x14);
            public static readonly Color WarmWhite = Rgb(0xFF, 0xF6, 0xE6);
            public static readonly Color RacingRed = Rgb(0xDE, 0x21, 0x1A);
            public static readonly Color DarkRed = Rgb(0x60, 0x0F, 0x10);
            public static readonly Color OliveGold = Rgb(0x77, 0x70, 0x41);
            public static readonly Color WheelGold = Rgb(0xB5, 0x89, 0x43);

            /// <summary>Raised surface: dropdown lists, dialogs, inactive tracks.</summary>
            public static readonly Color GraphiteRaised = Rgb(0x1C, 0x1E, 0x23);
            public static readonly Color GraphiteLine = Rgb(0x3E, 0x40, 0x46);
            /// <summary>Red dark enough to carry small warm-white text.</summary>
            public static readonly Color RedShade = Rgb(0xA8, 0x18, 0x14);
            public static readonly Color TextMuted = Rgb(0xA9, 0xA5, 0x9C);

            public static Color WithAlpha(Color color, float alpha)
            {
                color.a = alpha;
                return color;
            }

            private static Color Rgb(byte r, byte g, byte b) => new Color(r / 255f, g / 255f, b / 255f, 1f);
        }

        public static class Spacing
        {
            public const float Unit = 8f;
            public const float Small = 16f;
            public const float Medium = 24f;
            public const float Large = 48f;
            public const float MarginX = 80f;
            public const float MarginY = 56f;
        }

        public static class Type
        {
            public const float Logo = 150f;
            public const float Title = 116f;
            public const float Score = 184f;
            public const float HudScore = 88f;
            public const float HudSpeed = 92f;
            public const float Menu = 64f;
            public const float Action = 48f;
            public const float DialogTitle = 60f;
            public const float Body = 30f;
            public const float Label = 28f;
            public const float Tab = 26f;
            public const float Caption = 22f;

            /// <summary>Fixed digit advance for Oswald, whose figures are proportional.</summary>
            public const string DigitAdvance = "0.54em";
            /// <summary>TMP italic shear in percent.</summary>
            public const byte Slant = 21;
        }

        public static class Size
        {
            public static readonly Vector2 Reference = new Vector2(1920f, 1080f);
            /// <summary>Horizontal shift per unit of height, shared by every plate.</summary>
            public const float Skew = 0.28f;
            public const float Hairline = 2f;
            public const float MenuItemHeight = 96f;
            public const float MenuItemWidth = 540f;
            public const float PauseItemWidth = 600f;
            public const float MenuPitch = 120f;
            public const float MenuFade = 0.48f;
            public const float GarageWidth = 653f;
            public const float RowHeight = 72f;
            public const float TallRowHeight = 104f;
            public const float ButtonHeight = 80f;
            public const float Tachometer = 320f;
        }

        public static class Timing
        {
            public const float Focus = 0.14f;
            public const float Press = 0.1f;
            public const float Screen = 0.3f;
            public const float ScreenShift = 24f;
            public const float Pulse = 0.18f;
            public const float Count = 1.2f;
            public const float FocusShift = 12f;
            /// <summary>Response rate of the needle, 1/s.</summary>
            public const float NeedleRate = 18f;
            /// <summary>Fast enough to show braking, slow enough to hide telemetry jitter.</summary>
            public const float SpeedRate = 16f;
            public const float ProgressRate = 10f;
            public const float Dialog = 0.16f;
            public const float Toast = 2.6f;
            public const float ToastProblem = 7f;

            public const Ease FocusEase = Ease.OutCubic;
            public const Ease PressEase = Ease.OutQuad;
            public const Ease ScreenEase = Ease.OutCubic;
            public const Ease PulseEase = Ease.OutBack;
            public const Ease CountEase = Ease.OutQuart;
        }

        public static class Opacity
        {
            public const float Disabled = 0.38f;
            public const float PauseShade = 0.55f;
            public const float RowFocus = 0.1f;
            public const float HudShade = 0.5f;
        }
    }
}
