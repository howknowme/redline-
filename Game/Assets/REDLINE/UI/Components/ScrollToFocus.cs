using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Keeps the row chosen by keyboard or gamepad inside the visible part of a list.</summary>
    [RequireComponent(typeof(ScrollRect))]
    public sealed class ScrollToFocus : MonoBehaviour
    {
        private readonly Vector3[] _corners = new Vector3[4];
        private ScrollRect _scroll;
        private GameObject _last;

        private void Awake() => _scroll = GetComponent<ScrollRect>();

        private void LateUpdate()
        {
            GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            if (selected == _last)
            {
                return;
            }

            _last = selected;
            // The items of an open dropdown belong to its own list, not to the page behind it.
            if (selected != null && selected.transform.IsChildOf(_scroll.content)
                && selected.transform.GetComponentInParent<ScrollRect>() == _scroll)
            {
                Reveal((RectTransform)selected.transform);
            }
        }

        private void Reveal(RectTransform target)
        {
            RectTransform viewport = _scroll.viewport;
            target.GetWorldCorners(_corners);
            float bottom = viewport.InverseTransformPoint(_corners[0]).y - UiTokens.Spacing.Small;
            float top = viewport.InverseTransformPoint(_corners[1]).y + UiTokens.Spacing.Small;
            float shift = 0f;
            if (top > viewport.rect.yMax)
            {
                shift = viewport.rect.yMax - top;
            }
            else if (bottom < viewport.rect.yMin)
            {
                shift = viewport.rect.yMin - bottom;
            }

            if (Mathf.Approximately(shift, 0f))
            {
                return;
            }

            RectTransform content = _scroll.content;
            float limit = Mathf.Max(0f, content.rect.height - viewport.rect.height);
            Vector2 position = content.anchoredPosition;
            position.y = Mathf.Clamp(position.y + shift, 0f, limit);
            content.anchoredPosition = position;
            _scroll.velocity = Vector2.zero;
        }
    }
}
