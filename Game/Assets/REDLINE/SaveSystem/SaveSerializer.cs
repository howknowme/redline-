using System;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using Newtonsoft.Json;
using Newtonsoft.Json.Converters;
using Newtonsoft.Json.Linq;
using Newtonsoft.Json.Serialization;
using Redline.Data;

namespace Redline.SaveSystem
{
    /// <summary>Upgrades raw save data from <see cref="FromVersion"/> to the next version.</summary>
    public interface ISaveMigration
    {
        int FromVersion { get; }
        void Apply(JObject data);
    }

    public sealed class SaveFormatException : Exception
    {
        public SaveFormatException(string message, Exception? inner = null) : base(message, inner)
        {
        }
    }

    /// <summary>Versioned JSON envelope with a checksum over the payload.</summary>
    public sealed class SaveSerializer
    {
        private static readonly JsonSerializerSettings JsonSettings = new JsonSerializerSettings
        {
            ContractResolver = new CamelCasePropertyNamesContractResolver { NamingStrategy = new CamelCaseNamingStrategy(false, true) },
            Converters = { new StringEnumConverter() },
            // Collections replace the defaults instead of appending to them.
            ObjectCreationHandling = ObjectCreationHandling.Replace,
            DateTimeZoneHandling = DateTimeZoneHandling.Utc,
            NullValueHandling = NullValueHandling.Ignore,
            // One damaged field must not cost the whole profile: it keeps the default value.
            Error = (_, args) => args.ErrorContext.Handled = true,
        };

        private readonly int _currentVersion;
        private readonly Dictionary<int, ISaveMigration> _migrations = new Dictionary<int, ISaveMigration>();

        public SaveSerializer(int currentVersion, IEnumerable<ISaveMigration> migrations)
        {
            _currentVersion = currentVersion;
            foreach (ISaveMigration migration in migrations)
            {
                _migrations.Add(migration.FromVersion, migration);
            }
        }

        public string Serialize(SaveDocument document, DateTime utcNow)
        {
            var data = JObject.FromObject(document, JsonSerializer.Create(JsonSettings));
            var envelope = new JObject
            {
                ["version"] = _currentVersion,
                ["savedAtUtc"] = utcNow.ToString("O"),
                // Hash what a reader will see: float text may change once after parsing into double.
                ["checksum"] = Checksum(Parse(data.ToString(Formatting.None))),
                ["data"] = data,
            };
            return envelope.ToString(Formatting.Indented);
        }

        /// <exception cref="SaveFormatException">The file is damaged and must not be used.</exception>
        public SaveDocument Deserialize(string json, out int storedVersion)
        {
            JObject envelope;
            try
            {
                envelope = Parse(json);
            }
            catch (JsonException exception)
            {
                throw new SaveFormatException("Save is not valid JSON.", exception);
            }

            if (!(envelope["version"] is JValue version) || version.Type != JTokenType.Integer
                || !(envelope["data"] is JObject data))
            {
                throw new SaveFormatException("Save envelope is incomplete.");
            }

            if ((string?)envelope["checksum"] != Checksum(data))
            {
                throw new SaveFormatException("Save checksum does not match.");
            }

            storedVersion = (int)version;
            for (int from = storedVersion; from < _currentVersion; from++)
            {
                if (!_migrations.TryGetValue(from, out ISaveMigration? migration))
                {
                    throw new SaveFormatException("No migration from version " + from + ".");
                }

                migration.Apply(data);
            }

            SaveDocument? document = data.ToObject<SaveDocument>(JsonSerializer.Create(JsonSettings));
            return document ?? throw new SaveFormatException("Save payload is empty.");
        }

        private static JObject Parse(string json)
        {
            using (var reader = new JsonTextReader(new System.IO.StringReader(json)) { DateParseHandling = DateParseHandling.None })
            {
                return JObject.Load(reader);
            }
        }

        private static string Checksum(JObject data)
        {
            using (SHA256 sha = SHA256.Create())
            {
                byte[] hash = sha.ComputeHash(Encoding.UTF8.GetBytes(data.ToString(Formatting.None)));
                return BitConverter.ToString(hash).Replace("-", string.Empty).ToLowerInvariant();
            }
        }
    }
}
