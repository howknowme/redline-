using System;
using System.Collections.Generic;
using Newtonsoft.Json;

namespace Redline.Localization
{
    /// <summary>Flat key to text map of one language.</summary>
    public sealed class LocalizationTable
    {
        private readonly Dictionary<string, string> _entries;

        public LocalizationTable(string language, Dictionary<string, string> entries)
        {
            Language = language ?? throw new ArgumentNullException(nameof(language));
            _entries = entries ?? throw new ArgumentNullException(nameof(entries));
        }

        public string Language { get; }
        public IReadOnlyDictionary<string, string> Entries => _entries;

        /// <exception cref="FormatException">The JSON is not a flat string dictionary.</exception>
        public static LocalizationTable Parse(string language, string json)
        {
            try
            {
                Dictionary<string, string>? entries = JsonConvert.DeserializeObject<Dictionary<string, string>>(json);
                return new LocalizationTable(language, entries ?? throw new FormatException("Empty table: " + language));
            }
            catch (JsonException exception)
            {
                throw new FormatException("Invalid localization table: " + language, exception);
            }
        }

        public bool TryGet(string key, out string text)
        {
            if (_entries.TryGetValue(key, out string? found))
            {
                text = found;
                return true;
            }

            text = string.Empty;
            return false;
        }
    }
}
