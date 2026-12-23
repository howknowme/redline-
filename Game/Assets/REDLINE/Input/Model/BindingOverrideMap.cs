using System;
using System.Collections.Generic;
using System.Text;

namespace Redline.Input.Model
{
    /// <summary>
    /// Player binding changes as "Action|Group=path;..." text. Keyed by stable action ids, because the
    /// Input System's own override format depends on generated binding GUIDs.
    /// </summary>
    public sealed class BindingOverrideMap
    {
        private readonly SortedDictionary<string, string> _paths = new SortedDictionary<string, string>(StringComparer.Ordinal);

        public int Count => _paths.Count;

        public void Set(string actionId, string group, string path) => _paths[Key(actionId, group)] = path;

        public void Remove(string actionId, string group) => _paths.Remove(Key(actionId, group));

        public bool TryGet(string actionId, string group, out string path)
        {
            bool found = _paths.TryGetValue(Key(actionId, group), out string? value);
            path = value ?? string.Empty;
            return found;
        }

        public string Serialize()
        {
            var builder = new StringBuilder();
            foreach (KeyValuePair<string, string> pair in _paths)
            {
                if (builder.Length > 0)
                {
                    builder.Append(';');
                }

                builder.Append(pair.Key).Append('=').Append(pair.Value);
            }

            return builder.ToString();
        }

        /// <summary>Ignores unknown actions and malformed parts, so a damaged save cannot break the controls.</summary>
        public static BindingOverrideMap Parse(string text)
        {
            var map = new BindingOverrideMap();
            foreach (string part in (text ?? string.Empty).Split(';'))
            {
                int equals = part.IndexOf('=');
                int separator = part.IndexOf('|');
                if (separator <= 0 || equals <= separator + 1)
                {
                    continue;
                }

                string action = part.Substring(0, separator);
                string group = part.Substring(separator + 1, equals - separator - 1);
                string path = part.Substring(equals + 1);
                bool validPath = path.Length > 3 && path[0] == '<' && path.IndexOf(">/", StringComparison.Ordinal) > 1;
                if (validPath && IsRebindable(action) && (group == ActionCatalog.KeyboardGroup || group == ActionCatalog.GamepadGroup))
                {
                    map.Set(action, group, path);
                }
            }

            return map;
        }

        private static bool IsRebindable(string actionId)
        {
            foreach (ActionDefinition action in ActionCatalog.Actions)
            {
                if (action.Id == actionId)
                {
                    return action.Rebindable;
                }
            }

            return false;
        }

        private static string Key(string actionId, string group) => actionId + "|" + group;
    }
}
