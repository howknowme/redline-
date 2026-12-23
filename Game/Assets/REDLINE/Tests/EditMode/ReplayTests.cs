using System;
using System.IO;
using NUnit.Framework;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.Replay;

namespace Redline.Tests
{
    public sealed class ReplayTests
    {
        private static readonly DateTime Now = new DateTime(2026, 5, 1, 12, 0, 0, DateTimeKind.Utc);

        private string _folder;
        private RecordingLog _log;

        [SetUp]
        public void SetUp()
        {
            _folder = Path.Combine(Path.GetTempPath(), "redline-replay-" + Guid.NewGuid().ToString("N"));
            _log = new RecordingLog();
        }

        [TearDown]
        public void TearDown()
        {
            if (Directory.Exists(_folder))
            {
                Directory.Delete(_folder, true);
            }
        }

        private static ReplayFrame Frame(float time, float x, float yawDegrees = 0f, int gear = 1)
        {
            double half = yawDegrees * Math.PI / 360.0;
            return new ReplayFrame(time, new ReplayState
            {
                X = x, RotationY = (float)Math.Sin(half), RotationW = (float)Math.Cos(half), SpeedKmh = x * 10f, Gear = gear,
            });
        }

        private static ReplayData Replay(string track = "a", long score = 100, int minute = 0, params ReplayFrame[] frames) =>
            new ReplayData(new ReplayHeader(track, Now.AddMinutes(minute), 2f, score),
                frames.Length > 0 ? frames : new[] { Frame(0f, 0f), Frame(1f, 10f, 90f, 2), Frame(2f, 20f, 90f, 3) });

        [TestCase(1f / 240f)]
        [TestCase(1f / 60f)]
        [TestCase(1f / 45f)]
        public void RecordingKeepsRealTimeAtAnyFrameRate(float step)
        {
            var car = new FakeReplayCar();
            var recorder = new ReplayRecorder(30f);
            recorder.Begin(car);
            int steps = (int)Math.Round(10f / step);
            for (int i = 0; i < steps; i++)
            {
                car.State.X += 20f * step;
                recorder.Tick(step);
            }

            ReplayData replay = recorder.Finish("a", 5, Now);
            Assert.That(replay.Duration, Is.EqualTo(10f).Within(0.02f));
            Assert.That(replay.FrameCount, Is.InRange(290, 303));
            // The position belongs to its time stamp even when the frame rate does not divide the sample rate.
            for (int i = 0; i < replay.FrameCount; i++)
            {
                Assert.That(replay[i].State.X, Is.EqualTo(replay[i].Time * 20f).Within(0.02f));
            }

            Assert.That(recorder.IsRecording, Is.False);
        }

        [Test]
        public void LongFrameAddsOneSample()
        {
            var recorder = new ReplayRecorder(30f);
            recorder.Begin(new FakeReplayCar());
            recorder.Tick(0.5f);
            recorder.Tick(0.001f);
            Assert.That(recorder.FrameCount, Is.EqualTo(2));
        }

        [Test]
        public void StatesAreInterpolated()
        {
            var cursor = new ReplayCursor(Replay());
            ReplayState state = cursor.At(0.5f);
            Assert.That(state.X, Is.EqualTo(5f).Within(0.001f));
            Assert.That(state.SpeedKmh, Is.EqualTo(50f).Within(0.01f));
            Assert.That(2.0 * Math.Asin(state.RotationY) * 180.0 / Math.PI, Is.EqualTo(45.0).Within(0.1));
            Assert.That(state.Gear, Is.EqualTo(1), "A gear has no intermediate values.");
            Assert.That(cursor.At(1f).Gear, Is.EqualTo(2));
            Assert.That(cursor.At(-5f).X, Is.Zero);
            Assert.That(cursor.At(50f).X, Is.EqualTo(20f));
        }

