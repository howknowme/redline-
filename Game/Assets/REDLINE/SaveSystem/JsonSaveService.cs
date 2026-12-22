using System;
using System.IO;
using System.Text;
using Redline.Contracts;
using Redline.Data;

namespace Redline.SaveSystem
{
    /// <summary>
    /// Single-file save with atomic replacement and a backup of the previous version.
    /// A damaged file is set aside, never deleted.
    /// </summary>
    public sealed class JsonSaveService : ISaveService
    {
        public const string FileName = "save.json";
        public const string BackupName = "save.bak";
        private const string TempName = "save.tmp";

        private readonly string _directory;
        private readonly SaveSerializer _serializer;
        private readonly Action<SaveDocument> _sanitize;
        private readonly Func<DateTime> _utcNow;
        private readonly ILog _log;
        private int _loadedVersion;
        private bool _newerFileNeedsCopy;

        /// <param name="sanitize">Repairs value ranges after reading. Injected, so storage does not know game rules.</param>
        public JsonSaveService(string directory, SaveSerializer serializer, Action<SaveDocument> sanitize,
            Func<DateTime> utcNow, ILog log)
        {
            _directory = directory ?? throw new ArgumentNullException(nameof(directory));
            _serializer = serializer ?? throw new ArgumentNullException(nameof(serializer));
            _sanitize = sanitize ?? throw new ArgumentNullException(nameof(sanitize));
            _utcNow = utcNow ?? throw new ArgumentNullException(nameof(utcNow));
            _log = log ?? throw new ArgumentNullException(nameof(log));
        }

        public SaveLoadStatus LastLoadStatus { get; private set; } = SaveLoadStatus.NotLoaded;

        private string MainPath => Path.Combine(_directory, FileName);
        private string BackupPath => Path.Combine(_directory, BackupName);
        private string TempPath => Path.Combine(_directory, TempName);

        public SaveDocument Load()
        {
            bool hadMain = File.Exists(MainPath);
            bool hadBackup = File.Exists(BackupPath);

            if (hadMain && TryRead(MainPath, out SaveDocument? document))
            {
                LastLoadStatus = _loadedVersion > SaveDocument.CurrentVersion ? SaveLoadStatus.LoadedFromNewerVersion
                    : _loadedVersion < SaveDocument.CurrentVersion ? SaveLoadStatus.Migrated
                    : SaveLoadStatus.Loaded;
                _newerFileNeedsCopy = LastLoadStatus == SaveLoadStatus.LoadedFromNewerVersion;
                return document!;
            }

            if (hadMain)
            {
                SetAside(MainPath);
            }

            if (hadBackup && TryRead(BackupPath, out document))
            {
                LastLoadStatus = SaveLoadStatus.RestoredFromBackup;
                _log.Warning("Save was restored from the backup copy.");
                return document!;
            }

            if (hadBackup)
            {
                SetAside(BackupPath);
            }

            LastLoadStatus = hadMain || hadBackup ? SaveLoadStatus.ResetAfterCorruption : SaveLoadStatus.Created;
            var created = new SaveDocument();
            created.Profile.Id = Guid.NewGuid().ToString("N");
            created.Profile.CreatedAtUtc = _utcNow();
            _sanitize(created);
            return created;
        }

        public bool Save(SaveDocument document)
        {
            if (document == null)
            {
                throw new ArgumentNullException(nameof(document));
            }

            try
            {
                Directory.CreateDirectory(_directory);
                PreserveNewerFile();
                byte[] bytes = new UTF8Encoding(false).GetBytes(_serializer.Serialize(document, _utcNow()));
                using (var stream = new FileStream(TempPath, FileMode.Create, FileAccess.Write, FileShare.None))
                {
                    stream.Write(bytes, 0, bytes.Length);
                    stream.Flush(true);
                }

                if (File.Exists(MainPath))
                {
                    File.Replace(TempPath, MainPath, BackupPath, true);
                }
                else
                {
                    File.Move(TempPath, MainPath);
                }

                return true;
            }
            catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
            {
                _log.Error("Save could not be written. The previous file is unchanged.", exception);
                return false;
            }
        }

        private bool TryRead(string path, out SaveDocument? document)
        {
            try
            {
                document = _serializer.Deserialize(File.ReadAllText(path, Encoding.UTF8), out _loadedVersion);
                Repair(document);
                _sanitize(document);
                return true;
            }
            catch (Exception exception) when (exception is SaveFormatException || exception is IOException
                || exception is UnauthorizedAccessException)
            {
                _log.Error("Save file is unreadable: " + Path.GetFileName(path), exception);
                document = null;
                return false;
            }
        }

        /// <summary>Sections missing in old or edited files become defaults.</summary>
        private void Repair(SaveDocument document)
        {
            document.Profile ??= new PlayerProfile();
            document.Settings ??= new SettingsData();
            document.Settings.Graphics ??= new GraphicsSettings();
            document.Settings.Audio ??= new AudioSettings();
            document.Settings.Controls ??= new ControlSettings();
            document.Settings.Interface ??= new InterfaceSettings();
            document.Settings.Gameplay ??= new GameplaySettings();
            document.Garage ??= new GarageData();
            document.Records ??= new System.Collections.Generic.List<TrackRecord>();
            if (string.IsNullOrEmpty(document.Profile.Id))
            {
                document.Profile.Id = Guid.NewGuid().ToString("N");
                document.Profile.CreatedAtUtc = _utcNow();
            }

            document.Profile.CompletedRuns = Math.Max(0, document.Profile.CompletedRuns);
            document.Profile.LifetimeScore = Math.Max(0, document.Profile.LifetimeScore);
            double seconds = document.Profile.TotalDriveSeconds;
            document.Profile.TotalDriveSeconds = double.IsNaN(seconds) || double.IsInfinity(seconds) || seconds < 0d ? 0d : seconds;
        }

        private void PreserveNewerFile()
        {
            if (!_newerFileNeedsCopy || !File.Exists(MainPath))
            {
                return;
            }

            File.Copy(MainPath, Path.Combine(_directory, "save.v" + _loadedVersion + ".json"), true);
            _newerFileNeedsCopy = false;
        }

        private void SetAside(string path)
        {
            string target = path + ".corrupt-" + _utcNow().ToString("yyyyMMdd-HHmmss-fff");
            try
            {
                File.Move(path, target);
            }
            catch (IOException exception)
            {
                _log.Error("Damaged save could not be set aside.", exception);
            }
        }
    }
}
