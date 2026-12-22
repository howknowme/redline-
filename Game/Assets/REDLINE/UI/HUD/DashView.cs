using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.Localization;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Digital speed, gear and handbrake lamp. Texts change only together with the visible value.</summary>
    public sealed class DashView : MonoBehaviour
    {
        [SerializeField] internal TMP_Text speedText;
        [SerializeField] internal TMP_Text unitText;
        [SerializeField] internal TMP_Text gearText;
        [SerializeField] internal SkewedGraphic handbrakePlate;
        [SerializeField] internal TMP_Text handbrakeText;

        private readonly NumberBuffer _buffer = new NumberBuffer();
        private SpeedUnit _unit;
        private string _reverse = "R";
        private string _neutral = "N";
        private int _speed = int.MinValue;
        private int _gear = int.MinValue;
        private bool? _handbrake;

        public void SetUnit(SpeedUnit unit, string unitName, string reverse, string neutral)
        {
            _unit = unit;
            _reverse = reverse;
            _neutral = neutral;
            unitText.text = unitName;
            _speed = int.MinValue;
            _gear = int.MinValue;
        }

        public void Render(IVehicleTelemetry vehicle)
        {
            float converted = DisplayFormatter.Speed(MathUtil.Finite(vehicle.SpeedKmh), _unit);
            int speed = Mathf.Clamp(Mathf.RoundToInt(Mathf.Abs(converted)), 0, 999);
            if (speed != _speed)
            {
                _speed = speed;
                _buffer.Padded(speed, 3);
                _buffer.ApplyTo(speedText);
            }

            if (vehicle.Gear != _gear)
            {
                _gear = vehicle.Gear;
                if (_gear > 0)
                {
                    gearText.SetText("{0}", _gear);
                }
                else
                {
                    gearText.text = _gear < 0 ? _reverse : _neutral;
                }
            }

            if (vehicle.HandbrakeEngaged != _handbrake)
            {
                _handbrake = vehicle.HandbrakeEngaged;
                bool engaged = vehicle.HandbrakeEngaged;
                handbrakePlate.color = engaged
                    ? UiTokens.Palette.RacingRed
                    : UiTokens.Palette.WithAlpha(UiTokens.Palette.GraphiteBlack, UiTokens.Opacity.HudShade);
                handbrakeText.color = engaged
                    ? UiTokens.Palette.WarmWhite
                    : UiTokens.Palette.WithAlpha(UiTokens.Palette.WarmWhite, UiTokens.Opacity.Disabled);
            }
        }
    }
}
