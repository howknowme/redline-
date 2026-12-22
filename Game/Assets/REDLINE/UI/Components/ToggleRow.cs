using System;
using Redline.Contracts;
using Redline.Core.Motion;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    public sealed class ToggleRow : OptionRow
    {
        [SerializeField] internal UiTheme theme;
        [SerializeField] internal Toggle toggle;
        [SerializeField] internal SkewedGraphic track;
        [SerializeField] internal RectTransform knob;
        [SerializeField] internal TMP_Text valueText;
        [SerializeField] internal float travel = 40f;

        private FloatTween _position = new FloatTween(0f);

        public event Action<bool> ValueChanged;

        public override Selectable Focusable => toggle;

        public void Configure(ILocalizationService localization, string labelKey)
        {
            toggle.onValueChanged.RemoveListener(OnToggled);
            toggle.onValueChanged.AddListener(OnToggled);
            if (Localization != null)
            {
                Localization.LanguageChanged -= RefreshText;
            }

            Bind(localization, labelKey);
            localization.LanguageChanged += RefreshText;
            RefreshText();
        }

        public void SetValue(bool value)
        {
            toggle.SetIsOnWithoutNotify(value);
            _position.Snap(value ? 1f : 0f);
            RefreshText();
            Render();
        }

        private void OnToggled(bool value)
        {
            _position.To(value ? 1f : 0f, theme.Duration(UiTokens.Timing.Focus), UiTokens.Timing.FocusEase);
            RefreshText();
            Render();
            ValueChanged?.Invoke(value);
        }

        private void Update()
        {
            if (_position.IsRunning)
            {
                _position.Tick(Time.unscaledDeltaTime);
                Render();
            }
        }

        private void OnDestroy()
        {
            if (Localization != null)
            {
                Localization.LanguageChanged -= RefreshText;
            }
        }

        private void RefreshText() => valueText.text = Localization.Get(toggle.isOn ? "option.on" : "option.off");

        private void Render()
        {
            track.color = Color.Lerp(UiTokens.Palette.GraphiteLine, UiTokens.Palette.RacingRed, _position.Value);
            knob.anchoredPosition = new Vector2((_position.Value - 0.5f) * travel, 0f);
        }
    }
}
