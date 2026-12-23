using System;
using System.Collections.Generic;
using Redline.Contracts;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    public sealed class DropdownRow : OptionRow
    {
        [SerializeField] internal TMP_Dropdown dropdown;

        private readonly List<string> _buffer = new List<string>();
        private Func<IReadOnlyList<string>> _options;

        public event Action<int> IndexChanged;

        public override Selectable Focusable => dropdown;
        public bool IsExpanded => dropdown.IsExpanded;
        public int Index => dropdown.value;

        /// <param name="options">Returns visible labels. Called again when the language changes.</param>
        public void Configure(ILocalizationService localization, string labelKey, Func<IReadOnlyList<string>> options)
        {
            _options = options;
            dropdown.onValueChanged.RemoveListener(OnChanged);
            dropdown.onValueChanged.AddListener(OnChanged);
            if (Localization != null)
            {
                Localization.LanguageChanged -= RefreshOptions;
            }

            Bind(localization, labelKey);
            localization.LanguageChanged += RefreshOptions;
            RefreshOptions();
        }

        public void SetIndex(int index)
        {
            dropdown.SetValueWithoutNotify(index);
            dropdown.RefreshShownValue();
        }

        public void RefreshOptions()
        {
            int index = dropdown.value;
            _buffer.Clear();
            _buffer.AddRange(_options());
            dropdown.ClearOptions();
            dropdown.AddOptions(_buffer);
            SetIndex(Mathf.Clamp(index, 0, Mathf.Max(0, _buffer.Count - 1)));
        }

        private void OnChanged(int index) => IndexChanged?.Invoke(index);

        private void OnDestroy()
        {
            if (Localization != null)
            {
                Localization.LanguageChanged -= RefreshOptions;
            }
        }
    }
}
