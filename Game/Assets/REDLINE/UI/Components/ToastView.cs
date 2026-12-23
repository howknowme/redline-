using System.Collections.Generic;
using Redline.Core.Motion;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Short messages in the corner: saving, write errors, achievements. They never take the focus.</summary>
    [RequireComponent(typeof(Canvas), typeof(CanvasGroup))]
    public sealed class ToastView : MonoBehaviour
    {
        private const int MaxQueue = 6;

        [SerializeField] internal UiTheme theme;
        [SerializeField] internal RectTransform plate;
        [SerializeField] internal SkewedGraphic edge;
        [SerializeField] internal TMP_Text message;

        private readonly Queue<Item> _queue = new Queue<Item>();
        private FloatTween _visibility = new FloatTween(0f);
        private Canvas _canvas;
        private CanvasGroup _group;
        private Vector2 _origin;
        private string _current = string.Empty;
        private float _left;

        public bool IsShown => _current.Length > 0;
        public string Current => _current;

        public void Initialize()
        {
            _canvas = GetComponent<Canvas>();
            _group = GetComponent<CanvasGroup>();
            _group.interactable = false;
            _group.blocksRaycasts = false;
            _origin = plate.anchoredPosition;
            Render();
        }

        /// <param name="text">Text in the current language.</param>
        public void Show(string text, bool isProblem = false)
        {
            // Saving several times in a row extends one message instead of queueing copies.
            if (text == _current)
            {
                _left = UiTokens.Timing.Toast;
                _visibility.To(1f, theme.Duration(UiTokens.Timing.Screen), UiTokens.Timing.ScreenEase);
                return;
            }

            if (_queue.Count < MaxQueue)
            {
                _queue.Enqueue(new Item(text, isProblem));
            }
        }

        private void Update()
        {
            if (!IsShown && _queue.Count == 0)
            {
                return;
            }

            float deltaTime = Time.unscaledDeltaTime;
            if (!IsShown)
            {
                Open(_queue.Dequeue());
            }

            _left -= deltaTime;
            if (_left <= 0f && _visibility.Target > 0f)
            {
                _visibility.To(0f, theme.Duration(UiTokens.Timing.Screen), UiTokens.Timing.ScreenEase);
            }

            _visibility.Tick(deltaTime);
            if (_left <= 0f && !_visibility.IsRunning)
            {
                _current = string.Empty;
            }

            Render();
        }

        private void Open(Item item)
        {
            _current = item.Text;
            _left = item.IsProblem ? UiTokens.Timing.ToastProblem : UiTokens.Timing.Toast;
            message.text = item.Text;
            edge.color = item.IsProblem ? UiTokens.Palette.RacingRed : UiTokens.Palette.WheelGold;
            _visibility.To(1f, theme.Duration(UiTokens.Timing.Screen), UiTokens.Timing.ScreenEase);
        }

        private void Render()
        {
            float visible = _visibility.Value;
            _canvas.enabled = IsShown;
            _group.alpha = visible;
            plate.anchoredPosition = _origin + new Vector2((1f - visible) * UiTokens.Timing.ScreenShift, 0f);
        }

        private readonly struct Item
        {
            public Item(string text, bool isProblem)
            {
                Text = text;
                IsProblem = isProblem;
            }

            public string Text { get; }
            public bool IsProblem { get; }
        }
    }
}
