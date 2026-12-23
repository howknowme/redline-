using System;
using Redline.Contracts;
using Redline.Input.Model;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>One action with its keyboard and gamepad binding.</summary>
    public sealed class BindingRow : OptionRow
    {
        [SerializeField] internal RedlineButton keyboardButton;
        [SerializeField] internal RedlineButton gamepadButton;

        private IBindingService _bindings;
        private string _actionId;
        private string _listeningGroup;

        /// <summary>Arguments: action id, binding group.</summary>
        public event Action<string, string> RebindRequested;

        public override Selectable Focusable => keyboardButton;
        public override Selectable[] Focusables => new Selectable[] { keyboardButton, gamepadButton };

        public void Configure(ILocalizationService localization, IBindingService bindings, ActionDefinition action)
        {
            _bindings = bindings;
            _actionId = action.Id;
            keyboardButton.Clicked += () => RebindRequested?.Invoke(_actionId, ActionCatalog.KeyboardGroup);
            gamepadButton.Clicked += () => RebindRequested?.Invoke(_actionId, ActionCatalog.GamepadGroup);
            // Digital steering keys have no gamepad pair: the stick axis is fixed.
            gamepadButton.gameObject.SetActive(action.Gamepad.Length > 0);
            Bind(localization, action.LabelKey);
            Refresh();
        }

        public void SetListening(string group)
        {
            _listeningGroup = group;
            Refresh();
        }

        public void Refresh()
        {
            keyboardButton.Label.text = Name(ActionCatalog.KeyboardGroup);
            gamepadButton.Label.text = Name(ActionCatalog.GamepadGroup);
        }

        private string Name(string group)
        {
            if (_listeningGroup == group)
            {
                return Localization.Get("controls.press_control");
            }

            string name = _bindings.GetDisplayName(_actionId, group);
            return string.IsNullOrEmpty(name) ? Localization.Get("controls.unbound") : name;
        }
    }
}
