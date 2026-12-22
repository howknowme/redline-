using Redline.Contracts;
using Redline.Core;
using Redline.Core.Motion;
using Redline.Data;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    public sealed class ResultsScreen : UiScreen
    {
        [SerializeField] internal TMP_Text scoreText;
        [SerializeField] internal GameObject recordBadge;
        [SerializeField] internal TMP_Text bestDriftText;
        [SerializeField] internal TMP_Text comboText;
        [SerializeField] internal TMP_Text durationText;
        [SerializeField] internal TMP_Text lengthText;
        [SerializeField] internal TMP_Text personalBestText;
        [SerializeField] internal PolylineGraphic trackLine;
        [SerializeField] internal RectTransform startMarker;
        [SerializeField] internal GameObject trackMissing;
        [SerializeField] internal RedlineButton retryButton;
        [SerializeField] internal RedlineButton garageButton;
        [SerializeField] internal RedlineButton menuButton;

        private readonly NumberBuffer _buffer = new NumberBuffer();
        private FloatTween _count = new FloatTween(1f);
        private RunResult _result;
        private long _shownScore = -1;

        protected override bool RemembersFocus => false;

        protected override void OnInitialize()
        {
            retryButton.Clicked += Context.Commands.RestartRun;
            garageButton.Clicked += () => Context.Commands.GoTo(GameState.Garage);
            menuButton.Clicked += () => Context.Commands.GoTo(GameState.MainMenu);
            Context.Localization.LanguageChanged += RefreshStats;
        }

        private void OnDestroy()
        {
            if (Context != null)
            {
                Context.Localization.LanguageChanged -= RefreshStats;
            }
        }

        public override bool HandleCancel()
        {
            Context.Commands.GoTo(GameState.MainMenu);
            return true;
        }

        protected override void OnShown()
        {
            _result = Context.Commands.LastResult;
            _shownScore = -1;
            _count.Snap(0f);
            _count.To(1f, Context.Theme.Duration(UiTokens.Timing.Count), UiTokens.Timing.CountEase);
            RefreshStats();
            RefreshTrack();
            RenderScore();
        }

        protected override void Update()
        {
            base.Update();
            if (_count.IsRunning)
            {
                _count.Tick(Time.unscaledDeltaTime);
                RenderScore();
            }
        }

        private void RenderScore()
        {
            if (_result == null)
            {
                scoreText.text = "—";
                recordBadge.SetActive(false);
                return;
            }

            long value = _count.IsRunning ? (long)(_result.TotalScore * (double)_count.Value) : _result.TotalScore;
            if (value != _shownScore)
            {
                _shownScore = value;
                _buffer.Grouped(value);
                _buffer.ApplyTo(scoreText);
            }

            recordBadge.SetActive(!_count.IsRunning && _result.IsNewRecord);
        }

        private void RefreshStats()
        {
            if (_result == null)
            {
                bestDriftText.text = comboText.text = durationText.text = lengthText.text = personalBestText.text = "—";
                return;
            }

            bestDriftText.text = Context.Formatter.Integer(_result.BestDrift);
            comboText.text = Context.Formatter.Multiplier(_result.MaxCombo);
            durationText.text = Context.Formatter.Duration(_result.DurationSeconds);
            lengthText.text = _result.TrackLengthMeters > 0f
                ? Context.Formatter.Distance(_result.TrackLengthMeters, Context.Settings.Active.Interface.SpeedUnit)
                : "—";
            personalBestText.text = Context.Formatter.Integer(_result.PersonalBest);
        }

        private void RefreshTrack()
        {
            ITrackProvider track = Context.Systems.Track;
            bool hasOutline = track.IsAvailable && track.Outline.Count >= 2;
            trackLine.enabled = hasOutline;
            startMarker.gameObject.SetActive(hasOutline);
            trackMissing.SetActive(!hasOutline);
            if (hasOutline)
            {
                trackLine.SetTrack(track.Outline, track.IsClosed);
                // The marker is anchored to the center of the map.
                startMarker.anchoredPosition = trackLine.GetLocalPoint(0) - trackLine.rectTransform.rect.center;
            }
        }
    }
}