        [Test]
        public void CursorFindsTheSameStateInAnyOrder()
        {
            var frames = new ReplayFrame[500];
            for (int i = 0; i < frames.Length; i++)
            {
                frames[i] = Frame(i * 0.1f, i);
            }

            ReplayData replay = Replay("a", 1, 0, frames);
            var cursor = new ReplayCursor(replay);
            var random = new Random(4);
            for (int i = 0; i < 300; i++)
            {
                float time = (float)random.NextDouble() * replay.Duration;
                Assert.That(cursor.At(time).X, Is.EqualTo(time * 10f).Within(0.01f));
            }
        }

        [Test]
        public void ResetOfTheCarIsNotSmeared()
        {
            var cursor = new ReplayCursor(Replay("a", 1, 0, Frame(0f, 0f), Frame(0.1f, 500f)));
            Assert.That(cursor.At(0.05f).X, Is.Zero);
            Assert.That(cursor.At(0.1f).X, Is.EqualTo(500f));
        }

        [Test]
        public void OppositeQuaternionSignsTurnTheShortWay()
        {
            ReplayFrame flipped = Frame(1f, 0f, 20f);
            ReplayState state = flipped.State;
            state.RotationY = -state.RotationY;
            state.RotationW = -state.RotationW;
            var cursor = new ReplayCursor(Replay("a", 1, 0, Frame(0f, 0f), new ReplayFrame(1f, state)));
            ReplayState middle = cursor.At(0.5f);
            Assert.That(2.0 * Math.Asin(Math.Abs(middle.RotationY)) * 180.0 / Math.PI, Is.EqualTo(10.0).Within(0.1));
        }

        [Test]
        public void PlaybackSupportsSpeedPauseAndSeek()
        {
            var player = new ReplayPlayer(Replay());
            int finished = 0;
            player.Finished += () => finished++;
            player.Tick(1f);
            Assert.That(player.Position, Is.Zero, "A loaded replay waits for Play.");

            player.Play();
            player.Speed = 0.5f;
            player.Tick(1f);
            Assert.That(player.Position, Is.EqualTo(0.5f).Within(0.0001f));
            player.Pause();
            player.Tick(1f);
            Assert.That(player.Position, Is.EqualTo(0.5f).Within(0.0001f));
            player.Seek(1.5f);
            Assert.That(player.Current.X, Is.EqualTo(15f).Within(0.001f));

            player.Speed = 100f;
            Assert.That(player.Speed, Is.EqualTo(ReplayPlayer.MaxSpeed));
            player.Play();
            player.Tick(1f);
            Assert.That(player.IsPlaying, Is.False);
            Assert.That(finished, Is.EqualTo(1));
            player.Play();
            Assert.That(player.Position, Is.Zero, "Play after the end starts again.");
        }

        [Test]
        public void SavedReplayIsIdentical()
        {
            var storage = new FileReplayStorage(_folder, _log);
            Assert.That(storage.Save(Replay("akina", 777)), Is.True);
            ReplayEntry entry = storage.List()[0];
            Assert.That(entry.Header.TrackId, Is.EqualTo("akina"));
            Assert.That(entry.Header.RecordedAtUtc, Is.EqualTo(Now));
            ReplayData loaded = storage.Load(entry.Id);
            Assert.That(loaded.Header.Score, Is.EqualTo(777));
            Assert.That(loaded.FrameCount, Is.EqualTo(3));
            Assert.That(loaded[1].Time, Is.EqualTo(1f));
            Assert.That(loaded[1].State, Is.EqualTo(Replay()[1].State));
            Assert.That(Directory.GetFiles(_folder, "*.tmp"), Is.Empty);
        }

        [Test]
        public void DamagedFilesAreRejectedAndKept()
        {
            var storage = new FileReplayStorage(_folder, _log);
            storage.Save(Replay());
            string path = Directory.GetFiles(_folder)[0];
            byte[] original = File.ReadAllBytes(path);
            string id = Path.GetFileNameWithoutExtension(path);
            // The last bytes only close the compressed stream: without them the content is still complete.
            for (int length = 0; length < original.Length - 8; length += 3)
            {
                byte[] cut = new byte[length];
                Array.Copy(original, cut, length);
                File.WriteAllBytes(path, cut);
                Assert.That(storage.Load(id), Is.Null, "length " + length);
            }

            byte[] changed = (byte[])original.Clone();
            changed[changed.Length - 6] ^= 0x55;
            File.WriteAllBytes(path, changed);
            Assert.That(storage.Load(id), Is.Null);
            File.WriteAllText(path, "text");
            Assert.That(storage.List(), Is.Empty);
            Assert.That(File.Exists(path), Is.True);
            Assert.That(_log.Warnings, Is.Not.Empty);
        }

