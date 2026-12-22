using Redline.Core.Motion;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Full-screen view with its own canvas, a fade and slide transition, and remembered focus.</summary>
    [RequireComponent(typeof(Canvas), typeof(CanvasGroup), typeof(GraphicRaycaster))]
    public abstract class UiScreen : MonoBehaviour
    {
        [SerializeField] internal RectTransform content;
        [SerializeField] internal Selectable firstSelected;

        private FloatTween _visibility = new FloatTween(0f);
        private Canvas _canvas;
        private CanvasGroup _group;
        private GameObject _lastSelected;
        private Vector2 _contentOrigin;

        public bool IsShown { get; private set; }

        protected UiContext Context { get; private set; }

        /// <summary>Focus survives leaving and returning, except on screens that always start from the top.</summary>
        protected virtual bool RemembersFocus => true;

        public void Initialize(UiContext context)
        {
            Context = context;
            _canvas = GetComponent<Canvas>();
            _group = GetComponent<CanvasGroup>();
            _contentOrigin = content.anchoredPosition;
            foreach (LocalizedText text in GetComponentsInChildren<LocalizedText>(true))
            {
                text.Bind(context.Localization);
            }

            OnInitialize();
            SetInteractive(false);
            _visibility.Snap(0f);
            Render();
        }

        public void Show()
        {
            IsShown = true;
            SetInteractive(true);
            _visibility.To(1f, Context.Theme.Duration(UiTokens.Timing.Screen), UiTokens.Timing.ScreenEase);
            Render();
            OnShown();
            FocusDefault();
        }

        public void Hide()
        {
            if (!IsShown)
            {
                return;
            }

            GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
            _lastSelected = selected != null && selected.transform.IsChildOf(transform) ? selected : null;
            IsShown = false;
            SetInteractive(false);
            _visibility.To(0f, Context.Theme.Duration(UiTokens.Timing.Screen), UiTokens.Timing.ScreenEase);
            Render();
            OnHidden();
        }

        /// <summary>Gives focus to the remembered or the first control. Also used when focus was lost.</summary>
        public void FocusDefault()
        {
            if (EventSystem.current == null)
            {
                return;
            }

            bool useLast = RemembersFocus && _lastSelected != null && _lastSelected.activeInHierarchy;
            GameObject target = useLast ? _lastSelected : firstSelected != null ? firstSelected.gameObject : null;
            _lastSelected = null;
            EventSystem.current.SetSelectedGameObject(target);
        }

        /// <returns>True when the screen used Cancel itself, for example to close a list.</returns>
        public virtual bool HandleCancel() => false;

        public virtual void HandleTab(int direction)
        {
        }

        protected abstract void OnInitialize();

        protected virtual void OnShown()
        {
        }

        protected virtual void OnHidden()
        {
        }

        protected virtual void Update()
        {
            if (_visibility.IsRunning)
            {
                _visibility.Tick(Time.unscaledDeltaTime);
                Render();
            }
        }

        private void SetInteractive(bool interactive)
        {
            _group.interactable = interactive;
            _group.blocksRaycasts = interactive;
        }

        private void Render()
        {
            float visible = _visibility.Value;
            _canvas.enabled = IsShown || visible > 0f;
            _group.alpha = visible;
            content.anchoredPosition = _contentOrigin + new Vector2((visible - 1f) * UiTokens.Timing.ScreenShift, 0f);
        }
    }
}
