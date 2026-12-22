using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.Scoring;
using Redline.UI;
using UnityEngine;

namespace Redline.App
{
    /// <summary>Turns interface and input requests into state changes and run control.</summary>
    public sealed class GameFlow : IGameCommands, IDisposable
    {
        private readonly GameStateMachine _states;
        private readonly RuntimeSystems _systems;
        private readonly RaceSession _session;
        private readonly SaveDocument _save;
        private readonly Action _persist;
        private readonly IInputProvider _input;
        private readonly ILocalizationService _localization;
        private readonly ScreenRouter _router;

        public GameFlow(GameStateMachine states, RuntimeSystems systems, RaceSession session, SaveDocument save,
            Action persist, IInputProvider input, ILocalizationService localization, ScreenRouter router)
        {
            _states = states;
            _systems = systems;
            _session = session;
            _save = save;
            _persist = persist;
            _input = input;
            _localization = localization;
            _router = router;

            _states.Changed += OnStateChanged;
            _input.PauseRequested += Pause;
            _input.ActiveDeviceLost += Pause;
            _input.PhotoModeRequested += TogglePhotoMode;
            _input.CancelRequested += LeavePhotoMode;
            _input.HudToggleRequested += ToggleHud;
            _input.TelemetryToggleRequested += ToggleTelemetry;
            _input.ShiftRequested += Shift;
            _input.CameraRequested += CycleCamera;
            _input.RecoverRequested += Recover;
            _input.HeadlightsRequested += ToggleHeadlights;
        }

        public RunResult LastResult => _session.LastResult;

        public void Dispose()
        {
            _states.Changed -= OnStateChanged;
            _input.PauseRequested -= Pause;
            _input.ActiveDeviceLost -= Pause;
            _input.PhotoModeRequested -= TogglePhotoMode;
            _input.CancelRequested -= LeavePhotoMode;
            _input.HudToggleRequested -= ToggleHud;
            _input.TelemetryToggleRequested -= ToggleTelemetry;
            _input.ShiftRequested -= Shift;
            _input.CameraRequested -= CycleCamera;
            _input.RecoverRequested -= Recover;
            _input.HeadlightsRequested -= ToggleHeadlights;
            Time.timeScale = 1f;
        }

        public void StartRun()
        {
            if (!_states.CanGo(GameState.Race))
            {
                return;
            }

            if (!_session.Start())
            {
                _router.Dialog.Open(new DialogRequest
                {
                    TitleKey = "dialog.no_race.title",
                    Message = () => _localization.Get("dialog.no_race.message"),
                    ConfirmKey = "common.ok",
                });
                return;
            }

            _states.TryGo(GameState.Race);
        }

        public void RestartRun() => StartRun();

        public void ResumeRun()
        {
            if (_states.Current == GameState.Paused)
            {
                _states.TryGo(GameState.Race);
            }
        }

        public void FinishRun()
        {
            if (!_states.CanGo(GameState.Results))
            {
                return;
            }

            RunResult result = _session.Finish();
            if (result == null)
            {
                return;
            }

            _save.Profile.CompletedRuns++;
            _save.Profile.TotalDriveSeconds += result.DurationSeconds;
            _save.Profile.LifetimeScore += result.TotalScore;
            _persist();
            _states.TryGo(GameState.Results);
        }

        public void GoTo(GameState state)
        {
            if (!_states.CanGo(state))
            {
                return;
            }

            if (state == GameState.MainMenu)
            {
                _session.Abort();
            }

            _states.TryGo(state);
        }

        public void QuitGame()
        {
            _persist();
#if UNITY_EDITOR
            UnityEditor.EditorApplication.isPlaying = false;
#else
            Application.Quit();
#endif
        }

        /// <summary>Called every frame after input was read.</summary>
        public void Tick(float deltaTime, float unscaledDeltaTime)
        {
            if (_states.Current == GameState.Race)
            {
                _systems.Controller.SetControls(_input.Vehicle);
                _session.Tick(deltaTime);
            }

            if (_states.Current == GameState.Garage || _states.Current == GameState.PhotoMode)
            {
                _input.ReadLook(out float x, out float y, out float zoom);
                if (x != 0f || y != 0f)
                {
                    _systems.Camera.Orbit(x, y);
                }

                if (zoom != 0f)
                {
                    _systems.Camera.Zoom(zoom);
                }
            }
        }

        public void Pause()
        {
            if (_states.Current == GameState.Race)
            {
                _states.TryGo(GameState.Paused);
            }
        }

        private void OnStateChanged(GameState previous, GameState next)
        {
            _input.SetContext(next == GameState.Race ? InputContext.Gameplay : InputContext.UI);
            bool frozen = _session.IsActive && next != GameState.Race;
            _session.SetPaused(frozen);
            Time.timeScale = frozen ? 0f : 1f;
            Cursor.visible = next != GameState.Race;
            Cursor.lockState = next == GameState.Race ? CursorLockMode.Confined : CursorLockMode.None;
        }

        private void TogglePhotoMode()
        {
            if (_systems.Camera.IsAvailable && _states.TryGo(GameState.PhotoMode))
            {
                _systems.Camera.SetPhotoMode(true);
            }
        }

        private void LeavePhotoMode()
        {
            if (_states.Current == GameState.PhotoMode)
            {
                _systems.Camera.SetPhotoMode(false);
                _states.TryGo(GameState.Race);
            }
        }

        private void ToggleHud() => _router.Hud.ToggleVisibility();

        private void ToggleTelemetry() => _router.Telemetry.Toggle();

        private void Shift(int direction) => _systems.Controller.RequestShift(direction);

        private void CycleCamera() => _systems.Camera.CycleView();

        private void Recover() => _systems.Controller.Recover();

        private void ToggleHeadlights() => _systems.Controller.ToggleHeadlights();
    }
}
