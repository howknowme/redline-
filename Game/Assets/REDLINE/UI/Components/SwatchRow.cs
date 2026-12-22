using System;
using System.Collections.Generic;
using Redline.Contracts;
using Redline.Garage;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    public sealed class SwatchRow : OptionRow
    {
        [SerializeField] internal ColorSwatch[] swatches = Array.Empty<ColorSwatch>();
        [SerializeField] internal TMP_Text valueText;

        private IReadOnlyList<PaintOption> _paints = Array.Empty<PaintOption>();
        private string _chosen = string.Empty;

        public event Action<string> PaintChosen;

        public override Selectable Focusable => swatches[0];
        public override Selectable[] Focusables => swatches;

        public void Configure(ILocalizationService localization, string labelKey, IReadOnlyList<PaintOption> paints)
        {
            if (paints.Count > swatches.Length)
            {
                throw new ArgumentException("The row prefab has too few swatches.", nameof(paints));
            }

            _paints = paints;
            if (Localization != null)
            {
                Localization.LanguageChanged -= RefreshText;
            }

            Bind(localization, labelKey);
            localization.LanguageChanged += RefreshText;
            for (int i = 0; i < swatches.Length; i++)
            {
                ColorSwatch swatch = swatches[i];
                bool used = i < paints.Count;
                swatch.gameObject.SetActive(used);
                swatch.Chosen -= OnChosen;
                if (used)
                {
                    ColorUtility.TryParseHtmlString(paints[i].Hex, out Color color);
                    swatch.Configure(paints[i].Id, color);
                    swatch.Chosen += OnChosen;
                }
            }
        }

        public void SetPaint(string id)
        {
            _chosen = id;
            foreach (ColorSwatch swatch in swatches)
            {
                swatch.SetChosen(swatch.PaintId == id);
            }

            RefreshText();
        }

        private void OnChosen(ColorSwatch swatch)
        {
            SetPaint(swatch.PaintId);
            PaintChosen?.Invoke(swatch.PaintId);
        }

        private void RefreshText()
        {
            foreach (PaintOption paint in _paints)
            {
                if (paint.Id == _chosen)
                {
                    valueText.text = Localization.Get(paint.LabelKey);
                }
            }
        }

        private void OnDestroy()
        {
            if (Localization != null)
            {
                Localization.LanguageChanged -= RefreshText;
            }
        }
    }
}
