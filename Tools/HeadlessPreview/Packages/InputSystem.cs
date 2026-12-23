// Headless stand-in for the parts of the Input System used by the project. Not Unity code.
// It keeps maps, actions and bindings. The only device that can be read is a virtual one made by the program.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using UnityEngine.EventSystems;

namespace UnityEngine.InputSystem.Utilities
{
    public readonly struct ReadOnlyArray<T> : IReadOnlyList<T>
    {
        private readonly IReadOnlyList<T> _items;

        public ReadOnlyArray(IReadOnlyList<T> items) => _items = items;

        public int Count => _items?.Count ?? 0;
        public T this[int index] => _items[index];
        public IEnumerator<T> GetEnumerator() => (_items ?? Array.Empty<T>()).GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }
}

namespace UnityEngine.InputSystem.Controls
{
    public class AxisControl : InputControl<float> { }

    public class ButtonControl : AxisControl
    {
        public bool isPressed => Value >= 0.5f;
        public bool wasPressedThisFrame => isPressed && ChangedAt == Time.frameCount;
    }
}

namespace UnityEngine.InputSystem.UI
{
    public class InputSystemUIInputModule : BaseInputModule
    {
        public InputActionAsset actionsAsset { get; set; }
        public InputActionReference point { get; set; }
        public InputActionReference leftClick { get; set; }
        public InputActionReference scrollWheel { get; set; }
        public InputActionReference move { get; set; }
        public InputActionReference submit { get; set; }
        public InputActionReference cancel { get; set; }
        public bool deselectOnBackgroundClick { get; set; } = true;
        public void UnassignActions() { }
        public override void Process() { }
    }
}

namespace UnityEngine.InputSystem
{
    using UnityEngine.InputSystem.Utilities;

    public enum InputActionType { Value, Button, PassThrough }

    public enum InputDeviceChange { Added, Removed, Disconnected, Reconnected, Enabled, Disabled }

    public abstract class InputControl
    {
        internal string LocalPath = string.Empty;
        internal InputDevice Owner;

        public InputDevice device => Owner;
        public virtual string path => Owner.path + "/" + LocalPath;
        public bool noisy => false;
        public bool synthetic => false;
        public string displayName => LocalPath;
    }

    public abstract class InputControl<TValue> : InputControl where TValue : struct
    {
        internal TValue Value;
        internal int ChangedAt = -1;

        public TValue ReadValue() => Value;
        public TValue ReadUnprocessedValue() => Value;

        /// <summary>Reported to the game in the next frame.</summary>
        public void Set(TValue value)
        {
            Value = value;
            ChangedAt = Time.frameCount + 1;
            Owner.UpdatedAt = Time.frameCount + 1;
        }
    }

    public struct InputDeviceDescription
    {
        public string product { get; set; }
    }

    public class InputDevice : InputControl
    {
        internal int UpdatedAt = -1;
        internal readonly List<InputControl> Controls = new List<InputControl>();

        public override string path => "/" + LocalPath;
        public InputDeviceDescription description { get; set; }
        public bool wasUpdatedThisFrame => UpdatedAt == Time.frameCount;
        public ReadOnlyArray<InputControl> allControls => new ReadOnlyArray<InputControl>(Controls);

        public T Add<T>(string localPath) where T : InputControl, new()
        {
            var control = new T { LocalPath = localPath, Owner = this };
            Controls.Add(control);
            return control;
        }
    }

    public class Keyboard : InputDevice { }

    public class Pointer : InputDevice { }

    public class Gamepad : InputDevice { }

    public static class InputSystem
    {
        public static event Action<InputDevice, InputDeviceChange> onDeviceChange;
        internal static readonly List<InputDevice> Connected = new List<InputDevice>();
        public static ReadOnlyArray<InputDevice> devices => new ReadOnlyArray<InputDevice>(Connected);
        public static void RaiseDeviceChange(InputDevice device, InputDeviceChange change) => onDeviceChange?.Invoke(device, change);
    }

    public struct InputBinding
    {
        public string path { get; set; }
        public string overridePath { get; set; }
        public string groups { get; set; }
        public string action { get; set; }
        public string name { get; set; }
        public bool isComposite { get; set; }
        public bool isPartOfComposite { get; set; }
        public string effectivePath => overridePath ?? path;
    }

    public sealed class InputAction
    {
        public struct CallbackContext
        {
            public InputControl control => null;
            public TValue ReadValue<TValue>() where TValue : struct => default;
        }

        internal readonly List<InputBinding> Bindings = new List<InputBinding>();

        internal InputAction(string name, InputActionType type)
        {
            this.name = name;
            this.type = type;
        }

        public string name { get; }
        public InputActionType type { get; }
        public bool enabled { get; internal set; }
        public ReadOnlyArray<InputBinding> bindings => new ReadOnlyArray<InputBinding>(Bindings);
        public ReadOnlyArray<InputControl> controls => default;
        public event Action<CallbackContext> performed;
        public event Action<CallbackContext> started;
        public event Action<CallbackContext> canceled;
        public TValue ReadValue<TValue>() where TValue : struct => default;
        public bool IsPressed() => false;
        public bool WasPressedThisFrame() => false;

        /// <summary>Lets the headless run press a button.</summary>
        public void Perform()
        {
            started?.Invoke(default);
            performed?.Invoke(default);
            canceled?.Invoke(default);
        }
    }

    public sealed class InputActionMap
    {
        internal readonly List<InputAction> Actions = new List<InputAction>();

        public InputActionMap(string name) => this.name = name;