        [Test]
        public void OldReplaysAreRemovedButTheBestStays()
        {
            var storage = new FileReplayStorage(_folder, _log, 3);
            storage.Save(Replay("a", 900));
            for (int i = 1; i <= 6; i++)
            {
                storage.Save(Replay("a", i, i));
            }

            Assert.That(storage.List(), Has.Count.EqualTo(4));
            Assert.That(storage.LoadBest("a").Header.Score, Is.EqualTo(900));
            Assert.That(storage.LoadBest("b"), Is.Null);
        }

        [TestCase("../save")]
        [TestCase("")]
        public void ReplayIdCannotLeaveTheFolder(string id) =>
            Assert.Throws<ArgumentException>(() => new FileReplayStorage(_folder, _log).Load(id));

        [Test]
        public void GhostRepeatsTheBestRunOnTheSameClock()
        {
            var systems = new RuntimeSystems();
            var car = new FakeReplayCar();
            var ghost = new FakeGhost();
            systems.RegisterTrack(new FakeTrack());
            systems.RegisterReplay(car, ghost);
            var storage = new FileReplayStorage(_folder, _log);
            var run = new RunReplay(systems, storage, () => Now);

            run.Begin();
            Assert.That(run.HasGhost, Is.False, "There is no recording yet.");
            Drive(run, car, 10f);
            Assert.That(run.Complete(Result(500)), Is.True);
            Assert.That(run.Last.Duration, Is.EqualTo(2f).Within(0.02f));

            car.State = default;
            run.Begin();
            Assert.That(run.HasGhost && ghost.Visible, Is.True);
            Drive(run, car, 7f);
            Assert.That(ghost.State.X, Is.EqualTo(20f).Within(0.05f));
            Assert.That(run.Gap.Value.DistanceMeters, Is.EqualTo(6f).Within(0.05f));
            run.Stop();
            Assert.That(ghost.Visible, Is.False);
            Assert.That(run.Gap, Is.Null);
            Assert.That(storage.List(), Has.Count.EqualTo(1), "An abandoned run is not stored.");

            run.GhostLeadSeconds = 1f;
            run.Begin();
            Assert.That(ghost.State.X, Is.EqualTo(10f).Within(0.05f));
            run.GhostEnabled = false;
            run.Begin();
            Assert.That(run.HasGhost || ghost.Visible, Is.False);
        }

        [Test]
        public void RunWithoutRecordableCarStoresNothing()
        {
            var storage = new FileReplayStorage(_folder, _log);
            var run = new RunReplay(new RuntimeSystems(), storage, () => Now);
            run.Begin();
            run.Tick(1f);
            Assert.That(run.Complete(Result(1)), Is.True);
            Assert.That(run.Last, Is.Null);
            Assert.That(storage.List(), Is.Empty);
        }

        private static void Drive(RunReplay run, FakeReplayCar car, float metersPerSecond)
        {
            for (int i = 0; i < 120; i++)
            {
                car.State.X += metersPerSecond / 60f;
                run.Tick(1f / 60f);
            }
        }

        private static RunResult Result(long score) =>
            new RunResult("test_track", score, 0, 1, 2d, 0f, score, true, default);

        private sealed class FakeReplayCar : IReplaySource
        {
            public ReplayState State = new ReplayState { RotationW = 1f };

            public bool IsAvailable => true;
            public void Capture(out ReplayState state) => state = State;
        }

        private sealed class FakeGhost : IReplayTarget
        {
            public ReplayState State;
            public bool Visible;

            public bool IsAvailable => true;
            public void Apply(in ReplayState state) => State = state;
            public void SetVisible(bool visible) => Visible = visible;
        }
    }
}
