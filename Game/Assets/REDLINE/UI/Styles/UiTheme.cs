using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Shared UI assets plus the runtime motion preference. Created by REDLINE > Setup Project.</summary>
    [CreateAssetMenu(menuName = "REDLINE/UI Theme", fileName = "UiTheme")]
    public sealed class UiTheme : ScriptableObject
    {
        [Header("Fonts")]
        [SerializeField] internal TMP_FontAsset display;
        [SerializeField] internal TMP_FontAsset text;
        [SerializeField] internal TMP_FontAsset textBold;

        [Header("Row prefabs")]
        [Tooltip("Two-line row for the narrow garage panel.")]
        [SerializeField] internal SliderRow sliderRow;
        [Tooltip("One-line row for the settings screen.")]
        [SerializeField] internal SliderRow sliderRowWide;
        [SerializeField] internal DropdownRow dropdownRow;
        [SerializeField] internal ToggleRow toggleRow;
        [SerializeField] internal SwatchRow swatchRow;
        [SerializeField] internal BindingRow bindingRow;
        [SerializeField] internal ValueRow valueRow;

        public TMP_FontAsset Display => display;
        public TMP_FontAsset Text => text;
        public TMP_FontAsset TextBold => textBold;

        /// <summary>Runtime value from the interface settings, never stored in the asset.</summary>
        public bool ReducedMotion { get; set; }

        /// <summary>Animation length after applying the reduced motion preference.</summary>
        public float Duration(float seconds) => ReducedMotion ? 0f : seconds;
    }
}
