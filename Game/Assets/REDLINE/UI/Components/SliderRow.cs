using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Localization;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Slider with a value that can also be typed.</summary>
    public sealed class SliderRow : OptionRow
    {
        [SerializeField] internal StepSlider slider;
        [SerializeField] internal TMP_InputField input;
        [SerializeField] internal TMP_Text valueText;

        private float _min;
        private float _max;
        private float _step;
        private float _inputScale = 1f;
        private float _value;
        private Func<float, string> _format;

        public event Action<float> ValueChanged;

        public override Selectable Focusable => slider;
        public bool IsEditing => input != null && input.isFocused;
        public float Value => _value;

        /// <param name="inputScale">Typed number to stored value ratio, 0.01 for percentages.</param>
        public void Configure(ILocalizationService localization, string labelKey, float min, float max, float step,
            float inputScale, Func<float, string> format)
        {
            _min = min;
            _max = max;
            _step = step;
            _inputScale = inputScale;
            _format = format;
            slider.onValueChanged.RemoveListener(OnSlider);
            slider.Configure(Mathf.RoundToInt((max - min) / step));
            slider.onValueChanged.AddListener(OnSlider);
            input.onEndEdit.RemoveListener(OnTyped);
            input.onEndEdit.AddListener(OnTyped);
            Bind(localization, labelKey);
        }

        public void SetValue(float value)
        {
            _value = MathUtil.Snap(value, _min, _max, _step);
            slider.SetValueWithoutNotify(Mathf.Round((_value - _min) / _step));
            RefreshText();
        }

        public void RefreshText() => input.SetTextWithoutNotify(_format(_value));

        private void OnSlider(float index) => Commit(_min + (index * _step));

        private void OnTyped(string text)
        {
            if (TryReadNumber(text, out float typed))
            {
                Commit(typed * _inputScale);
            }
            else
            {
                RefreshText();
            }
        }

        private void Commit(float value)
        {
            float before = _value;
            SetValue(value);
            if (!Mathf.Approximately(before, _value))
            {
                ValueChanged?.Invoke(_value);
            }
        }

        /// <summary>Reads the leading number and ignores a unit left in the field.</summary>
        internal static bool TryReadNumber(string text, out float value)
        {
            int end = 0;
            string trimmed = (text ?? string.Empty).Trim();
            while (end < trimmed.Length && (char.IsDigit(trimmed[end]) || ".,-+".IndexOf(trimmed[end]) >= 0
                || trimmed[end] == DisplayFormatter.Minus))
            {
                end++;
            }

            return DisplayFormatter.TryParse(trimmed.Substring(0, end), out value);
        }
    }
}
