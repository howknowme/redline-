using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using UnityEngine;
using UnityEngine.EventSystems;

namespace Redline.UI
{
    /// <summary>Shows the screen that belongs to the current game state and routes Cancel and tab input to it.</summary>
    public sealed class ScreenRouter : MonoBehaviour
    {
        [SerializeField] internal MainMenuScreen mainMenu;
        [SerializeField] internal GarageScreen garage;
        [SerializeField] internal SettingsScreen settings;
        [SerializeField] internal PauseScreen pause;
        [SerializeField] internal ResultsScreen results;
        [SerializeField] internal HudScreen hud;
        [SerializeField] internal LoadingScreen loading;
        [SerializeField] internal RecordsScreen records;
        [SerializeField] internal DevicesScreen devices;
        [SerializeField] internal ToastView toasts;
        [SerializeField] internal ConfirmDialog dialog;
        [SerializeField] internal TelemetryOverlay telemetry;
        [SerializeField] internal OrbitArea orbitArea;

        private UiContext _context;
        private IInputProvider _input;
        private UiScreen _current;
        private GameObject _lastFocus;

        public HudScreen Hud => hud;
        public ConfirmDialog Dialog => dialog;
        public TelemetryOverlay Telemetry => telemetry;
        public ToastView Toasts => toasts;

        public void Initialize(UiContext context, IInputProvider input)
        {
            _context = context;
            _input = input;
            context.Dialog = dialog;
            dialog.Initialize(context.Localization, context.Theme);
            toasts.Initialize();
            telemetry.Initialize(context);
            foreach (UiScreen screen in new UiScreen[] { mainMenu, garage, settings, pause, results, hud, loading, records, devices })
            {
                screen.Initialize(context);
            }

            foreach (RedlineButton button in GetComponentsInChildren<RedlineButton>(true))
            {
                button.Clicked += PlayConfirm;
            }

            orbitArea.Orbited += Orbit;
            orbitArea.Zoomed += Zoom;
            context.States.Changed += OnStateChanged;
            input.CancelRequested += OnCancel;
            input.TabRequested += OnTab;
        }

        private void OnDestroy()
        {
            if (_context == null)
            {
                return;
            }

            _context.States.Changed -= OnStateChanged;
            _input.CancelRequested -= OnCancel;
            _input.TabRequested -= OnTab;
        }

        private void Update()
        {
            if (_context == null || EventSystem.current == null)
            {
                return;
            }

            GameObject focus = EventSystem.current.currentSelectedGameObject;
            if (focus == null || !focus.activeInHierarchy)
            {
                RestoreFocus();
                focus = EventSystem.current.currentSelectedGameObject;
            }

            if (focus != _lastFocus)
            {
                if (focus != null && _lastFocus != null)
                {
                    _context.Audio.PlayUi(UiSound.Navigate);
                }

                _lastFocus = focus;
            }
        }

        private void OnStateChanged(GameState previous, GameState next)
        {
            UiScreen target = Find(next);
            if (_current != null && _current != target)
            {
                _current.Hide();
            }

            _current = target;
            _lastFocus = null;
            if (_current != null)
            {
                _current.Show();
            }
            else if (EventSystem.current != null)
            {
                EventSystem.current.SetSelectedGameObject(null);
            }
        }

        /// <summary>Keyboard and gamepad must never end up without a focused control.</summary>
        private void RestoreFocus()
        {
            if (dialog.IsOpen)
            {
                dialog.FocusDefault();
            }
            else if (_current != null && _current.firstSelected != null)
            {
                _current.FocusDefault();
            }
        }

        private UiScreen Find(GameState state)
        {
            switch (state)
            {
                case GameState.MainMenu: return mainMenu;
                case GameState.Garage: return garage;
                case GameState.Settings: return settings;
                case GameState.Race: return hud;
                case GameState.Paused: return pause;
                case GameState.Results: return results;
                case GameState.Loading: return loading;
                case GameState.Records: return records;
                case GameState.Devices: return devices;
                default: return null;
            }
        }

        private void OnCancel()
        {
            _context.Audio.PlayUi(UiSound.Back);
            if (dialog.IsOpen)
            {
                dialog.Cancel();
            }
            else if (_current != null)
            {
                _current.HandleCancel();
            }
        }

        private void OnTab(int direction)
        {
            if (!dialog.IsOpen && _current != null)
            {
                _current.HandleTab(direction);
            }
        }

        private void PlayConfirm() => _context.Audio.PlayUi(UiSound.Confirm);

        private void Orbit(Vector2 delta) => _context.Systems.Camera.Orbit(delta.x, delta.y);

        private void Zoom(float delta) => _context.Systems.Camera.Zoom(delta);
    }
}
