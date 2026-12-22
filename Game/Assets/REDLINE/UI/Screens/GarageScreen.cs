using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;
using Redline.Garage;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Edits and stores the vehicle setup. The effect on the car appears once model and physics are connected.</summary>
    public sealed class GarageScreen : UiScreen
    {
        [SerializeField] internal TabStrip categories;
        [SerializeField] internal UnityEngine.UI.ScrollRect scroll;
        [SerializeField] internal DropdownRow presetRow;
        [SerializeField] internal RedlineButton savePresetButton;
        [SerializeField] internal RedlineButton deletePresetButton;
        [SerializeField] internal RedlineButton applyButton;
        [SerializeField] internal RedlineButton resetButton;
        [SerializeField] internal RedlineButton backButton;
        [SerializeField] internal TMP_Text statusText;

        private readonly Dictionary<string, SliderRow> _sliders = new Dictionary<string, SliderRow>();
        private SwatchRow _bodyRow;
        private SwatchRow _wheelRow;
        private DropdownRow _liveryRow;

        private GarageService Service => Context.Garage;

        protected override void OnInitialize()
        {
            BuildRows();
            categories.Initialize();
            categories.Changed += _ => scroll.content.anchoredPosition = Vector2.zero;
            presetRow.Configure(Context.Localization, "garage.preset", PresetTexts);
            presetRow.IndexChanged += LoadPreset;
            savePresetButton.Clicked += SavePreset;
            deletePresetButton.Clicked += DeletePreset;
            applyButton.Clicked += Service.Apply;
            resetButton.Clicked += AskReset;
            backButton.Clicked += Leave;

            Service.DraftReplaced += RefreshAll;
            Service.ParameterChanged += OnParameterChanged;
            Service.AppearanceChanged += OnAppearanceChanged;
            Service.SetupApplied += OnApplied;
            Service.PresetsChanged += presetRow.RefreshOptions;
            Context.Systems.Changed += RefreshStatus;
            Context.Localization.LanguageChanged += RefreshAll;
            categories.Open(0);
            RefreshAll();
        }

        private void OnDestroy()
        {
            if (Context == null)
            {
                return;
            }

            Service.DraftReplaced -= RefreshAll;
            Service.ParameterChanged -= OnParameterChanged;
            Service.AppearanceChanged -= OnAppearanceChanged;
            Service.SetupApplied -= OnApplied;
            Service.PresetsChanged -= presetRow.RefreshOptions;
            Context.Systems.Changed -= RefreshStatus;
            Context.Localization.LanguageChanged -= RefreshAll;
        }

        public override void HandleTab(int direction)
        {
            if (!IsTyping())
            {
                categories.Step(direction);
            }
        }

        public override bool HandleCancel()
        {
            if (!presetRow.IsExpanded && !_liveryRow.IsExpanded && !IsTyping())
            {
                Leave();
            }

            return true;
        }

        private bool IsTyping()
        {
            foreach (SliderRow row in _sliders.Values)
            {
                if (row.IsEditing)
                {
                    return true;
                }
            }

            return false;
        }

        private void BuildRows()
        {
            UiTheme theme = Context.Theme;
            RectTransform appearance = categories.Page((int)GarageCategory.Appearance);
            _bodyRow = Instantiate(theme.swatchRow, appearance);
            _bodyRow.name = "BodyColor";
            _bodyRow.Configure(Context.Localization, "garage.body_color", TuningCatalog.BodyPaints);
            _bodyRow.PaintChosen += Service.SetBodyColor;

            _liveryRow = Instantiate(theme.dropdownRow, appearance);
            _liveryRow.name = "Livery";
            _liveryRow.Configure(Context.Localization, "garage.livery", LiveryTexts);
            _liveryRow.IndexChanged += i => Service.SetLivery(TuningCatalog.Liveries[i]);

            _wheelRow = Instantiate(theme.swatchRow, categories.Page((int)GarageCategory.Wheels));
            _wheelRow.name = "WheelColor";
            _wheelRow.Configure(Context.Localization, "garage.wheel_color", TuningCatalog.WheelPaints);
            _wheelRow.PaintChosen += Service.SetWheelColor;

            foreach (TuningParameter parameter in TuningCatalog.Parameters)
            {
                SliderRow row = Instantiate(theme.sliderRow, categories.Page((int)parameter.Category));
                row.name = parameter.Id;
                row.Configure(Context.Localization, parameter.LabelKey, parameter.Min, parameter.Max, parameter.Step, 1f,
                    v => Format(parameter, v));
                row.ValueChanged += v => row.SetValue(Service.SetParameter(parameter.Id, v));
                _sliders.Add(parameter.Id, row);
            }
        }

        private string Format(TuningParameter parameter, float value)
        {
            string number = Context.Formatter.Decimal(value, parameter.Decimals);
            if (parameter.UnitKey.Length == 0)
            {
                return number;
            }

            string unit = Context.Localization.Get(parameter.UnitKey);
            bool attached = parameter.UnitKey == "unit.degree" || parameter.UnitKey == "unit.percent";
            return attached ? number + unit : number + Localization.DisplayFormatter.NoBreakSpace + unit;
        }

        private IReadOnlyList<string> LiveryTexts()
        {
            var texts = new string[TuningCatalog.Liveries.Count];
            for (int i = 0; i < texts.Length; i++)
            {
                texts[i] = Context.Localization.Get("livery." + TuningCatalog.Liveries[i]);
            }

            return texts;
        }

        /// <summary>Order: current setup, built-in presets, user presets.</summary>
        private IReadOnlyList<string> PresetTexts()
        {
            var texts = new List<string> { Context.Localization.Get("preset.current") };
            foreach (string id in TuningCatalog.BuiltInPresets)
            {
                texts.Add(Context.Localization.Get("preset." + id));
            }

            foreach (VehiclePreset preset in Service.UserPresets)
            {
                texts.Add(Context.Localization.Format("preset.user", preset.Number));
            }

            return texts;
        }

        private VehiclePreset SelectedUserPreset
        {
            get
            {
                int index = presetRow.Index - 1 - TuningCatalog.BuiltInPresets.Count;
                return index >= 0 && index < Service.UserPresets.Count ? Service.UserPresets[index] : null;
            }
        }

        private void LoadPreset(int index)
        {
            int builtIn = index - 1;
            if (builtIn >= 0 && builtIn < TuningCatalog.BuiltInPresets.Count)
            {
                Service.LoadBuiltInPreset(TuningCatalog.BuiltInPresets[builtIn]);
            }
            else if (SelectedUserPreset != null)
            {
                Service.LoadUserPreset(SelectedUserPreset.Id);
            }

            presetRow.SetIndex(index);
            RefreshStatus();
        }

        private void SavePreset()
        {
            if (Service.SavePreset() != null)
            {
                presetRow.SetIndex(TuningCatalog.BuiltInPresets.Count + Service.UserPresets.Count);
                RefreshStatus();
            }
        }

        private void DeletePreset()
        {
            VehiclePreset preset = SelectedUserPreset;
            if (preset != null)
            {
                Service.DeletePreset(preset.Id);
                presetRow.SetIndex(0);
                RefreshStatus();
                presetRow.Focusable.Select();
            }
        }

        private void AskReset() => Context.Dialog.Open(new DialogRequest
        {
            TitleKey = "dialog.reset.title",
            Message = () => Context.Localization.Get("dialog.reset.message"),
            ConfirmKey = "common.reset",
            CancelKey = "common.cancel",
            Confirmed = Service.Reset,
            FocusCancel = true,
        });

        private void Leave()
        {
            if (!Service.IsDirty)
            {
                Context.Commands.GoTo(GameState.MainMenu);
                return;
            }

            Context.Dialog.Open(new DialogRequest
            {
                TitleKey = "dialog.unsaved.title",
                Message = () => Context.Localization.Get("dialog.unsaved.message"),
                ConfirmKey = "common.apply",
                CancelKey = "dialog.unsaved.discard",
                Confirmed = () =>
                {
                    Service.Apply();
                    Context.Commands.GoTo(GameState.MainMenu);
                },
                Cancelled = () =>
                {
                    Service.CancelDraft();
                    Context.Commands.GoTo(GameState.MainMenu);
                },
            });
        }

        private void OnParameterChanged(string id, float value) => MarkEdited();

        private void OnAppearanceChanged(VehicleSetup setup) => RefreshStatus();

        private void OnApplied(VehicleSetup setup) => RefreshStatus();

        private void MarkEdited()
        {
            presetRow.SetIndex(0);
            RefreshStatus();
        }

        private void RefreshAll()
        {
            VehicleSetup draft = Service.Draft;
            foreach (KeyValuePair<string, SliderRow> pair in _sliders)
            {
                pair.Value.SetValue(draft.Parameters[pair.Key]);
            }

            _bodyRow.SetPaint(draft.BodyColor);
            _wheelRow.SetPaint(draft.WheelColor);
            _liveryRow.SetIndex(IndexOf(TuningCatalog.Liveries, draft.Livery));
            presetRow.SetIndex(0);
            RefreshStatus();
        }

        private void RefreshStatus()
        {
            applyButton.interactable = Service.IsDirty;
            deletePresetButton.interactable = SelectedUserPreset != null;
            savePresetButton.interactable = Service.UserPresets.Count < GarageService.MaxUserPresets;
            bool connected = Context.Systems.Tuning.IsAvailable && Context.Systems.Customization.IsAvailable;
            statusText.text = Context.Localization.Get(!connected ? "garage.status.not_connected"
                : Service.IsDirty ? "settings.status.dirty" : "settings.status.clean");
        }

        private static int IndexOf(IReadOnlyList<string> values, string value)
        {
            for (int i = 0; i < values.Count; i++)
            {
                if (values[i] == value)
                {
                    return i;
                }
            }

            return 0;
        }
    }
}
