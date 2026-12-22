using System;
using System.Collections.Generic;
using Redline.Contracts;

namespace Redline.Localization
{
    public sealed class LocalizationService : ILocalizationService
    {
        private readonly Dictionary<string, LocalizationTable> _tables = new Dictionary<string, LocalizationTable>();
        private readonly List<string> _languages = new List<string>();
        private readonly HashSet<string> _reported = new HashSet<string>();
        private readonly LocalizationTable _fallback;
        private readonly ILog _log;
        private LocalizationTable _current;

        /// <param name="tables">The first table is the fallback for missing keys.</param>
        public LocalizationService(IReadOnlyList<LocalizationTable> tables, ILog log)
        {
            if (tables == null || tables.Count == 0)
            {
                throw new ArgumentException("At least one language is required.", nameof(tables));
            }

            _log = log ?? throw new ArgumentNullException(nameof(log));
            foreach (LocalizationTable table in tables)
            {
                _tables.Add(table.Language, table);
                _languages.Add(table.Language);
            }

            _fallback = tables[0];
            _current = _fallback;
        }

        public string Language => _current.Language;
        public IReadOnlyList<string> Languages => _languages;
        public event Action? LanguageChanged;

        public bool SetLanguage(string language)
        {
            if (language == null || !_tables.TryGetValue(language, out LocalizationTable? table))
            {
                return false;
            }

            if (!ReferenceEquals(table, _current))
            {
                _current = table;
                LanguageChanged?.Invoke();
            }

            return true;
        }

        public string Get(string key)
        {
            if (_current.TryGet(key, out string text))
            {
                return text;
            }

            if (_reported.Add(_current.Language + ":" + key))
            {
                _log.Warning("Missing localization key '" + key + "' for language '" + _current.Language + "'.");
            }

            return _fallback.TryGet(key, out text) ? text : "#" + key;
        }

        public string Format(string key, params object[] args)
        {
            string pattern = Get(key);
            try
            {
                return string.Format(System.Globalization.CultureInfo.InvariantCulture, pattern, args);
            }
            catch (FormatException exception)
            {
                _log.Error("Bad format in localization key '" + key + "'.", exception);
                return pattern;
            }
        }
    }
}
