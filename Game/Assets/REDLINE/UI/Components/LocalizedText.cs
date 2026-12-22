using Redline.Contracts;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Static label bound to a localization key.</summary>
    [RequireComponent(typeof(TMP_Text))]
    public sealed class LocalizedText : MonoBehaviour
    {
        [SerializeField] internal string key;

        private ILocalizationService _localization;
        private TMP_Text _text;

        public string Key => key;

        public void Bind(ILocalizationService localization)
        {
            Unbind();
            _localization = localization;
            _localization.LanguageChanged += Refresh;
            Refresh();
        }

        public void SetKey(string newKey)
        {
            key = newKey;
            Refresh();
        }

        private void OnDestroy() => Unbind();

        private void Unbind()
        {
            if (_localization != null)
            {
                _localization.LanguageChanged -= Refresh;
                _localization = null;
            }
        }

        private void Refresh()
        {
            if (_localization == null || string.IsNullOrEmpty(key))
            {
                return;
            }

            if (_text == null)
            {
                _text = GetComponent<TMP_Text>();
            }

            _text.text = _localization.Get(key);
        }
    }
}
