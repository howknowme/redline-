using System;
using Redline.Contracts;
using Redline.Core.Motion;
using TMPro;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    public sealed class DialogRequest
    {
        public string TitleKey;
        /// <summary>Returns visible text. Called again when a countdown second passes.</summary>
        public Func<string> Message;
        public string ConfirmKey;
        /// <summary>Empty for a notice with a single button.</summary>
        public string CancelKey = string.Empty;
        public Action Confirmed;
        public Action Cancelled;
        /// <summary>Seconds left, or null without a countdown.</summary>
        public Func<float> Countdown;
        /// <summary>Risky actions start with focus on Cancel.</summary>
        public bool FocusCancel;
    }

    /// <summary>Modal question. Blocks everything below and returns focus when closed.</summary>
    [RequireComponent(typeof(Canvas), typeof(CanvasGroup), typeof(GraphicRaycaster))]
    public sealed class ConfirmDialog : MonoBehaviour
    {
        [SerializeField] internal LocalizedText title;
        [SerializeField] internal TMP_Text message;
        [SerializeField] internal RedlineButton confirmButton;
        [SerializeField] internal RedlineButton cancelButton;
        [SerializeField] internal LocalizedText confirmLabel;
        [SerializeField] internal LocalizedText cancelLabel;

        private readonly FocusGrid _focus = new FocusGrid();
        private FloatTween _visibility = new FloatTween(0f);
        private UiTheme _theme;
        private Canvas _canvas;
        private CanvasGroup _group;
        private DialogRequest _request;
        private GameObject _returnFocus;
        private int _shownSecond = -1;

        public bool IsOpen => _request != null;

        public void Initialize(ILocalizationService localization, UiTheme theme)
        {
            _theme = theme;
            _canvas = GetComponent<Canvas>();
            _group = GetComponent<CanvasGroup>();
            title.Bind(localization);
            confirmLabel.Bind(localization);
            cancelLabel.Bind(localization);
            confirmButton.Clicked += () => Close(true);
            cancelButton.Clicked += () => Close(false);
            _canvas.enabled = false;
            SetVisible(false);
        }

        public void Open(DialogRequest request)
        {
            if (_request == null)
            {
                _returnFocus = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            }

            _request = request ?? throw new ArgumentNullException(nameof(request));
            title.SetKey(request.TitleKey);
            confirmLabel.SetKey(request.ConfirmKey);
            bool hasCancel = !string.IsNullOrEmpty(request.CancelKey);
            cancelButton.gameObject.SetActive(hasCancel);
            if (hasCancel)
            {
                cancelLabel.SetKey(request.CancelKey);
            }

            _shownSecond = -1;
            message.text = request.Message();
            SetVisible(true);
            _focus.Clear();
            _focus.Add(confirmButton, cancelButton);
            _focus.Link();
            FocusDefault();
        }

        public void FocusDefault()
        {
            bool useCancel = _request != null && _request.FocusCancel && cancelButton.gameObject.activeSelf;
            (useCancel ? cancelButton : confirmButton).Select();
        }

        /// <summary>Esc or gamepad East. A notice with one button is simply accepted.</summary>
        public void Cancel() => Close(string.IsNullOrEmpty(_request?.CancelKey));

        /// <summary>Closes without calling back, when the reason of the question is gone.</summary>
        public void Dismiss()
        {
            if (_request != null)
            {
                _request = null;
                SetVisible(false);
                RestoreFocus();
            }
        }

        private void Update()
        {
            if (_visibility.IsRunning)
            {
                _visibility.Tick(Time.unscaledDeltaTime);
                Render();
            }

            if (_request?.Countdown == null)
            {
                return;
            }

            int second = Mathf.CeilToInt(_request.Countdown());
            if (second != _shownSecond)
            {
                _shownSecond = second;
                message.text = _request.Message();
            }
        }

        private void Close(bool confirmed)
        {
            DialogRequest request = _request;
            if (request == null)
            {
                return;
            }

            // Focus returns first: the callback may open another screen and choose its own focus.
            Dismiss();
            (confirmed ? request.Confirmed : request.Cancelled)?.Invoke();
        }

        private void RestoreFocus()
        {
            if (_returnFocus != null && _returnFocus.activeInHierarchy && EventSystem.current != null)
            {
                EventSystem.current.SetSelectedGameObject(_returnFocus);
            }

            _returnFocus = null;
        }

        private void SetVisible(bool visible)
        {
            // The answer counts at once; only the picture fades.
            _group.interactable = visible;
            _group.blocksRaycasts = visible;
            _visibility.To(visible ? 1f : 0f, _theme.Duration(UiTokens.Timing.Dialog), UiTokens.Timing.ScreenEase);
            Render();
        }

        private void Render()
        {
            _group.alpha = _visibility.Value;
            _canvas.enabled = IsOpen || _visibility.Value > 0f;
        }
    }
}
