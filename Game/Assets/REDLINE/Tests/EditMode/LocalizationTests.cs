using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using NUnit.Framework;
using Redline.Data;
using Redline.Garage;
using Redline.Input.Model;
using Redline.Localization;
using Redline.Settings;

namespace Redline.Tests
{
    public sealed class LocalizationTests
    {
        private RecordingLog _log;
        private LocalizationTable _ru;
        private LocalizationTable _en;
        private LocalizationService _service;

        [SetUp]
        public void SetUp()
        {
            _log = new RecordingLog();
            _ru = LocalizationTable.Parse("ru", ProjectFiles.Read("Localization", "Tables", "ru.json"));
            _en = LocalizationTable.Parse("en", ProjectFiles.Read("Localization", "Tables", "en.json"));
            _service = new LocalizationService(new[] { _ru, _en }, _log);
        }

        [Test]
        public void TablesHaveTheSameKeysWithoutEmptyText()
        {
            Assert.That(_en.Entries.Keys, Is.EquivalentTo(_ru.Entries.Keys));
            foreach (LocalizationTable table in new[] { _ru, _en })
            {
                foreach (KeyValuePair<string, string> pair in table.Entries)
                {
                    Assert.That(pair.Value.Trim(), Is.Not.Empty, table.Language + "/" + pair.Key);
                }
            }
        }

        [Test]
        public void PlaceholdersMatchBetweenLanguages()
        {
            foreach (string key in _ru.Entries.Keys)
            {
                Assert.That(Placeholders(_en.Entries[key]), Is.EqualTo(Placeholders(_ru.Entries[key])), key);
            }
        }

        [Test]
        public void EnglishTableHasNoCyrillic()
        {
            foreach (KeyValuePair<string, string> pair in _en.Entries)
            {
                Assert.That(Regex.IsMatch(pair.Value, "[А-Яа-яЁё]"), Is.False, pair.Key);
            }
        }

        [Test]
        public void EveryCatalogEntryIsTranslated()
        {
            var keys = new List<string>();
            foreach (SettingDescriptor item in new SettingsCatalog(SettingsCatalog.SupportedResolutions).Items)
            {
                keys.Add(item.LabelKey);
                keys.AddRange(item.Options.Where(o => o.IsKey).Select(o => o.Text));
            }

            keys.AddRange(TuningCatalog.Parameters.Select(p => p.LabelKey));
            keys.AddRange(TuningCatalog.Parameters.Where(p => p.UnitKey.Length > 0).Select(p => p.UnitKey));
            keys.AddRange(TuningCatalog.BodyPaints.Concat(TuningCatalog.WheelPaints).Select(p => p.LabelKey));
            keys.AddRange(TuningCatalog.Liveries.Select(l => "livery." + l));
            keys.AddRange(TuningCatalog.BuiltInPresets.Select(p => "preset." + p));
            keys.AddRange(ActionCatalog.Actions.Select(a => a.LabelKey));
            foreach (string key in keys)
            {
                Assert.That(_ru.Entries.ContainsKey(key), Is.True, key);
            }
        }

        [Test]
        public void EveryKeyUsedInCodeExists()
        {
            string prefixes = string.Join("|", _ru.Entries.Keys.Select(k => k.Split('.')[0]).Distinct());
            var pattern = new Regex("\"((?:" + prefixes + ")\\.[A-Za-z0-9_.]*[A-Za-z0-9_])\"");
            int found = 0;
            foreach (string folder in new[] { "UI", "App", "Localization", "Editor" })
            {
                foreach (string file in Directory.GetFiles(Path.Combine(ProjectFiles.Root(), folder), "*.cs", SearchOption.AllDirectories))
                {
                    foreach (Match match in pattern.Matches(File.ReadAllText(file)))
                    {
                        found++;
                        Assert.That(_ru.Entries.ContainsKey(match.Groups[1].Value), Is.True,
                            Path.GetFileName(file) + ": " + match.Groups[1].Value);
                    }
                }
            }

            Assert.That(found, Is.GreaterThan(40));
        }

        [Test]
        public void NoCyrillicTextInCode()
        {
            foreach (string file in Directory.GetFiles(ProjectFiles.Root(), "*.cs", SearchOption.AllDirectories))
            {
                bool allowed = file.Contains("Tests") || file.EndsWith("SettingsCatalog.cs", StringComparison.Ordinal)
                    || file.EndsWith("FontAssetBuilder.cs", StringComparison.Ordinal);
                if (!allowed)
                {
                    Assert.That(Regex.IsMatch(File.ReadAllText(file), "[А-Яа-яЁё]"), Is.False, Path.GetFileName(file));
                }
            }
        }

        [Test]
        public void LanguageSwitchesWithoutRestart()
        {
            int changes = 0;
            _service.LanguageChanged += () => changes++;
            Assert.That(_service.Get("menu.race"), Is.EqualTo("ЗАЕЗД"));
            Assert.That(_service.SetLanguage("en"), Is.True);
            Assert.That(_service.Get("menu.race"), Is.EqualTo("RACE"));
            Assert.That(_service.SetLanguage("en"), Is.True);
            Assert.That(_service.SetLanguage("jp"), Is.False);
            Assert.That(_service.Language, Is.EqualTo("en"));
            Assert.That(changes, Is.EqualTo(1));
        }

        [Test]
        public void MissingKeyIsVisibleAndLoggedOnce()
        {
            Assert.That(_service.Get("no.such.key"), Is.EqualTo("#no.such.key"));
            _service.Get("no.such.key");
            Assert.That(_log.Warnings, Has.Count.EqualTo(1));
        }

        [Test]
        public void DamagedTableIsReported()
        {
            Assert.Throws<FormatException>(() => LocalizationTable.Parse("xx", "{\"a\":"));
            Assert.Throws<FormatException>(() => LocalizationTable.Parse("xx", ""));
        }

        [Test]
        public void NumbersFollowLanguage()
        {
            var format = new DisplayFormatter(_service);
            Assert.That(format.Integer(24860), Is.EqualTo("24\u00A0860"));
            Assert.That(format.Integer(-1234567), Is.EqualTo("\u22121\u00A0234\u00A0567"));
            Assert.That(format.Decimal(-3f, 1), Is.EqualTo("\u22123,0"));
            Assert.That(format.Decimal(-0.01f, 1), Is.EqualTo("0,0"));
            Assert.That(format.Duration(83.46), Is.EqualTo("1:23,4"));
            Assert.That(format.Distance(4720f, SpeedUnit.KilometersPerHour), Is.EqualTo("4,72\u00A0км"));
            _service.SetLanguage("en");
            Assert.That(format.Integer(24860), Is.EqualTo("24\u00A0860"));
            Assert.That(format.Distance(4720f, SpeedUnit.MilesPerHour), Is.EqualTo("2.93\u00A0mi"));
            Assert.That(format.Duration(double.NaN), Is.EqualTo("0:00.0"));
        }

        [TestCase("-3,5", true, -3.5f)]
        [TestCase("\u22123.5", true, -3.5f)]
        [TestCase("abc", false, 0f)]
        [TestCase("", false, 0f)]
        public void TypedNumbersAreParsed(string text, bool ok, float expected)
        {
            Assert.That(DisplayFormatter.TryParse(text, out float value), Is.EqualTo(ok));
            Assert.That(value, Is.EqualTo(expected));
        }

        private static string Placeholders(string text) =>
            string.Join(",", Regex.Matches(text, "\\{\\d+\\}").Cast<Match>().Select(m => m.Value).OrderBy(v => v));
    }
}
