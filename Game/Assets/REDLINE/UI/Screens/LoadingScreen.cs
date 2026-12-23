using Redline.Contracts;
using Redline.Core;
using Redline.Core.Motion;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Shows the real progress of <see cref="IRunLoader"/>. It opens only while something is loading.</summary>
    public sealed class LoadingScreen : UiScreen
    {
        [SerializeField] internal RectTransform progressFill;
        [SerializeField] internal TMP_Text percentText;
        [SerializeField] internal RedlineButton cancelButton;

        private SmoothedValue _progress;
        private int _percent = -1;

        protected override bool RemembersFocus => false;

        protected override void OnInitialize() => cancelButton.Clicked += Cancel;

        public override bool HandleCancel()
        {
            Cancel();
            return true;
        }

        protected override void OnShown()
        {
            _progress.Reset();
            Render(Context.Systems.Loader.Progress);
        }

        protected override void Update()
        {
            base.Update();
            if (IsShown)
            {
                Render(Context.Systems.Loader.Progress);
            }
        }

        private void Cancel() => Context.Commands.GoTo(GameState.MainMenu);

        private void Render(float progress)
        {
            float shown = _progress.Tick(Mathf.Clamp01(progress), UiTokens.Timing.ProgressRate, Time.unscaledDeltaTime);
            progressFill.anchorMax = new Vector2(shown, progressFill.anchorMax.y);
            int percent = Mathf.RoundToInt(shown * 100f);
            if (percent != _percent)
            {
                _percent = percent;
                percentText.SetText("{0}%", percent);
            }
        }
    }
}
