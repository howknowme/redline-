using System;
using System.Collections.Generic;

namespace Redline.Input.Model
{
    public readonly struct BindingEntry
    {
        public BindingEntry(string map, string actionId, string group, string path)
        {
            Map = map;
            ActionId = actionId;
            Group = group;
            Path = path;
        }

        public string Map { get; }
        public string ActionId { get; }
        public string Group { get; }
        public string Path { get; }
    }

    public static class BindingConflicts
    {
        /// <summary>Finds another action in a simultaneously active map that already uses the path.</summary>
        public static bool TryFind(IEnumerable<BindingEntry> bindings, string map, string actionId, string path,
            out BindingEntry conflict)
        {
            foreach (BindingEntry entry in bindings)
            {
                bool sameTime = entry.Map == map || entry.Map == ActionMaps.Global || map == ActionMaps.Global;
                if (sameTime && entry.ActionId != actionId && Same(entry.Path, path))
                {
                    conflict = entry;
                    return true;
                }
            }

            conflict = default;
            return false;
        }

        public static IEnumerable<BindingEntry> Defaults()
        {
            foreach (ActionDefinition action in ActionCatalog.Actions)
            {
                if (action.Keyboard.Length > 0)
                {
                    yield return new BindingEntry(action.Map, action.Id, ActionCatalog.KeyboardGroup, action.Keyboard);
                }

                if (action.Gamepad.Length > 0)
                {
                    yield return new BindingEntry(action.Map, action.Id, ActionCatalog.GamepadGroup, action.Gamepad);
                }
            }
        }

        private static bool Same(string a, string b) =>
            a.Length > 0 && string.Equals(a, b, StringComparison.OrdinalIgnoreCase);
    }
}
