using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.CompilerServices;
using Redline.Contracts;
using Redline.Data;

namespace Redline.Tests
{
    internal sealed class RecordingLog : ILog
    {
        public readonly List<string> Warnings = new List<string>();
        public readonly List<string> Errors = new List<string>();

        public void Info(string message) { }
        public void Warning(string message) => Warnings.Add(message);
        public void Error(string message, Exception exception = null) => Errors.Add(message);
    }

    internal sealed class FakeDisplay : IDisplayDriver
    {
        public readonly List<string> Applied = new List<string>();

        public IReadOnlyList<DisplayResolution> Resolutions { get; } = Settings.SettingsCatalog.SupportedResolutions;

        public void Apply(int width, int height, DisplayMode mode) => Applied.Add(width + "x" + height + ":" + mode);
    }

    internal sealed class FakeVehicle : IVehicleTelemetry, IDriftTelemetry, IVehicleController
    {
        public bool IsAvailable => true;
        public float SpeedKmh => Sample.SpeedKmh;
        public float Rpm => 5000f;
        public float RedlineRpm => 7500f;
        public float MaxRpm => 9000f;
        public int Gear => 3;
        public bool HandbrakeEngaged => false;
        public DriftSample Sample { get; set; }
        public bool Frozen { get; private set; }
        public int Resets { get; private set; }

        public void SetControls(in VehicleControls controls) { }
        public void RequestShift(int direction) { }
        public void SelectGear(int gear) { }
        public void ToggleHeadlights() { }
        public void Recover() { }
        public void ResetToStart() => Resets++;
        public void SetFrozen(bool frozen) => Frozen = frozen;
    }

    internal sealed class FakeTrack : ITrackProvider
    {
        public bool IsAvailable => true;
        public string TrackId => "test_track";
        public string NameKey => "test";
        public float LengthMeters => 3200f;
        public bool IsClosed => true;
        public IReadOnlyList<TrackPoint> Outline => Array.Empty<TrackPoint>();
    }

    internal static class ProjectFiles
    {
        /// <summary>Assets/REDLINE, found from the location of this source file. Works in Unity and in dotnet test.</summary>
        public static string Root([CallerFilePath] string source = "") =>
            Path.GetFullPath(Path.Combine(Path.GetDirectoryName(source) ?? ".", "..", ".."));

        public static string Read(params string[] parts)
        {
            string path = Root();
            foreach (string part in parts)
            {
                path = Path.Combine(path, part);
            }

            return File.ReadAllText(path);
        }
    }
}
