using Redline.Input.Model;
using UnityEngine;
using UnityEngine.InputSystem;

namespace Redline.Input
{
    /// <summary>Builds the runtime input asset from <see cref="ActionCatalog"/>.</summary>
    public static class InputAssetFactory
    {
        public static InputActionAsset Create()
        {
            InputActionAsset asset = ScriptableObject.CreateInstance<InputActionAsset>();
            asset.name = "REDLINE Controls";
            asset.hideFlags = HideFlags.DontSave;
            asset.AddActionMap(ActionMaps.Gameplay);
            asset.AddActionMap(ActionMaps.UI);
            asset.AddActionMap(ActionMaps.Global);

            foreach (ActionDefinition definition in ActionCatalog.Actions)
            {
                InputActionMap map = asset.FindActionMap(definition.Map, true);
                InputAction action = map.AddAction(definition.Id, TypeOf(definition.Kind),
                    expectedControlLayout: LayoutOf(definition.Kind));
                if (definition.Keyboard.Length > 0)
                {
                    action.AddBinding(definition.Keyboard, groups: ActionCatalog.KeyboardGroup);
                }

                if (definition.Gamepad.Length > 0)
                {
                    action.AddBinding(definition.Gamepad, groups: ActionCatalog.GamepadGroup);
                }
            }

            InputActionMap ui = asset.FindActionMap(ActionMaps.UI, true);
            InputAction navigate = ui.FindAction(ActionIds.Navigate, true);
            navigate.AddBinding("<Gamepad>/dpad", groups: ActionCatalog.GamepadGroup);
            AddDirections(navigate, "upArrow", "downArrow", "leftArrow", "rightArrow");
            AddDirections(navigate, "w", "s", "a", "d");
            ui.FindAction(ActionIds.Submit, true).AddBinding("<Keyboard>/numpadEnter", groups: ActionCatalog.KeyboardGroup);

            asset.AddControlScheme(ActionCatalog.KeyboardGroup)
                .WithRequiredDevice("<Keyboard>").WithOptionalDevice("<Mouse>");
            asset.AddControlScheme(ActionCatalog.GamepadGroup).WithRequiredDevice("<Gamepad>");
            asset.AddControlScheme(ActionCatalog.WheelGroup).WithRequiredDevice("<Joystick>");
            return asset;
        }

        private static void AddDirections(InputAction action, string up, string down, string left, string right) =>
            action.AddCompositeBinding("2DVector")
                .With("Up", "<Keyboard>/" + up, ActionCatalog.KeyboardGroup)
                .With("Down", "<Keyboard>/" + down, ActionCatalog.KeyboardGroup)
                .With("Left", "<Keyboard>/" + left, ActionCatalog.KeyboardGroup)
                .With("Right", "<Keyboard>/" + right, ActionCatalog.KeyboardGroup);

        private static InputActionType TypeOf(ActionKind kind)
        {
            switch (kind)
            {
                case ActionKind.Button:
                    return InputActionType.Button;
                case ActionKind.PassThroughButton:
                case ActionKind.PassThroughVector2:
                    return InputActionType.PassThrough;
                default:
                    return InputActionType.Value;
            }
        }

        private static string LayoutOf(ActionKind kind)
        {
            switch (kind)
            {
                case ActionKind.Axis:
                    return "Axis";
                case ActionKind.Vector2:
                case ActionKind.PassThroughVector2:
                    return "Vector2";
                default:
                    return "Button";
            }
        }
    }
}
