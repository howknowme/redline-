using Redline.Contracts;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Base of every labelled setting row, including the honest "not connected" state.</summary>
    public abstract class OptionRow : MonoBehaviour
    {
        [SerializeField] internal LocalizedText label;
        [SerializeField] internal LocalizedText status;
        [SerializeField] internal CanvasGroup control;

        public abstract Selectable Focusable { get; }

        /// <summary>All controls of the row from left to right.</summary>
        public virtual Selectable[] Focusables => new[] { Focusable };

        public bool IsAvailable { get; private set; } = true;

        protected ILocalizationService Localization { get; private set; }

        public virtual void Bind(ILocalizationService localization, string labelKey)
        {
            Localization = localization;
            label.key = labelKey;
            label.Bind(localization);
            status.Bind(localization);
            SetAvailable(true);
        }

        /// <summary>A row without its game system stays visible but cannot be focused or changed.</summary>
        public void SetAvailable(bool available)
        {
            IsAvailable = available;
            control.interactable = available;
            control.blocksRaycasts = available;
            control.alpha = available ? 1f : 0f;
            status.gameObject.SetActive(!available);
            label.GetComponent<TMP_Text>().alpha = available ? 1f : UiTokens.Opacity.Disabled;
        }
    }
}
