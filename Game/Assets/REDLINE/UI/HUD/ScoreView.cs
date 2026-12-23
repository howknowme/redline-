using Redline.Contracts;
using Redline.Core.Motion;
using Redline.Data;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>
    /// During a combo shows its points and multiplier with a shrinking time line; otherwise shows the banked total.
    /// </summary>
    public sealed class ScoreView : MonoBehaviour
    {
        [SerializeField] internal TMP_Text pointsText;
        [SerializeField] internal TMP_Text multiplierText;
        [SerializeField] internal RectTransform timeLine;
        [SerializeField] internal CanvasGroup comboGroup;
        [SerializeField] internal TMP_Text totalText;
        [SerializeField] internal float lineWidth = 360f;

        private readonly NumberBuffer _buffer = new NumberBuffer();
        private FloatTween _pulse = new FloatTween(1f);
        private FloatTween _combo = new FloatTween(0f);
        private UiTheme _theme;
        private long _points = -1;
        private long _total = -1;
        private int _multiplier = -1;
        private string _totalPrefix = string.Empty;
        private ILocalizationService _localization;

        public void Initialize(UiTheme theme, ILocalizationService localization)
        {
            _theme = theme;
            _localization = localization;
            _localization.LanguageChanged += OnLanguageChanged;
            OnLanguageChanged();
        }

        private void OnDestroy()
        {
            if (_localization != null)
            {
                _localization.LanguageChanged -= OnLanguageChanged;
            }
        }

        public void Render(in ScoreSnapshot score, float deltaTime)
        {
            bool combo = score.HasCombo;
            float target = combo ? 1f : 0f;
            if (!Mathf.Approximately(_combo.Target, target))
            {
                _combo.To(target, _theme.Duration(UiTokens.Timing.Screen), UiTokens.Timing.ScreenEase);
            }

            long points = combo ? score.Chain : score.Total;
            if (points != _points)
            {
                _points = points;
                _buffer.Grouped(points);
                _buffer.ApplyTo(pointsText);
            }

            if (score.Total != _total)
            {
                _total = score.Total;
                _buffer.Grouped(_total, _totalPrefix);
                _buffer.ApplyTo(totalText);
            }

            if (score.Multiplier != _multiplier)
            {
                if (score.Multiplier > _multiplier && _multiplier > 0)
                {
                    _pulse.Snap(1.35f);
                    _pulse.To(1f, _theme.Duration(UiTokens.Timing.Pulse), UiTokens.Timing.PulseEase);
                }

                _multiplier = score.Multiplier;
                multiplierText.SetText("×{0}", _multiplier);
            }

            float pulse = _pulse.Tick(deltaTime);
            multiplierText.rectTransform.localScale = new Vector3(pulse, pulse, 1f);
            comboGroup.alpha = _combo.Tick(deltaTime);
            timeLine.sizeDelta = new Vector2(lineWidth * score.ComboTime01, timeLine.sizeDelta.y);
        }

        private void OnLanguageChanged()
        {
            _totalPrefix = _localization.Get("hud.total") + "  ";
            _total = -1;
        }
    }
}
