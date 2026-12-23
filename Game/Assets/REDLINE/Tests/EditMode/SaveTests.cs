using System;
using System.IO;
using Newtonsoft.Json.Linq;
using NUnit.Framework;
using Redline.Contracts;
using Redline.Data;
using Redline.Garage;
using Redline.Input.Model;
using Redline.Progress;
using Redline.SaveSystem;
using Redline.Scoring;

namespace Redline.Tests
{
    public sealed class SaveTests
    {
        private sealed class RenameMigration : ISaveMigration
        {
            public int FromVersion => 0;

            public void Apply(JObject data)
            {
                var profile = (JObject)data["profile"];
                profile["completedRuns"] = profile["runs"];
                profile.Remove("runs");
            }
        }

        private string _folder;
        private RecordingLog _log;
        private DateTime _now;

        private string Main => Path.Combine(_folder, JsonSaveService.FileName);
        private string Backup => Path.Combine(_folder, JsonSaveService.BackupName);

        [SetUp]
        public void SetUp()
        {
            _folder = Path.Combine(Path.GetTempPath(), "redline-tests-" + Guid.NewGuid().ToString("N"));
            _log = new RecordingLog();
            _now = new DateTime(2026, 3, 1, 12, 0, 0, DateTimeKind.Utc);
        }

        [TearDown]
        public void TearDown()
        {
            if (Directory.Exists(_folder))
            {
                Directory.Delete(_folder, true);
            }
        }

        private JsonSaveService Create(params ISaveMigration[] migrations) => new JsonSaveService(_folder,
            new SaveSerializer(SaveDocument.CurrentVersion, migrations), document =>
            {
                GarageService.Sanitize(document.Garage);
                RecordBook.Sanitize(document.Records);
                ProgressService.Sanitize(document);
                DeviceProfiles.Sanitize(document.Devices);
            }, () => _now, _log);

        private static SaveDocument Sample(JsonSaveService service)
        {
            SaveDocument document = service.Load();
            document.Profile.CompletedRuns = 7;
            document.Settings.Audio.Master = 0.35f;
            document.Settings.Interface.Language = "en";
            document.Settings.Graphics.DisplayMode = DisplayMode.ExclusiveFullscreen;
            document.Settings.Controls.BindingOverrides = "Throttle|KeyboardMouse=<Keyboard>/k";
            document.Garage.Current.Parameters["camber_front"] = -4.3f;
            document.Garage.Presets.Add(new VehiclePreset { Id = "user_1", Number = 1, Setup = TuningCatalog.CreatePreset("grip") });
            document.Records.Add(new TrackRecord { TrackId = "akiyama", BestScore = 24860, AchievedAtUtc = new DateTime(2026, 2, 3, 4, 5, 6, DateTimeKind.Utc) });
            return document;
        }

        [Test]
        public void RoundTripKeepsEverySection()
        {
            JsonSaveService service = Create();
            Assert.That(service.Save(Sample(service)), Is.True);
            SaveDocument loaded = Create().Load();
            Assert.That(loaded.Profile.CompletedRuns, Is.EqualTo(7));
            Assert.That(loaded.Settings.Audio.Master, Is.EqualTo(0.35f));
            Assert.That(loaded.Settings.Interface.Language, Is.EqualTo("en"));
            Assert.That(loaded.Settings.Graphics.DisplayMode, Is.EqualTo(DisplayMode.ExclusiveFullscreen));
            Assert.That(loaded.Settings.Controls.BindingOverrides, Is.EqualTo("Throttle|KeyboardMouse=<Keyboard>/k"));
            Assert.That(loaded.Garage.Current.Parameters["camber_front"], Is.EqualTo(-4.3f).Within(1e-4f));
            Assert.That(loaded.Garage.Presets, Has.Count.EqualTo(1));
            Assert.That(loaded.Records[0].BestScore, Is.EqualTo(24860));
            Assert.That(loaded.Records[0].AchievedAtUtc, Is.EqualTo(new DateTime(2026, 2, 3, 4, 5, 6, DateTimeKind.Utc)));
            Assert.That(_log.Errors, Is.Empty);
        }

