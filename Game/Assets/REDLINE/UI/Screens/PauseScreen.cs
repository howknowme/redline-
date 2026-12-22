using Redline.Core;
using UnityEngine;

namespace Redline.UI
{
    public sealed class PauseScreen : UiScreen
    {
        [SerializeField] internal RedlineButton resumeButton;
        [SerializeField] internal RedlineButton restartButton;
        [SerializeField] internal RedlineButton settingsButton;
        [SerializeField] internal RedlineButton finishButton;
        [SerializeField] internal RedlineButton menuButton;

        protected override void OnInitialize()
        {
            resumeButton.Clicked += Context.Commands.ResumeRun;
            restartButton.Clicked += () => Ask("restart", Context.Commands.RestartRun);
            settingsButton.Clicked += () => Context.Commands.GoTo(GameState.Settings);
            finishButton.Clicked += Context.Commands.FinishRun;
            menuButton.Clicked += () => Ask("leave", () => Context.Commands.GoTo(GameState.MainMenu));
        }

        public override bool HandleCancel()
        {
            Context.Commands.ResumeRun();
            return true;
        }

        private void Ask(string id, System.Action confirmed) => Context.Dialog.Open(new DialogRequest
        {
            TitleKey = "dialog." + id + ".title",
            Message = () => Context.Localization.Get("dialog." + id + ".message"),
            ConfirmKey = "dialog." + id + ".confirm",
            CancelKey = "common.cancel",
            Confirmed = confirmed,
            FocusCancel = true,
        });
    }
}
