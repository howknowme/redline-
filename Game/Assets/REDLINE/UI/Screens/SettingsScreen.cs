using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;
using Redline.Input.Model;
using Redline.Settings;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Settings built from <see cref="SettingsCatalog"/>. Edits a draft; nothing changes before Apply.</summary>
    public sealed class SettingsScreen : UiScreen
    {
        [SerializeField] internal TabStrip sections;
        [SerializeField] internal UnityEngine.UI.ScrollRect scroll;
        [SerializeField] internal RedlineButton applyButton;
        [SerializeField] internal RedlineButton revertButton;
        [SerializeField] internal RedlineButton resetButton;
        [SerializeField] internal RedlineButton backButton;
        [SerializeField] internal TMP_Text statusText;
        [Tooltip("Column names above the key bindings.")]
        [SerializeField] internal RectTransform bindingsHeader;

        private readonly List<Action> _refresh = new List<Action>();
        private readonly List<DropdownRow> _dropdowns = new List<DropdownRow>();
        private readonly List<SliderRow> _sliders = new List<SliderRow>();
        private readonly List<BindingRow> _bindingRows = new List<BindingRow>();

        private readonly FocusGrid _focus = new FocusGrid();
        private bool _availabilityChanged;

        private SettingsService Service => Context.Settings;

        protected override void OnInitialize()
        {
            foreach (SettingDescriptor item in Service.Catalog.Items)
            {
                AddRow(item, sections.Page((int)item.Section));
            }

            ValueRow devices = Instantiate(Context.Theme.valueRow, sections.Page((int)SettingsSection.Controls));
            devices.name = "Devices";
            devices.Bind(Context.Localization, "devices.title");
            devices.Clicked += () => Context.Commands.GoTo(GameState.Devices);
            _refresh.Add(() => devices.SetValue(Context.Localization.Get("devices.open")));

            // Rows are appended at runtime, so the header moves below the sliders first.
            bindingsHeader.SetAsLastSibling();
            foreach (ActionDefinition action in ActionCatalog.Actions)
            {
                if (action.Rebindable)
                {
                    AddBindingRow(action, sections.Page((int)SettingsSection.Controls));
                }
            }

            sections.Initialize();
            sections.Changed += OnSectionChanged;
            applyButton.Clicked += Apply;
            revertButton.Clicked += Service.CancelDraft;
            resetButton.Clicked += () => Service.ResetDraft((SettingsSection)sections.Current);
            backButton.Clicked += Leave;
            Service.DraftChanged += Refresh;
            Service.DisplayConfirmationClosed += OnDisplayClosed;
            Context.Bindings.BindingsChanged += RefreshBindings;
            Context.Systems.Changed += Refresh;
            Context.Localization.LanguageChanged += Refresh;
            sections.Open(0);
            Refresh();
        }

        protected override void OnShown() => LinkFocus();

        private void OnDestroy()
        {
            if (Context == null)
            {
                return;
            }

            Service.DraftChanged -= Refresh;
            Service.DisplayConfirmationClosed -= OnDisplayClosed;
            Context.Bindings.BindingsChanged -= RefreshBindings;
            Context.Systems.Changed -= Refresh;
            Context.Localization.LanguageChanged -= Refresh;
        }

        public override void HandleTab(int direction)
        {
            if (!Context.Bindings.IsListening && !IsTyping())
            {
                sections.Step(direction);
            }
        }

        public override bool HandleCancel()
        {
            if (Context.Bindings.IsListening)
            {
                Context.Bindings.CancelRebind();
                return true;
            }

            // An open list and an active text field close themselves on the same key.
            if (_dropdowns.Exists(d => d.IsExpanded) || IsTyping())
            {
                return true;
            }

            Leave();
            return true;
        }

        private bool IsTyping() => _sliders.Exists(s => s.IsEditing);

        private void AddRow(SettingDescriptor item, RectTransform page)
        {
            UiTheme theme = Context.Theme;
            OptionRow row;
            switch (item.Kind)
            {
                case SettingKind.Slider:
                    SliderRow slider = Instantiate(theme.sliderRowWide, page);
                    slider.Configure(Context.Localization, item.LabelKey, item.Min, item.Max, item.Step,
                        item.Format == ValueFormat.Percent ? 0.01f : 1f, v => FormatValue(item.Format, v));
                    slider.ValueChanged += v => Service.SetDraft(item.Id, v);
                    _refresh.Add(() => slider.SetValue(item.Get(Service.Draft)));
                    _sliders.Add(slider);
                    row = slider;
                    break;
                case SettingKind.Toggle:
                    ToggleRow toggle = Instantiate(theme.toggleRow, page);
                    toggle.Configure(Context.Localization, item.LabelKey);
                    toggle.ValueChanged += v => Service.SetDraft(item.Id, v ? 1f : 0f);
                    _refresh.Add(() =>
                    {
                        // Refreshing an unchanged switch would cut its animation short.
                        bool value = item.Get(Service.Draft) > 0.5f;
                        if (toggle.toggle.isOn != value)
                        {
                            toggle.SetValue(value);
                        }
                    });
                    toggle.SetValue(item.Get(Service.Draft) > 0.5f);
                    row = toggle;
                    break;
                case SettingKind.Choice:
                    DropdownRow dropdown = Instantiate(theme.dropdownRow, page);
                    dropdown.Configure(Context.Localization, item.LabelKey, () => OptionTexts(item));
                    dropdown.IndexChanged += v => Service.SetDraft(item.Id, v);
                    _refresh.Add(() => dropdown.SetIndex(Mathf.RoundToInt(item.Get(Service.Draft))));
                    _dropdowns.Add(dropdown);
                    row = dropdown;
                    break;
                default:
                    throw new ArgumentOutOfRangeException(nameof(item), item.Kind, null);
            }

            row.name = item.Id;
            _refresh.Add(() =>
            {
                bool available = Context.Systems.IsFeatureAvailable(item.Feature);
                if (row.IsAvailable != available)
                {
                    row.SetAvailable(available);
                    _availabilityChanged = true;
                }
            });
        }

        private void AddBindingRow(ActionDefinition action, RectTransform page)
        {
            BindingRow row = Instantiate(Context.Theme.bindingRow, page);
            row.name = action.Id;
            row.Configure(Context.Localization, Context.Bindings, action);
            row.RebindRequested += (id, group) => StartRebind(row, id, group);
            _bindingRows.Add(row);
        }

        private void StartRebind(BindingRow row, string actionId, string group)
        {
            if (Context.Bindings.IsListening)
            {
                return;
            }

            row.SetListening(group);
            Context.Bindings.StartRebind(actionId, group, result =>
            {
                row.SetListening(null);
                if (result.Outcome == RebindOutcome.Conflict)
                {
                    AskConflict(result, group);
                }
                else if (result.Outcome == RebindOutcome.Completed)
                {
                    Service.SetDraftBindings(Context.Bindings.ExportOverrides());
                }
            });
        }

        private void AskConflict(RebindResult result, string group) => Context.Dialog.Open(new DialogRequest
        {
            TitleKey = "dialog.conflict.title",
            Message = () => Context.Localization.Format("dialog.conflict.message",
                Context.Localization.Get("action." + result.ConflictActionId)),
            ConfirmKey = "dialog.conflict.confirm",
            CancelKey = "common.cancel",
            Confirmed = () =>
            {
                Context.Bindings.ResolveConflict(result, group);
                Service.SetDraftBindings(Context.Bindings.ExportOverrides());
            },
        });

        private void Apply()
        {
            if (Service.Apply() == ApplyOutcome.AwaitingDisplayConfirmation)
            {
                Context.Dialog.Open(new DialogRequest
                {
                    TitleKey = "dialog.display.title",
                    Message = () => Context.Localization.Format("dialog.display.message",
                        Mathf.CeilToInt(Service.ConfirmationSecondsLeft)),
                    ConfirmKey = "dialog.display.confirm",
                    CancelKey = "dialog.display.cancel",
                    Confirmed = Service.ConfirmDisplay,
                    Cancelled = Service.RevertDisplay,
                    Countdown = () => Service.ConfirmationSecondsLeft,
                    FocusCancel = true,
                });
            }
        }

        private void OnDisplayClosed(bool kept) => Context.Dialog.Dismiss();

        private void Leave()
        {
            if (!Service.IsDirty)
            {
                Close();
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
                    Apply();
                    if (!Context.Dialog.IsOpen)
                    {
                        Close();
                    }
                },
                Cancelled = () =>
                {
                    Service.CancelDraft();
                    Close();
                },
            });
        }

        private void Close()
        {
            GameState? target = Context.States.BackTarget;
            if (target.HasValue)
            {
                Context.Commands.GoTo(target.Value);
            }
        }

        private void OnSectionChanged(int index)
        {
            scroll.content.anchoredPosition = Vector2.zero;
            scroll.velocity = Vector2.zero;
            LinkFocus();
        }

        private void LinkFocus()
        {
            if (!IsShown)
            {
                return;
            }

            _focus.Clear();
            _focus.Add(sections.tabs);
            _focus.AddPage(sections.Page(sections.Current));
            _focus.Add(applyButton, revertButton, resetButton, backButton);
            _focus.Link();
        }

        private void Refresh()
        {
            if (Context.Bindings.ExportOverrides() != Service.Draft.Controls.BindingOverrides)
            {
                Context.Bindings.ImportOverrides(Service.Draft.Controls.BindingOverrides);
            }

            foreach (Action refresh in _refresh)
            {
                refresh();
            }

            RefreshBindings();
            bool dirty = Service.IsDirty;
            if (applyButton.interactable != dirty || revertButton.interactable != dirty || _availabilityChanged)
            {
                applyButton.interactable = dirty;
                revertButton.interactable = dirty;
                _availabilityChanged = false;
                LinkFocus();
            }

            statusText.text = Context.Localization.Get(dirty ? "settings.status.dirty" : "settings.status.clean");
        }

        private void RefreshBindings()
        {
            foreach (BindingRow row in _bindingRows)
            {
                row.Refresh();
            }
        }

        private string FormatValue(ValueFormat format, float value)
        {
            switch (format)
            {
                case ValueFormat.Percent:
                    return Context.Formatter.Percent(value);
                case ValueFormat.Multiplier:
                    return Context.Formatter.Decimal(value, 1);
                case ValueFormat.Degrees:
                    return Context.Formatter.Decimal(value, 0) + Context.Localization.Get("unit.degree");
                default:
                    return Context.Formatter.Decimal(value, 0);
            }
        }

        private IReadOnlyList<string> OptionTexts(SettingDescriptor item)
        {
            var texts = new string[item.Options.Count];
            for (int i = 0; i < texts.Length; i++)
            {
                OptionLabel option = item.Options[i];
                texts[i] = option.IsKey ? Context.Localization.Get(option.Text) : option.Text;
            }

            return texts;
        }
    }
}
