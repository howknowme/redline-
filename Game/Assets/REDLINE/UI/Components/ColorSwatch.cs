using System;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>One paint sample. The chosen paint has a red frame and a check mark, focus has a white frame.</summary>
    public sealed class ColorSwatch : Selectable, IPointerClickHandler, ISubmitHandler
    {
        [SerializeField] internal SkewedGraphic fill;
        [SerializeField] internal SkewedGraphic frame;
        [SerializeField] internal PolylineGraphic check;

        private bool _isChosen;
        private bool _isFocused;

        public event Action<ColorSwatch> Chosen;
        public event Action<ColorSwatch> FocusChanged;

        public string PaintId { get; private set; }

        public void Configure(string paintId, Color paint)
        {
            PaintId = paintId;
            fill.color = paint;
            // The mark must stay visible on light and dark paint.
            float luminance = (paint.r * 0.299f) + (paint.g * 0.587f) + (paint.b * 0.114f);
            check.color = luminance > 0.55f ? UiTokens.Palette.GraphiteBlack : UiTokens.Palette.WarmWhite;
            Render();
        }

        public void SetChosen(bool chosen)
        {
            _isChosen = chosen;
            Render();
        }

        public void OnPointerClick(PointerEventData eventData)
        {
            if (eventData.button == PointerEventData.InputButton.Left)
            {
                Choose();
            }
        }

        public void OnSubmit(BaseEventData eventData) => Choose();

        public override void OnPointerEnter(PointerEventData eventData)
        {
            base.OnPointerEnter(eventData);
            if (IsInteractable())
            {
                Select();
            }
        }

        public override void OnSelect(BaseEventData eventData)
        {
            base.OnSelect(eventData);
            FocusChanged?.Invoke(this);
        }

        protected override void DoStateTransition(SelectionState state, bool instant)
        {
            _isFocused = state == SelectionState.Selected || state == SelectionState.Highlighted
                || state == SelectionState.Pressed;
            Render();
        }

        private void Choose()
        {
            if (IsActive() && IsInteractable())
            {
                Chosen?.Invoke(this);
            }
        }

        private void Render()
        {
            if (frame == null || check == null)
            {
                return;
            }

            frame.Outline = _isFocused || _isChosen ? 4f : UiTokens.Size.Hairline;
            frame.color = _isFocused ? UiTokens.Palette.WarmWhite
                : _isChosen ? UiTokens.Palette.RacingRed
                : UiTokens.Palette.WithAlpha(UiTokens.Palette.TextMuted, 0.6f);
            check.enabled = _isChosen;
        }
    }
}
