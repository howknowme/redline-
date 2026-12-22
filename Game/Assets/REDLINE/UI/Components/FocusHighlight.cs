using Redline.Core.Motion;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Row focus: a red edge bar and a light tint. Lives on the selectable object of the row.</summary>
    [RequireComponent(typeof(Selectable))]
    public sealed class FocusHighlight : MonoBehaviour, ISelectHandler, IDeselectHandler, IPointerEnterHandler
    {
        [SerializeField] internal UiTheme theme;
        [SerializeField] internal Graphic background;
        [SerializeField] internal Graphic edge;

        private FloatTween _focus = new FloatTween(0f);
        private Selectable _selectable;

        private void Awake() => _selectable = GetComponent<Selectable>();

        private void OnEnable() => Render();

        private void OnDisable()
        {
            _focus.Snap(0f);
            Render();
        }

        public void OnSelect(BaseEventData eventData) => Animate(1f);

        public void OnDeselect(BaseEventData eventData) => Animate(0f);

        public void OnPointerEnter(PointerEventData eventData)
        {
            // While a value is dragged across other rows the focus must stay on the dragged control.
            if (!eventData.dragging && _selectable != null && _selectable.IsInteractable())
            {
                _selectable.Select();
            }
        }

        private void Update()
        {
            if (_focus.IsRunning)
            {
                _focus.Tick(Time.unscaledDeltaTime);
                Render();
            }
        }

        private void Animate(float target)
        {
            float duration = theme != null ? theme.Duration(UiTokens.Motion.Focus) : UiTokens.Motion.Focus;
            _focus.To(target, duration, UiTokens.Motion.FocusEase);
            Render();
        }

        private void Render()
        {
            if (background != null)
            {
                background.color = UiTokens.Palette.WithAlpha(UiTokens.Palette.WarmWhite,
                    UiTokens.Opacity.RowFocus * _focus.Value);
            }

            if (edge != null)
            {
                edge.color = UiTokens.Palette.WithAlpha(UiTokens.Palette.RacingRed, _focus.Value);
            }
        }
    }
}
