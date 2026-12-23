using Redline.Core;
using UnityEngine;

namespace Redline.UI
{
    public sealed class MainMenuScreen : UiScreen
    {
        [SerializeField] internal RedlineButton raceButton;
        [SerializeField] internal RedlineButton garageButton;
        [SerializeField] internal RedlineButton recordsButton;
        [SerializeField] internal RedlineButton settingsButton;
        [SerializeField] internal RedlineButton exitButton;

        protected override void OnInitialize()
        {
            raceButton.Clicked += Context.Commands.StartRun;
            garageButton.Clicked += () => Context.Commands.GoTo(GameState.Garage);
            recordsButton.Clicked += () => Context.Commands.GoTo(GameState.Records);
            settingsButton.Clicked += () => Context.Commands.GoTo(GameState.Settings);
            exitButton.Clicked += AskExit;
        }

        public override bool HandleCancel()
        {
            AskExit();
            return true;
        }

        private void AskExit() => Context.Dialog.Open(new DialogRequest
        {
            TitleKey = "dialog.exit.title",
            Message = () => Context.Localization.Get("dialog.exit.message"),
            ConfirmKey = "dialog.exit.confirm",
            CancelKey = "common.cancel",
            Confirmed = Context.Commands.QuitGame,
            FocusCancel = true,
        });
    }
}
