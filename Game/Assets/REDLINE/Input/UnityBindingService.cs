using System;
using System.Collections.Generic;
using Redline.Input.Model;
using UnityEngine.InputSystem;

namespace Redline.Input
{
    /// <summary>Interactive rebinding with conflict detection on top of the Input System.</summary>
    public sealed class UnityBindingService : IBindingService, IDisposable
    {
        private readonly InputActionMap _gameplay;
        private readonly InputActionMap _global;
        private readonly UnityInputProvider _provider;
        private InputActionRebindingExtensions.RebindingOperation _operation;

        public UnityBindingService(InputActionAsset asset, UnityInputProvider provider)
        {
            _provider = provider ?? throw new ArgumentNullException(nameof(provider));
            _gameplay = asset.FindActionMap(ActionMaps.Gameplay, true);
            _global = asset.FindActionMap(ActionMaps.Global, true);
        }

        public event Action BindingsChanged;

        public bool IsListening => _operation != null;

        public string GetDisplayName(string actionId, string group)
        {
            string path = GetPath(actionId, group);
            return path.Length == 0
                ? string.Empty
                // The readable path does not depend on the keyboard layout: W stays W with a Russian layout.
                : InputControlPath.ToHumanReadableString(path, InputControlPath.HumanReadableStringOptions.OmitDevice);
        }

        public void StartRebind(string actionId, string group, Action<RebindResult> completed)
        {
            if (completed == null)
            {
                throw new ArgumentNullException(nameof(completed));
            }

            CancelRebind();
            InputAction action = _gameplay.FindAction(actionId, true);
            int index = BindingIndex(action, group);
            if (index < 0)
            {
                throw new ArgumentException("Action " + actionId + " has no binding in group " + group + ".", nameof(group));
            }

            _provider.SetSuspended(true);
            _operation = action.PerformInteractiveRebinding(index)
                .WithCancelingThrough("<Keyboard>/escape")
                .WithControlsExcluding("<Mouse>/position")
                .WithControlsExcluding("<Mouse>/delta")
                .WithControlsExcluding("<Mouse>/scroll")
                .WithControlsExcluding("<Keyboard>/anyKey")
                .OnMatchWaitForAnother(0.1f)
                .OnApplyBinding((operation, path) => Finish(actionId, group, path, completed))
                .OnCancel(operation =>
                {
                    Close();
                    completed(new RebindResult(RebindOutcome.Cancelled, actionId, string.Empty, string.Empty));
                });
            if (group == ActionCatalog.GamepadGroup)
            {
                _operation.WithControlsHavingToMatchPath("<Gamepad>");
            }
            else
            {
                _operation.WithControlsHavingToMatchPath("<Keyboard>").WithControlsHavingToMatchPath("<Mouse>");
            }

            _operation.Start();
        }

        public void CancelRebind() => _operation?.Cancel();

        public void ResolveConflict(in RebindResult conflict, string group)
        {
            string previousPath = GetPath(conflict.ActionId, group);
            SetPath(conflict.ActionId, group, conflict.NewPath);
            SetPath(conflict.ConflictActionId, group, previousPath);
            BindingsChanged?.Invoke();
        }

        public string ExportOverrides()
        {
            var map = new BindingOverrideMap();
            foreach (ActionDefinition definition in ActionCatalog.Actions)
            {
                if (definition.Rebindable)
                {
                    Collect(map, definition, ActionCatalog.KeyboardGroup, definition.Keyboard);
                    Collect(map, definition, ActionCatalog.GamepadGroup, definition.Gamepad);
                }
            }

            return map.Serialize();
        }

        public void ImportOverrides(string text)
        {
            BindingOverrideMap map = BindingOverrideMap.Parse(text);
            foreach (ActionDefinition definition in ActionCatalog.Actions)
            {
                if (definition.Rebindable)
                {
                    Restore(map, definition.Id, ActionCatalog.KeyboardGroup, definition.Keyboard);
                    Restore(map, definition.Id, ActionCatalog.GamepadGroup, definition.Gamepad);
                }
            }

            BindingsChanged?.Invoke();
        }

        public void Dispose()
        {
            _operation?.Dispose();
            _operation = null;
        }

        private void Finish(string actionId, string group, string path, Action<RebindResult> completed)
        {
            Close();
            if (BindingConflicts.TryFind(CurrentBindings(), ActionMaps.Gameplay, actionId, path, out BindingEntry conflict))
            {
                // A global key cannot be exchanged, so such a choice is treated as cancelled.
                bool canExchange = conflict.Map == ActionMaps.Gameplay && conflict.Group == group;
                completed(new RebindResult(canExchange ? RebindOutcome.Conflict : RebindOutcome.Cancelled, actionId,
                    conflict.ActionId, path));
                return;
            }

            SetPath(actionId, group, path);
            BindingsChanged?.Invoke();
            completed(new RebindResult(RebindOutcome.Completed, actionId, string.Empty, path));
        }

        private void Close()
        {
            InputActionRebindingExtensions.RebindingOperation operation = _operation;
            _operation = null;
            operation?.Dispose();
            _provider.SetSuspended(false);
        }

        private IEnumerable<BindingEntry> CurrentBindings()
        {
            foreach (InputActionMap map in new[] { _gameplay, _global })
            {
                foreach (InputAction action in map.actions)
                {
                    foreach (InputBinding binding in action.bindings)
                    {
                        yield return new BindingEntry(map.name, action.name, binding.groups, binding.effectivePath);
                    }
                }
            }
        }

        private void Collect(BindingOverrideMap map, ActionDefinition definition, string group, string defaultPath)
        {
            string path = GetPath(definition.Id, group);
            if (defaultPath.Length > 0 && path != defaultPath)
            {
                map.Set(definition.Id, group, path);
            }
        }

        private void Restore(BindingOverrideMap map, string actionId, string group, string defaultPath)
        {
            if (defaultPath.Length > 0)
            {
                SetPath(actionId, group, map.TryGet(actionId, group, out string path) ? path : defaultPath);
            }
        }

        private string GetPath(string actionId, string group)
        {
            InputAction action = _gameplay.FindAction(actionId, true);
            int index = BindingIndex(action, group);
            return index < 0 ? string.Empty : action.bindings[index].effectivePath ?? string.Empty;
        }

        private void SetPath(string actionId, string group, string path)
        {
            InputAction action = _gameplay.FindAction(actionId, true);
            int index = BindingIndex(action, group);
            if (index >= 0)
            {
                action.ApplyBindingOverride(index, path);
            }
        }

        private static int BindingIndex(InputAction action, string group)
        {
            for (int i = 0; i < action.bindings.Count; i++)
            {
                if (action.bindings[i].groups == group)
                {
                    return i;
                }
            }

            return -1;
        }
    }
}
