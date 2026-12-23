using Redline.Contracts;
using Redline.Data;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>In-race readouts. Reads telemetry contracts only and hides everything that has no source.</summary>
    public sealed class HudScreen : UiScreen
    {
        [SerializeField] internal CanvasGroup readouts;
        [SerializeField] internal RectTransform[] scaledGroups = new RectTransform[0];
        [SerializeField] internal GameObject dashGroup;
        [SerializeField] internal GameObject scoreGroup;
        [SerializeField] internal TachometerView tachometer;
        [SerializeField] internal DashView dash;
        [SerializeField] internal ScoreView score;
        [SerializeField] internal DriftAngleView driftAngle;

        private bool _hiddenByPlayer;

        public bool IsHiddenByPlayer => _hiddenByPlayer;

        public void ToggleVisibility()
        {
            _hiddenByPlayer = !_hiddenByPlayer;
            ApplySettings(Context.Settings.Active);
        }

        protected override void OnInitialize()
        {
            score.Initialize(Context.Theme, Context.Localization);
            Context.Settings.Applied += ApplySettings;
            Context.Localization.LanguageChanged += OnLanguageChanged;
            Context.Systems.Changed += OnSystemsChanged;
            ApplySettings(Context.Settings.Active);
        }

        protected override void OnShown()
        {
            tachometer.ResetMotion();
            dash.ResetMotion();
        }

        private void OnDestroy()
        {
            if (Context == null)
            {
                return;
            }

            Context.Settings.Applied -= ApplySettings;
            Context.Localization.LanguageChanged -= OnLanguageChanged;
            Context.Systems.Changed -= OnSystemsChanged;
        }

        protected override void Update()
        {
            base.Update();
            if (!IsShown || _hiddenByPlayer)
            {
                return;
            }

            float deltaTime = Time.unscaledDeltaTime;
            IVehicleTelemetry vehicle = Context.Systems.Vehicle;
            if (vehicle.IsAvailable)
            {
                tachometer.Render(vehicle.Rpm, vehicle.RedlineRpm, vehicle.MaxRpm, deltaTime);
                dash.Render(vehicle, deltaTime);
            }

            IDriftTelemetry drift = Context.Systems.Drift;
            if (drift.IsAvailable)
            {
                score.Render(Context.Scoring.Current, deltaTime);
                driftAngle.Render(drift.Sample.DriftAngle);
            }
        }

        private void OnLanguageChanged() => ApplySettings(Context.Settings.Active);

        private void OnSystemsChanged() => ApplySettings(Context.Settings.Active);

        private void ApplySettings(SettingsData settings)
        {
            InterfaceSettings options = settings.Interface;
            readouts.alpha = _hiddenByPlayer ? 0f : options.HudOpacity;
            foreach (RectTransform group in scaledGroups)
            {
                group.localScale = new Vector3(options.HudScale, options.HudScale, 1f);
            }

            bool hasDrift = Context.Systems.Drift.IsAvailable;
            dashGroup.SetActive(Context.Systems.Vehicle.IsAvailable);
            scoreGroup.SetActive(hasDrift && options.ShowScore);
            driftAngle.gameObject.SetActive(hasDrift && options.ShowDriftAngle);
            tachometer.gameObject.SetActive(options.ShowTachometer);
            dash.SetUnit(options.SpeedUnit, Context.Formatter.SpeedUnitName(options.SpeedUnit),
                Context.Localization.Get("hud.reverse"), Context.Localization.Get("hud.neutral"));
        }
    }
}
