using System;
using Redline.Contracts;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>
    /// Read-only line: a name, up to two extra columns or a meter, and a value. It can be focused, so long lists
    /// scroll without a mouse; <see cref="Clicked"/> makes it an action.
    /// </summary>
    public sealed class ValueRow : OptionRow
    {
        [SerializeField] internal RowButton button;
        [SerializeField] internal TMP_Text labelText;
        [SerializeField] internal TMP_Text firstColumn;
        [SerializeField] internal TMP_Text secondColumn;
        [SerializeField] internal TMP_Text valueText;
        [SerializeField] internal GameObject meter;
        [SerializeField] internal RectTransform meterFill;

        private float _shownMeter = -1f;

        public event Action Clicked
        {
            add => button.Clicked += value;
            remove => button.Clicked -= value;
        }

        public override Selectable Focusable => button;

        public override void Bind(ILocalizationService localization, string labelKey)
        {
            base.Bind(localization, labelKey);
            SetColumns(string.Empty, string.Empty);
            meter.SetActive(false);
        }

        /// <summary>For names that are data, such as a date. The row must be bound with an empty key.</summary>
        public void SetLabel(string text) => labelText.text = text;

        public void SetValue(string text) => valueText.text = text;

        public void SetColumns(string first, string second)
        {
            firstColumn.text = first;
            secondColumn.text = second;
        }

        /// <param name="value01">Filled share of the meter that replaces the columns.</param>
        public void SetMeter(float value01)
        {
            value01 = Mathf.Clamp01(value01);
            if (!meter.activeSelf)
            {
                meter.SetActive(true);
            }

            if (Mathf.Abs(value01 - _shownMeter) > 0.001f)
            {
                _shownMeter = value01;
                meterFill.anchorMax = new Vector2(value01, meterFill.anchorMax.y);
            }
        }
    }
}