        [Test]
        public void ChecksumSurvivesAwkwardFloats()
        {
            JsonSaveService service = Create();
            SaveDocument document = service.Load();
            var random = new Random(5);
            for (int i = 0; i < 200; i++)
            {
                document.Settings.Audio.Music = (float)(random.NextDouble() * Math.Pow(10, random.Next(-12, 12)));
                document.Profile.TotalDriveSeconds = random.NextDouble() * Math.Pow(10, random.Next(-12, 12));
                service.Save(document);
                JsonSaveService reader = Create();
                reader.Load();
                Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.Loaded), document.Settings.Audio.Music.ToString("R"));
            }
        }

        [Test]
        public void FirstStartCreatesValidProfile()
        {
            JsonSaveService service = Create();
            SaveDocument document = service.Load();
            Assert.That(service.LastLoadStatus, Is.EqualTo(SaveLoadStatus.Created));
            Assert.That(document.Profile.Id, Has.Length.EqualTo(32));
            Assert.That(document.Garage.Current.Parameters, Has.Count.EqualTo(TuningCatalog.Parameters.Count));
        }

        [TestCase("")]
        [TestCase("{")]
        [TestCase("null")]
        [TestCase("{\"version\":1}")]
        [TestCase("\0\0\0\0")]
        public void DamagedMainIsRestoredFromBackup(string content)
        {
            JsonSaveService service = Create();
            SaveDocument document = Sample(service);
            service.Save(document);
            document.Profile.CompletedRuns = 8;
            service.Save(document);
            File.WriteAllText(Main, content);

            JsonSaveService reader = Create();
            SaveDocument loaded = reader.Load();
            Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.RestoredFromBackup));
            Assert.That(loaded.Profile.CompletedRuns, Is.EqualTo(7));
            Assert.That(Directory.GetFiles(_folder, "*.corrupt-*"), Has.Length.EqualTo(1));

            // The restored profile must be writable again and must not lose its backup.
            Assert.That(reader.Save(loaded), Is.True);
            Assert.That(Create().Load().Profile.CompletedRuns, Is.EqualTo(7));
        }

        [Test]
        public void EditedPayloadFailsChecksum()
        {
            JsonSaveService service = Create();
            service.Save(Sample(service));
            File.WriteAllText(Main, File.ReadAllText(Main).Replace("24860", "99999999"));
            JsonSaveService reader = Create();
            reader.Load();
            Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.ResetAfterCorruption));
        }

        [Test]
        public void BothFilesDamagedGivesDefaultsAndKeepsEvidence()
        {
            JsonSaveService service = Create();
            SaveDocument document = Sample(service);
            service.Save(document);
            service.Save(document);
            File.WriteAllText(Main, "x");
            File.WriteAllText(Backup, "y");
            JsonSaveService reader = Create();
            Assert.That(reader.Load().Profile.CompletedRuns, Is.Zero);
            Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.ResetAfterCorruption));
            Assert.That(Directory.GetFiles(_folder, "*.corrupt-*"), Has.Length.EqualTo(2));
        }

        [Test]
        public void InterruptedWriteLeavesOldSaveIntact()
        {
            JsonSaveService service = Create();
            service.Save(Sample(service));
            File.WriteAllText(Path.Combine(_folder, "save.tmp"), "{\"version\":1,\"da");
            JsonSaveService reader = Create();
            Assert.That(reader.Load().Profile.CompletedRuns, Is.EqualTo(7));
            Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.Loaded));
        }

        [Test]
        public void FailedWriteReportsFalse()
        {
            Directory.CreateDirectory(_folder);
            string blocked = Path.Combine(_folder, "file");
            File.WriteAllText(blocked, "not a folder");
            var service = new JsonSaveService(Path.Combine(blocked, "save"),
                new SaveSerializer(SaveDocument.CurrentVersion, Array.Empty<ISaveMigration>()), _ => { }, () => _now, _log);
            Assert.That(service.Save(new SaveDocument()), Is.False);
            Assert.That(_log.Errors, Has.Count.EqualTo(1));
        }

        [Test]
        public void OldVersionIsMigrated()
        {
            JsonSaveService service = Create();
            var old = new SaveSerializer(0, Array.Empty<ISaveMigration>());
            string json = old.Serialize(Sample(service), _now).Replace("\"completedRuns\"", "\"runs\"");
            var envelope = JObject.Parse(json);
            Directory.CreateDirectory(_folder);
            File.WriteAllText(Main, Resign(envelope));

            JsonSaveService reader = Create(new RenameMigration());
            Assert.That(reader.Load().Profile.CompletedRuns, Is.EqualTo(7));
            Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.Migrated));
        }

        [Test]
        public void NewerVersionIsReadAndPreserved()
        {
            JsonSaveService service = Create();
            var future = new SaveSerializer(SaveDocument.CurrentVersion + 5, Array.Empty<ISaveMigration>());
            Directory.CreateDirectory(_folder);
            string original = future.Serialize(Sample(service), _now);
            File.WriteAllText(Main, original);

            JsonSaveService reader = Create();
            SaveDocument loaded = reader.Load();
            Assert.That(reader.LastLoadStatus, Is.EqualTo(SaveLoadStatus.LoadedFromNewerVersion));
            Assert.That(loaded.Profile.CompletedRuns, Is.EqualTo(7));
            reader.Save(loaded);
            Assert.That(File.ReadAllText(Path.Combine(_folder, "save.v6.json")), Is.EqualTo(original));
        }

        [Test]
        public void SaveWithoutLaterSectionsLoads()
        {
            JsonSaveService service = Create();
            string json = new SaveSerializer(SaveDocument.CurrentVersion, Array.Empty<ISaveMigration>()).Serialize(Sample(service), _now);
            var envelope = JObject.Parse(json);
            var data = (JObject)envelope["data"];
            data.Remove("history");
            data.Remove("devices");
            ((JObject)data["profile"]).Remove("achievements");
            Directory.CreateDirectory(_folder);
            File.WriteAllText(Main, Resign(envelope));

            SaveDocument loaded = Create().Load();
            Assert.That(loaded.Profile.CompletedRuns, Is.EqualTo(7));
            Assert.That(loaded.Profile.Achievements, Is.Empty);
            Assert.That(loaded.History, Is.Empty);
            Assert.That(loaded.Devices.Profiles, Has.Count.EqualTo(1));
        }

        [Test]
        public void EquipmentProfileSurvivesSaving()
        {
            JsonSaveService service = Create();
            SaveDocument document = service.Load();
            new DeviceProfiles(document.Devices).SetAxis(new AxisAssignment
            {
                Role = AxisRole.Brake, Device = "Pedals", Control = "rz", Low = 1f, High = -1f,
            });
            service.Save(document);
            AxisAssignment axis = Create().Load().Devices.Profiles[0].Axes[0];
            Assert.That(axis.Role, Is.EqualTo(AxisRole.Brake));
            Assert.That(axis.Low, Is.EqualTo(1f));
            Assert.That(axis.High, Is.EqualTo(-1f));
        }

        [Test]
        public void OneBrokenFieldDoesNotLoseTheProfile()
        {
            JsonSaveService service = Create();
            string json = new SaveSerializer(SaveDocument.CurrentVersion, Array.Empty<ISaveMigration>()).Serialize(Sample(service), _now);
            var envelope = JObject.Parse(json);
            envelope["data"]["settings"]["graphics"]["shadows"] = "Ultra9000";
            envelope["data"]["settings"]["audio"] = JValue.CreateNull();
            envelope["data"]["garage"]["current"]["parameters"]["camber_front"] = 500f;
            Directory.CreateDirectory(_folder);
            File.WriteAllText(Main, Resign(envelope));

            SaveDocument loaded = Create().Load();
            Assert.That(loaded.Profile.CompletedRuns, Is.EqualTo(7));
            Assert.That(loaded.Settings.Graphics.Shadows, Is.EqualTo(QualityTier.High));
            Assert.That(loaded.Settings.Audio, Is.Not.Null);
            Assert.That(loaded.Garage.Current.Parameters["camber_front"], Is.EqualTo(0f));
        }

        private static string Resign(JObject envelope)
        {
            using (var sha = System.Security.Cryptography.SHA256.Create())
            {
                string payload = envelope["data"].ToString(Newtonsoft.Json.Formatting.None);
                byte[] hash = sha.ComputeHash(System.Text.Encoding.UTF8.GetBytes(payload));
                envelope["checksum"] = BitConverter.ToString(hash).Replace("-", string.Empty).ToLowerInvariant();
            }

            return envelope.ToString();
        }
    }
}