        public string name { get; }
        public bool enabled { get; private set; }
        public ReadOnlyArray<InputAction> actions => new ReadOnlyArray<InputAction>(Actions);

        public InputAction FindAction(string actionNameOrId, bool throwIfNotFound = false) =>
            Actions.FirstOrDefault(a => a.name == actionNameOrId)
            ?? (throwIfNotFound ? throw new ArgumentException("No action " + actionNameOrId + " in " + name) : (InputAction)null);

        public void Enable() => Set(true);
        public void Disable() => Set(false);

        private void Set(bool value)
        {
            enabled = value;
            foreach (InputAction action in Actions)
            {
                action.enabled = value;
            }
        }
    }

    public struct InputControlScheme { }

    public class InputActionAsset : ScriptableObject
    {
        internal readonly List<InputActionMap> Maps = new List<InputActionMap>();

        public ReadOnlyArray<InputActionMap> actionMaps => new ReadOnlyArray<InputActionMap>(Maps);

        public InputActionMap FindActionMap(string nameOrId, bool throwIfNotFound = false) =>
            Maps.FirstOrDefault(m => m.name == nameOrId)
            ?? (throwIfNotFound ? throw new ArgumentException("No map " + nameOrId) : (InputActionMap)null);

        public void Enable() => Maps.ForEach(m => m.Enable());
        public void Disable() => Maps.ForEach(m => m.Disable());
    }

    public class InputActionReference : ScriptableObject
    {
        public InputAction action { get; private set; }

        public static InputActionReference Create(InputAction action)
        {
            InputActionReference reference = CreateInstance<InputActionReference>();
            reference.action = action;
            return reference;
        }
    }

    public static class InputActionSetupExtensions
    {
        public readonly struct BindingSyntax { }

        public readonly struct CompositeSyntax
        {
            private readonly InputAction _action;

            internal CompositeSyntax(InputAction action) => _action = action;

            public CompositeSyntax With(string name, string binding, string groups = null, string processors = null)
            {
                _action.Bindings.Add(new InputBinding { name = name, path = binding, groups = groups, isPartOfComposite = true });
                return this;
            }
        }

        public struct ControlSchemeSyntax
        {
            public ControlSchemeSyntax WithRequiredDevice(string controlPath) => this;
            public ControlSchemeSyntax WithOptionalDevice(string controlPath) => this;
        }

        public static InputActionMap AddActionMap(this InputActionAsset asset, string name)
        {
            var map = new InputActionMap(name);
            asset.Maps.Add(map);
            return map;
        }

        public static InputAction AddAction(this InputActionMap map, string name, InputActionType type = default,
            string binding = null, string interactions = null, string processors = null, string groups = null,
            string expectedControlLayout = null)
        {
            if (map.FindAction(name) != null)
            {
                throw new InvalidOperationException("Duplicate action " + name);
            }

            var action = new InputAction(name, type);
            map.Actions.Add(action);
            return action;
        }

        public static BindingSyntax AddBinding(this InputAction action, string path, string interactions = null,
            string processors = null, string groups = null)
        {
            action.Bindings.Add(new InputBinding { path = path, groups = groups, action = action.name });
            return default;
        }

        public static CompositeSyntax AddCompositeBinding(this InputAction action, string composite,
            string interactions = null, string processors = null)
        {
            action.Bindings.Add(new InputBinding { path = composite, isComposite = true });
            return new CompositeSyntax(action);
        }

        public static ControlSchemeSyntax AddControlScheme(this InputActionAsset asset, string name) => default;
    }

    public static class InputControlPath
    {
        [Flags]
        public enum HumanReadableStringOptions { None = 0, OmitDevice = 2, UseShortNames = 4 }

        /// <summary>Approximation: the real method uses display names of the control layouts.</summary>
        public static string ToHumanReadableString(string path,
            HumanReadableStringOptions options = HumanReadableStringOptions.None, InputControl control = null)
        {
            string result = path.Substring(path.IndexOf('/') + 1);
            return result.Length == 1 ? result.ToUpperInvariant() : char.ToUpperInvariant(result[0]) + result.Substring(1);
        }
    }

    public static class InputActionRebindingExtensions
    {
        public sealed class RebindingOperation : IDisposable
        {
            private Action<RebindingOperation> _cancel;
            private Action<RebindingOperation, string> _apply;

            public static RebindingOperation Current { get; private set; }

            public RebindingOperation WithCancelingThrough(string binding) => this;
            public RebindingOperation WithControlsExcluding(string path) => this;
            public RebindingOperation WithControlsHavingToMatchPath(string path) => this;
            public RebindingOperation OnMatchWaitForAnother(float seconds) => this;

            public RebindingOperation OnApplyBinding(Action<RebindingOperation, string> callback)
            {
                _apply = callback;
                return this;
            }

            public RebindingOperation OnCancel(Action<RebindingOperation> callback)
            {
                _cancel = callback;
                return this;
            }

            public RebindingOperation Start()
            {
                Current = this;
                return this;
            }

            public void Cancel() => _cancel?.Invoke(this);
            public void Match(string path) => _apply?.Invoke(this, path);
            public void Dispose() => Current = null;
        }

        public static RebindingOperation PerformInteractiveRebinding(this InputAction action, int bindingIndex = -1) =>
            new RebindingOperation();

        public static void ApplyBindingOverride(this InputAction action, int bindingIndex, string path)
        {
            InputBinding binding = action.Bindings[bindingIndex];
            binding.overridePath = path;
            action.Bindings[bindingIndex] = binding;
        }
    }
}
