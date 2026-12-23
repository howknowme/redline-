using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;
using Redline.Input.Model;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Wheels, pedals, handbrakes and shifters: profiles, axis calibration and button assignment.</summary>
    public sealed class DevicesScreen : UiScreen
    {
        [SerializeField] internal ScrollRect scroll;
        [SerializeField] internal RectTransform list;
        [SerializeField] internal TMP_Text devicesText;
        [SerializeField] internal RedlineButton createButton;
        [SerializeField] internal RedlineButton deleteButton;
        [SerializeField] internal RedlineButton clearButton;
        [SerializeField] internal RedlineButton backButton;

        private readonly FocusGrid _focus = new FocusGrid();
        private readonly List<AxisReading> _readings = new List<AxisReading>();
        private readonly Dictionary<AxisRole, ValueRow> _axisRows = new Dictionary<AxisRole, ValueRow>();
        private readonly Dictionary<RigButton, ValueRow> _buttonRows = new Dictionary<RigButton, ValueRow>();
        private DropdownRow _profileRow;
        private SliderRow _degreesRow;
        private RigButton? _listening;
        private int _listenFrom;

        private DeviceProfiles Profiles => Context.Equipment;

        protected override void OnInitialize()
        {
            _profileRow = Instantiate(Context.Theme.dropdownRow, list);
            _profileRow.name = "Profile";
            _profileRow.Configure(Context.Localization, "devices.profile", ProfileNames);
            _profileRow.IndexChanged += Profiles.Select;

            foreach (AxisRole role in (AxisRole[])Enum.GetValues(typeof(AxisRole)))
            {
                ValueRow row = AddRow(role.ToString(), LabelKey(role));
                row.Clicked += () => StartCapture(role);
                _axisRows.Add(role, row);
            }

            _degreesRow = Instantiate(Context.Theme.sliderRowWide, list);
            _degreesRow.name = "WheelDegrees";
            _degreesRow.Configure(Context.Localization, "devices.wheel_degrees", DeviceProfiles.MinWheelDegrees,
                DeviceProfiles.MaxWheelDegrees, 30f, 1f,
                v => Context.Formatter.Decimal(v, 0) + Context.Localization.Get("unit.degree"));
            _degreesRow.ValueChanged += v => Profiles.SetWheelDegrees(Mathf.RoundToInt(v));

            foreach (RigButton button in (RigButton[])Enum.GetValues(typeof(RigButton)))
            {
                ValueRow row = AddRow(button.ToString(), LabelKey(button));
                row.Clicked += () => Listen(button);
                _buttonRows.Add(button, row);
            }

            firstSelected = _profileRow.dropdown;
            createButton.Clicked += Profiles.Create;
            deleteButton.Clicked += AskDelete;
            clearButton.Clicked += AskClear;
            backButton.Clicked += Leave;
            Profiles.Changed += Refresh;
            Context.Rig.DevicesChanged += Refresh;
            Context.Localization.LanguageChanged += Refresh;
            Refresh();
        }

        private void OnDestroy()
        {
            if (Context != null)
            {
                Profiles.Changed -= Refresh;
                Context.Rig.DevicesChanged -= Refresh;
                Context.Localization.LanguageChanged -= Refresh;
            }
        }

        public override bool HandleCancel()
        {
            if (_listening.HasValue)
            {
                StopListening();
            }
            else if (!_profileRow.IsExpanded && !_degreesRow.IsEditing)
            {
                Leave();
            }

            return true;
        }

        protected override void OnShown() => Refresh();

        protected override void OnHidden() => _listening = null;

        protected override void Update()
        {
            base.Update();
            if (!IsShown)
            {
                return;
            }

            foreach (KeyValuePair<AxisRole, ValueRow> pair in _axisRows)
            {
                AxisAssignment axis = Profiles.FindAxis(pair.Key);
                bool connected = Context.Rig.TryRead(axis, out float raw);
                pair.Value.SetMeter(!connected ? 0f : pair.Key == AxisRole.Steering
                    ? (AxisCalibration.Wheel(axis, raw) + 1f) * 0.5f : AxisCalibration.Pedal(axis, raw));
            }

            // The press that started listening must not be taken as the answer.
            if (_listening.HasValue && Time.frameCount > _listenFrom
                && Context.Rig.TryGetPressedButton(out string device, out string control))
            {
                RigButton button = _listening.Value;
                _listening = null;
                Profiles.SetButton(button, device, control);
            }
        }

        private static string LabelKey(AxisRole role) => role == AxisRole.Steering ? "action.SteerAxis" : "action." + role;

        private static string LabelKey(RigButton button) =>
            HPatternShifter.GearOf(button).HasValue ? "devices.button." + button
            : button == RigButton.Handbrake ? "devices.button.Handbrake" : "action." + button;

        private ValueRow AddRow(string rowName, string labelKey)
        {
            ValueRow row = Instantiate(Context.Theme.valueRow, list);
            row.name = rowName;
            row.Bind(Context.Localization, labelKey);
            return row;
        }

        private void StartCapture(AxisRole role)
        {
            StopListening();
            if (Context.Rig.Devices.Count == 0)
            {
                Context.Dialog.Open(new DialogRequest
                {
                    TitleKey = "devices.none.title",
                    Message = () => Context.Localization.Get("devices.none.message"),
                    ConfirmKey = "common.ok",
                });
                return;
            }

            Ask(new AxisCapture(role));
        }

        private void Ask(AxisCapture capture)
        {
            string kind = capture.Role == AxisRole.Steering ? "wheel" : "pedal";
            Context.Dialog.Open(new DialogRequest
            {
                TitleKey = LabelKey(capture.Role),
                Message = () => Context.Localization.Get("devices.capture." + kind + "." + capture.Step),
                ConfirmKey = "common.next",
                CancelKey = "common.cancel",
                Confirmed = () => Confirm(capture),
            });
        }

        private void Confirm(AxisCapture capture)
        {
            Context.Rig.ReadAxes(_readings);
            switch (capture.Confirm(_readings))
            {
                case CaptureStep.Done:
                    Profiles.SetAxis(capture.Result);
                    break;
                case CaptureStep.Failed:
                    Context.Dialog.Open(new DialogRequest
                    {
                        TitleKey = "devices.failed.title",
                        Message = () => Context.Localization.Get("devices.failed.message"),
                        ConfirmKey = "common.retry",
                        CancelKey = "common.cancel",
                        Confirmed = () => Ask(new AxisCapture(capture.Role)),
                    });
                    break;
                default:
                    Ask(capture);
                    break;
            }
        }

        private void Listen(RigButton button)
        {
            _listening = button;
            _listenFrom = Time.frameCount;
            Refresh();
        }

        private void StopListening()
        {
            _listening = null;
            Refresh();
        }

        private void AskDelete() => Question("delete", Profiles.DeleteActive);

        private void AskClear() => Question("clear", Profiles.ClearActive);

        private void Question(string id, Action confirmed) => Context.Dialog.Open(new DialogRequest
        {
            TitleKey = "devices." + id + ".title",
            Message = () => Context.Localization.Get("devices." + id + ".message"),
            ConfirmKey = "devices." + id + ".confirm",
            CancelKey = "common.cancel",
            Confirmed = confirmed,
            FocusCancel = true,
        });

        private void Leave() => Context.Commands.GoTo(GameState.Settings);

        private void Refresh()
        {
            _profileRow.RefreshOptions();
            _profileRow.SetIndex(IndexOfActive());
            _degreesRow.SetValue(Profiles.Active.WheelDegrees);
            foreach (KeyValuePair<AxisRole, ValueRow> pair in _axisRows)
            {
                AxisAssignment axis = Profiles.FindAxis(pair.Key);
                pair.Value.SetValue(axis == null ? Context.Localization.Get("controls.unbound") : Describe(axis.Device, axis.Control));
            }

            foreach (KeyValuePair<RigButton, ValueRow> pair in _buttonRows)
            {
                ButtonAssignment button = Profiles.FindButton(pair.Key);
                pair.Value.SetValue(_listening == pair.Key ? Context.Localization.Get("controls.press_control")
                    : button == null ? Context.Localization.Get("controls.unbound") : Describe(button.Device, button.Control));
            }

            createButton.interactable = Profiles.CanCreate;
            deleteButton.interactable = Profiles.CanDelete;
            IReadOnlyList<string> devices = Context.Rig.Devices;
            devicesText.text = devices.Count == 0 ? Context.Localization.Get("devices.not_found")
                : Context.Localization.Format("devices.found", string.Join(", ", devices));
            LinkFocus();
        }

        private void LinkFocus()
        {
            _focus.Clear();
            _focus.AddPage(list);
            _focus.Add(createButton, deleteButton, clearButton, backButton);
            _focus.Link();
        }

        /// <summary>Assignments of a device that is not connected now stay visible and are marked.</summary>
        private string Describe(string device, string control)
        {
            foreach (string connected in Context.Rig.Devices)
            {
                if (connected == device)
                {
                    return control;
                }
            }

            return Context.Localization.Format("devices.offline", control);
        }

        private int IndexOfActive()
        {
            for (int i = 0; i < Profiles.All.Count; i++)
            {
                if (Profiles.All[i] == Profiles.Active)
                {
                    return i;
                }
            }

            return 0;
        }

        private IReadOnlyList<string> ProfileNames()
        {
            var names = new string[Profiles.All.Count];
            for (int i = 0; i < names.Length; i++)
            {
                DeviceProfile profile = Profiles.All[i];
                names[i] = Context.Localization.Format("devices.profile_name", i + 1)
                    + (profile.Axes.Count > 0 ? " · " + profile.Axes[0].Device : string.Empty);
            }

            return names;
        }
    }
}
