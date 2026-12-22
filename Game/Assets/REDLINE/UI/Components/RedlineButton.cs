using System;
using Redline.Core.Motion;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    public enum ButtonVariant
    {
        /// <summary>Large menu item: the plate appears on focus and the text moves.</summary>
        Menu = 0,
        /// <summary>The main action of a screen: always on a red plate.</summary>
        Primary,
        /// <summary>Outlined action that fills on focus.</summary>
        Secondary,
        /// <summary>Section switch: a red underline marks the active one.</summary>
        Tab,
    }

    /// <summary>The only button of the project. Hover and keyboard focus share one state.</summary>
    public sealed class RedlineButton : Selectable, IPointerClickHandler, ISubmitHandler
    {
        [SerializeField] internal UiTheme theme;
        [SerializeField] internal ButtonVariant variant;
        [SerializeField] internal SkewedGraphic plate;
        [SerializeField] internal SkewedGraphic frame;
        [SerializeField] internal SkewedGraphic marker;
        [SerializeField] internal TMP_Text label;

        private FloatTween _focus = new FloatTween(0f);
        private FloatTween _press = new FloatTween(0f);
        private Vector2 _labelOrigin;
        private bool _hasOrigin;
        private bool _isCurrent;

        public event Action Clicked;
        /// <summary>Raised when the button receives focus from any device.</summary>
        public event Action Focused;

        public ButtonVariant Variant => variant;
        public TMP_Text Label => label;
        public float FocusAmount => _focus.Value;

        /// <summary>Marks the tab whose section is open.</summary>
        public bool IsCurrent
        {
            get => _isCurrent;
            set
            {
                _isCurrent = value;
                Render();
            }
        }

        public void OnPointerClick(PointerEventData eventData)
        {
            if (eventData.button == PointerEventData.InputButton.Left)
            {
                Press();
            }
        }

        public void OnSubmit(BaseEventData eventData)
        {
            _press.Snap(1f);
            _press.To(0f, Duration(UiTokens.Timing.Press), UiTokens.Timing.PressEase);
            Press();
        }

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
            Focused?.Invoke();
        }

        protected override void DoStateTransition(SelectionState state, bool instant)
        {
            bool focused = state == SelectionState.Selected || state == SelectionState.Highlighted
                || state == SelectionState.Pressed;
            _focus.To(focused ? 1f : 0f, instant ? 0f : Duration(UiTokens.Timing.Focus), UiTokens.Timing.FocusEase);
            _press.To(state == SelectionState.Pressed ? 1f : 0f, instant ? 0f : Duration(UiTokens.Timing.Press),
                UiTokens.Timing.PressEase);
            Render();
        }

        private void Update()
        {
            if (!_focus.IsRunning && !_press.IsRunning)
            {
                return;
            }

            _focus.Tick(Time.unscaledDeltaTime);
            _press.Tick(Time.unscaledDeltaTime);
            Render();
        }

        private void Press()
        {
            if (IsActive() && IsInteractable())
            {
                Clicked?.Invoke();
            }
        }

        private float Duration(float seconds) => theme != null ? theme.Duration(seconds) : seconds;

        private void Render()
        {
            if (label == null)
            {
                return;
            }

            if (!_hasOrigin)
            {
                _labelOrigin = label.rectTransform.anchoredPosition;
                _hasOrigin = true;
            }

            float focus = _focus.Value;
            bool enabledState = IsInteractable();
            float opacity = enabledState ? 1f : UiTokens.Opacity.Disabled;

            if (plate != null)
            {
                float visible = variant == ButtonVariant.Primary ? 1f : variant == ButtonVariant.Tab ? 0f : focus;
                float brightness = 1f - (0.22f * _press.Value) - (variant == ButtonVariant.Primary ? 0.12f * (1f - focus) : 0f);
                plate.SetGradient(Shade(UiTokens.Palette.RacingRed, brightness, visible * opacity),
                    Shade(UiTokens.Palette.RedShade, brightness, visible * opacity));
            }

            if (frame != null)
            {
                Color frameColor = variant == ButtonVariant.Primary
                    ? UiTokens.Palette.WithAlpha(UiTokens.Palette.WarmWhite, focus)
                    : Color.Lerp(UiTokens.Palette.GraphiteLine, UiTokens.Palette.RacingRed, focus);
                frameColor.a *= opacity;
                frame.color = frameColor;
            }

            if (marker != null)
            {
                float show = variant == ButtonVariant.Tab ? Mathf.Max(_isCurrent ? 1f : 0f, focus) : focus;
                Color markerColor = variant == ButtonVariant.Tab && _isCurrent
                    ? UiTokens.Palette.RacingRed
                    : UiTokens.Palette.WarmWhite;
                marker.color = UiTokens.Palette.WithAlpha(markerColor, show * opacity);
            }

            Color textColor = variant == ButtonVariant.Tab && !_isCurrent
                ? Color.Lerp(UiTokens.Palette.TextMuted, UiTokens.Palette.WarmWhite, focus)
                : UiTokens.Palette.WarmWhite;
            textColor.a = opacity;
            label.color = textColor;
            float shift = variant == ButtonVariant.Menu ? UiTokens.Timing.FocusShift * focus : 0f;
            label.rectTransform.anchoredPosition = _labelOrigin + new Vector2(shift, -2f * _press.Value);
        }

        private static Color Shade(Color color, float brightness, float alpha) =>
            new Color(color.r * brightness, color.g * brightness, color.b * brightness, alpha);
    }
}
