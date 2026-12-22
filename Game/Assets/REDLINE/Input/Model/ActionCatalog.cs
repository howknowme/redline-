using System.Collections.Generic;

namespace Redline.Input.Model
{
    public static class ActionMaps
    {
        public const string Gameplay = "Gameplay";
        public const string UI = "UI";
        public const string Global = "Global";
    }

    public static class ActionIds
    {
        public const string Throttle = "Throttle";
        public const string Brake = "Brake";
        public const string SteerLeft = "SteerLeft";
        public const string SteerRight = "SteerRight";
        public const string SteerAxis = "SteerAxis";
        public const string Handbrake = "Handbrake";
        public const string Clutch = "Clutch";
        public const string ShiftDown = "ShiftDown";
        public const string ShiftUp = "ShiftUp";
        public const string Camera = "Camera";
        public const string Recover = "Recover";
        public const string Headlights = "Headlights";
        public const string ToggleHud = "ToggleHud";
        public const string PhotoMode = "PhotoMode";
        public const string Pause = "Pause";
        public const string Telemetry = "Telemetry";
        public const string Look = "Look";

        public const string Navigate = "Navigate";
        public const string Submit = "Submit";
        public const string Cancel = "Cancel";
        public const string Point = "Point";
        public const string Click = "Click";
        public const string Scroll = "Scroll";
        public const string PreviousTab = "PreviousTab";
        public const string NextTab = "NextTab";
    }

    public enum ActionKind { Button, Axis, Vector2, PassThroughButton, PassThroughVector2 }

    public sealed class ActionDefinition
    {
        internal ActionDefinition(string map, string id, ActionKind kind, string keyboard, string gamepad, bool rebindable)
        {
            Map = map;
            Id = id;
            Kind = kind;
            Keyboard = keyboard;
            Gamepad = gamepad;
            Rebindable = rebindable;
        }

        public string Map { get; }
        public string Id { get; }
        public string LabelKey => "action." + Id;
        public ActionKind Kind { get; }
        /// <summary>Default keyboard or mouse control path. Empty when there is none.</summary>
        public string Keyboard { get; }
        public string Gamepad { get; }
        public bool Rebindable { get; }
    }

    /// <summary>Single source for action maps, default bindings and the rebinding screen.</summary>
    public static class ActionCatalog
    {
        public const string KeyboardGroup = "KeyboardMouse";
        public const string GamepadGroup = "Gamepad";
        /// <summary>Reserved for steering wheels; bindings are added once a device is available for testing.</summary>
        public const string WheelGroup = "Wheel";

        public static readonly IReadOnlyList<ActionDefinition> Actions = new[]
        {
            Drive(ActionIds.Throttle, ActionKind.Axis, "<Keyboard>/w", "<Gamepad>/rightTrigger"),
            Drive(ActionIds.Brake, ActionKind.Axis, "<Keyboard>/s", "<Gamepad>/leftTrigger"),
            Drive(ActionIds.SteerLeft, ActionKind.Axis, "<Keyboard>/a", string.Empty),
            Drive(ActionIds.SteerRight, ActionKind.Axis, "<Keyboard>/d", string.Empty),
            new ActionDefinition(ActionMaps.Gameplay, ActionIds.SteerAxis, ActionKind.Axis, string.Empty, "<Gamepad>/leftStick/x", false),
            Drive(ActionIds.Handbrake, ActionKind.Button, "<Keyboard>/space", "<Gamepad>/buttonSouth"),
            Drive(ActionIds.Clutch, ActionKind.Axis, "<Keyboard>/leftShift", "<Gamepad>/buttonEast"),
            Drive(ActionIds.ShiftDown, ActionKind.Button, "<Keyboard>/q", "<Gamepad>/leftShoulder"),
            Drive(ActionIds.ShiftUp, ActionKind.Button, "<Keyboard>/e", "<Gamepad>/rightShoulder"),
            Drive(ActionIds.Camera, ActionKind.Button, "<Keyboard>/c", "<Gamepad>/buttonNorth"),
            Drive(ActionIds.Recover, ActionKind.Button, "<Keyboard>/r", "<Gamepad>/select"),
            Drive(ActionIds.Headlights, ActionKind.Button, "<Keyboard>/f", "<Gamepad>/dpad/up"),
            Drive(ActionIds.ToggleHud, ActionKind.Button, "<Keyboard>/h", "<Gamepad>/dpad/down"),
            Drive(ActionIds.PhotoMode, ActionKind.Button, "<Keyboard>/p", "<Gamepad>/dpad/right"),
            Drive(ActionIds.Pause, ActionKind.Button, "<Keyboard>/escape", "<Gamepad>/start"),
            new ActionDefinition(ActionMaps.Global, ActionIds.Telemetry, ActionKind.Button, "<Keyboard>/f3", string.Empty, false),
            new ActionDefinition(ActionMaps.Global, ActionIds.Look, ActionKind.Vector2, string.Empty, "<Gamepad>/rightStick", false),

            Menu(ActionIds.Navigate, ActionKind.PassThroughVector2, string.Empty, "<Gamepad>/leftStick"),
            Menu(ActionIds.Submit, ActionKind.Button, "<Keyboard>/enter", "<Gamepad>/buttonSouth"),
            Menu(ActionIds.Cancel, ActionKind.Button, "<Keyboard>/escape", "<Gamepad>/buttonEast"),
            Menu(ActionIds.Point, ActionKind.PassThroughVector2, "<Mouse>/position", string.Empty),
            Menu(ActionIds.Click, ActionKind.PassThroughButton, "<Mouse>/leftButton", string.Empty),
            Menu(ActionIds.Scroll, ActionKind.PassThroughVector2, "<Mouse>/scroll", string.Empty),
            Menu(ActionIds.PreviousTab, ActionKind.Button, "<Keyboard>/q", "<Gamepad>/leftShoulder"),
            Menu(ActionIds.NextTab, ActionKind.Button, "<Keyboard>/e", "<Gamepad>/rightShoulder"),
        };

        private static ActionDefinition Drive(string id, ActionKind kind, string keyboard, string gamepad) =>
            new ActionDefinition(ActionMaps.Gameplay, id, kind, keyboard, gamepad, true);

        private static ActionDefinition Menu(string id, ActionKind kind, string keyboard, string gamepad) =>
            new ActionDefinition(ActionMaps.UI, id, kind, keyboard, gamepad, false);
    }
}
