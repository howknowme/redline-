using System;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using Redline.Contracts;

namespace Redline.Replay
{
    public readonly struct ReplayEntry
    {
        public ReplayEntry(string id, ReplayHeader header)
        {
            Id = id;
            Header = header;
        }

        public string Id { get; }
        public ReplayHeader Header { get; }
    }

    public interface IReplayStorage
    {
        /// <summary>Newest first. Unreadable files are skipped.</summary>
        IReadOnlyList<ReplayEntry> List();
        /// <returns>False when the file could not be written.</returns>
        bool Save(ReplayData replay);
        /// <returns>Null when the replay is missing or damaged.</returns>
        ReplayData? Load(string id);
        /// <returns>False when the replay does not exist or is locked.</returns>
        bool Delete(string id);
    }

    public static class ReplayStorageExtensions
    {
        /// <summary>Best recorded run on a track: the opponent for the player's own ghost.</summary>
        public static ReplayData? LoadBest(this IReplayStorage storage, string trackId)
        {
            ReplayEntry? best = null;
            foreach (ReplayEntry entry in storage.List())
            {
                if (entry.Header.TrackId == trackId && (best == null || entry.Header.Score > best.Value.Header.Score))
                {
                    best = entry;
                }
            }

            return best == null ? null : storage.Load(best.Value.Id);
        }
    }

    /// <summary>
    /// One file per replay. Keeps the latest recordings and the best one of every track, older ones are removed.
    /// </summary>
    public sealed class FileReplayStorage : IReplayStorage
    {
        public const int DefaultKeep = 20;
        private const string Extension = ".rdr";

        private readonly string _directory;
        private readonly ILog _log;
        private readonly int _keep;

        public FileReplayStorage(string directory, ILog log, int keep = DefaultKeep)
        {
            _directory = directory ?? throw new ArgumentNullException(nameof(directory));
            _log = log ?? throw new ArgumentNullException(nameof(log));
            _keep = Math.Max(1, keep);
        }

        public IReadOnlyList<ReplayEntry> List()
        {
            var entries = new List<ReplayEntry>();
            if (!Directory.Exists(_directory))
            {
                return entries;
            }

            foreach (string path in Directory.GetFiles(_directory, "*" + Extension))
            {
                ReplayHeader? header = Open(path, ReplaySerializer.ReadHeader);
                if (header != null)
                {
                    entries.Add(new ReplayEntry(Path.GetFileNameWithoutExtension(path), header));
                }
            }

            entries.Sort((a, b) => b.Header.RecordedAtUtc.CompareTo(a.Header.RecordedAtUtc));
            return entries;
        }

        public bool Save(ReplayData replay)
        {
            if (replay == null)
            {
                throw new ArgumentNullException(nameof(replay));
            }

            try
            {
                Directory.CreateDirectory(_directory);
                string name = replay.Header.RecordedAtUtc.ToString("yyyyMMdd-HHmmss-fff", CultureInfo.InvariantCulture);
                string target = Path.Combine(_directory, name + Extension);
                string temp = target + ".tmp";
                using (var stream = new FileStream(temp, FileMode.Create, FileAccess.Write, FileShare.None))
                {
                    ReplaySerializer.Write(stream, replay);
                }

                if (File.Exists(target))
                {
                    File.Replace(temp, target, null);
                }
                else
                {
                    File.Move(temp, target);
                }

                RemoveOld();
                return true;
            }
            catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
            {
                _log.Error("Replay could not be written.", exception);
                return false;
            }
        }

        public ReplayData? Load(string id)
        {
            string path = PathOf(id);
            return File.Exists(path) ? Open(path, ReplaySerializer.Read) : null;
        }

        public bool Delete(string id)
        {
            string path = PathOf(id);
            if (!File.Exists(path))
            {
                return false;
            }

            try
            {
                File.Delete(path);
                return true;
            }
            catch (Exception exception) when (exception is IOException || exception is UnauthorizedAccessException)
            {
                _log.Warning("Replay " + id + " could not be removed: " + exception.Message);
                return false;
            }
        }

        private T? Open<T>(string path, Func<Stream, T> read) where T : class
        {
            try
            {
                using (var stream = new FileStream(path, FileMode.Open, FileAccess.Read, FileShare.Read))
                {
                    return read(stream);
                }
            }
            catch (Exception exception) when (exception is IOException || exception is InvalidDataException
                || exception is UnauthorizedAccessException)
            {
                _log.Warning("Replay " + Path.GetFileName(path) + " is unreadable: " + exception.Message);
                return null;
            }
        }

        private void RemoveOld()
        {
            IReadOnlyList<ReplayEntry> entries = List();
            var best = new Dictionary<string, ReplayEntry>();
            foreach (ReplayEntry entry in entries)
            {
                if (!best.TryGetValue(entry.Header.TrackId, out ReplayEntry top) || entry.Header.Score > top.Header.Score)
                {
                    best[entry.Header.TrackId] = entry;
                }
            }

            for (int i = _keep; i < entries.Count; i++)
            {
                if (best[entries[i].Header.TrackId].Id != entries[i].Id)
                {
                    Delete(entries[i].Id);
                }
            }
        }

        private string PathOf(string id)
        {
            if (string.IsNullOrEmpty(id) || id != Path.GetFileName(id))
            {
                throw new ArgumentException("Invalid replay id.", nameof(id));
            }

            return Path.Combine(_directory, id + Extension);
        }
    }
}
