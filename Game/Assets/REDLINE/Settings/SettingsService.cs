using System;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;

namespace Redline.Settings
{
    public enum ApplyOutcome { Applied, AwaitingDisplayConfirmation }

    /// <summary>
    /// Edit session over settings: draft, apply, cancel, reset. A risky display change is never written
    /// as confirmed until the player accepts it; without an answer it is rolled back.
    /// </summary>
    public sealed class SettingsService
    {
        public const float DisplayConfirmationSeconds = 15f;

        private readonly IDisplayDriver _display;
        private GraphicsSettings? _previousDisplay;

        public SettingsService(SettingsCatalog catalog, SettingsData initial, IDisplayDriver display)
        {
            Catalog = catalog ?? throw new ArgumentNullException(nameof(catalog));
            _display = display ?? throw new ArgumentNullException(nameof(display));
            Active = (initial ?? throw new ArgumentNullException(nameof(initial))).Clone();
            catalog.Sanitize(Active);
            Draft = Active.Clone();
        }

        public SettingsCatalog Catalog { get; }

        /// <summary>Settings the game currently runs with.</summary>
        public SettingsData Active { get; private set; }

        /// <summary>Values being edited on the settings screen.</summary>
        public SettingsData Draft { get; private set; }

        public bool IsDirty => !Catalog.AreEqual(Active, Draft);
        public bool AwaitingDisplayConfirmation => _previousDisplay != null;
        public float ConfirmationSecondsLeft { get; private set; }

        /// <summary>Settings to persist. While a display change is unconfirmed this still holds the old mode.</summary>
        public SettingsData Persistent
        {
            get
            {
                SettingsData copy = Active.Clone();
                if (_previousDisplay != null)
                {
                    copy.Graphics.CopyDisplayFrom(_previousDisplay);
                }

                return copy;
            }
        }

        public event Action? DraftChanged;
        /// <summary>Raised whenever <see cref="Active"/> changes and has to be applied and saved.</summary>
        public event Action<SettingsData>? Applied;
        /// <summary>Raised when the display question is closed. True when the new mode was kept.</summary>
        public event Action<bool>? DisplayConfirmationClosed;

        public void SetDraft(string id, float value)
        {
            Catalog[id].Set(Draft, value, Active);
            DraftChanged?.Invoke();
        }

        public void SetDraftBindings(string overrides)
        {
            Draft.Controls.BindingOverrides = overrides ?? string.Empty;
            DraftChanged?.Invoke();
        }

        public void CancelDraft()
        {
            Draft = Active.Clone();
            DraftChanged?.Invoke();
        }

        public void ResetDraft(SettingsSection section)
        {
            Catalog.ResetSection(Draft, section);
            DraftChanged?.Invoke();
        }

        public ApplyOutcome Apply()
        {
            if (AwaitingDisplayConfirmation)
            {
                ConfirmDisplay();
            }

            Catalog.Sanitize(Draft);
            SettingsData previous = Active;
            Active = Draft.Clone();
            bool displayChanged = !Active.Graphics.SameDisplay(previous.Graphics);
            if (displayChanged)
            {
                _previousDisplay = previous.Graphics.Clone();
                ConfirmationSecondsLeft = DisplayConfirmationSeconds;
                ApplyDisplay();
            }

            Applied?.Invoke(Active);
            DraftChanged?.Invoke();
            return displayChanged ? ApplyOutcome.AwaitingDisplayConfirmation : ApplyOutcome.Applied;
        }

        /// <summary>Applies the stored display mode at startup without asking for confirmation.</summary>
        public void ApplyInitial()
        {
            ApplyDisplay();
            Applied?.Invoke(Active);
        }

        public void ConfirmDisplay()
        {
            if (_previousDisplay == null)
            {
                return;
            }

            _previousDisplay = null;
            ConfirmationSecondsLeft = 0f;
            Applied?.Invoke(Active);
            DisplayConfirmationClosed?.Invoke(true);
        }

        public void RevertDisplay()
        {
            if (_previousDisplay == null)
            {
                return;
            }

            Active.Graphics.CopyDisplayFrom(_previousDisplay);
            Draft.Graphics.CopyDisplayFrom(_previousDisplay);
            _previousDisplay = null;
            ConfirmationSecondsLeft = 0f;
            ApplyDisplay();
            Applied?.Invoke(Active);
            DraftChanged?.Invoke();
            DisplayConfirmationClosed?.Invoke(false);
        }

        /// <param name="unscaledDeltaTime">Real time, so the rollback also works while the game is paused.</param>
        public void Tick(float unscaledDeltaTime)
        {
            if (_previousDisplay == null)
            {
                return;
            }

            ConfirmationSecondsLeft = Math.Max(0f, ConfirmationSecondsLeft - MathUtil.Finite(unscaledDeltaTime));
            if (ConfirmationSecondsLeft <= 0f)
            {
                RevertDisplay();
            }
        }

        private void ApplyDisplay() =>
            _display.Apply(Active.Graphics.Width, Active.Graphics.Height, Active.Graphics.DisplayMode);
    }
}
