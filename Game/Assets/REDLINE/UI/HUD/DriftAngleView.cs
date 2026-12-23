using Redline.Core;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Slip angle on a symmetric scale: the pointer moves to the side the car slides to.</summary>
    public sealed class DriftAngleView : MonoBehaviour
    {
        private const float MaxAngle = 60f;
        private const float VisibleFrom = 3f;

        [SerializeField] internal RectTransform pointer;
        [SerializeField] internal TMP_Text valueText;
        [SerializeField] internal CanvasGroup group;
        [SerializeField] internal float halfWidth = 160f;

        private int _value = int.MinValue;

        public void Render(float signedAngle)
        {
            float angle = Mathf.Clamp(MathUtil.Finite(signedAngle), -180f, 180f);
            float position = Mathf.Clamp(angle / MaxAngle, -1f, 1f) * halfWidth;
            pointer.anchoredPosition = new Vector2(position, pointer.anchoredPosition.y);
            group.alpha = Mathf.InverseLerp(VisibleFrom, VisibleFrom * 3f, Mathf.Abs(angle));
            int rounded = Mathf.RoundToInt(Mathf.Abs(angle));
            if (rounded != _value)
            {
                _value = rounded;
                valueText.SetText("{0}°", rounded);
            }
        }
    }
}
