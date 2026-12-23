using System;
using System.IO;
using System.IO.Compression;
using System.Security.Cryptography;
using System.Text;
using Redline.Core;
using Redline.Data;

namespace Redline.Replay
{
    /// <summary>
    /// Binary format: "RDLR", version, header, frame count, SHA-256 of the frames, Deflate-compressed frames.
    /// The header is not compressed, so a list of replays does not read the frames.
    /// </summary>
    public static class ReplaySerializer
    {
        public const ushort Version = 1;
        private const uint Magic = 0x524C4452;
        private const int FrameBytes = (15 * sizeof(float)) + sizeof(sbyte);
        private const int MaxFrames = 1 << 20;

        public static void Write(Stream stream, ReplayData replay)
        {
            byte[] frames = PackFrames(replay);
            using (var writer = new BinaryWriter(stream, Encoding.UTF8, true))
            using (SHA256 sha = SHA256.Create())
            {
                writer.Write(Magic);
                writer.Write(Version);
                writer.Write(replay.Header.TrackId);
                writer.Write(replay.Header.RecordedAtUtc.ToUniversalTime().Ticks);
                writer.Write(replay.Header.DurationSeconds);
                writer.Write(replay.Header.Score);
                writer.Write(replay.FrameCount);
                writer.Write(sha.ComputeHash(frames));
                writer.Flush();
                using (var deflate = new DeflateStream(stream, CompressionLevel.Fastest, true))
                {
                    deflate.Write(frames, 0, frames.Length);
                }
            }
        }

        /// <exception cref="InvalidDataException">The data is damaged or was written by a newer version.</exception>
        public static ReplayData Read(Stream stream) => Guard(() =>
        {
            using (var reader = new BinaryReader(stream, Encoding.UTF8, true))
            using (SHA256 sha = SHA256.Create())
            {
                ReplayHeader header = ParseHeader(reader, out int count);
                byte[] expected = reader.ReadBytes(32);
                byte[] frames = Unpack(stream, count);
                if (!sha.ComputeHash(frames).AsSpan().SequenceEqual(expected))
                {
                    throw new InvalidDataException("Replay checksum does not match.");
                }

                return new ReplayData(header, ParseFrames(frames, count));
            }
        });

        /// <exception cref="InvalidDataException">The header is damaged or was written by a newer version.</exception>
        public static ReplayHeader ReadHeader(Stream stream) => Guard(() =>
        {
            using (var reader = new BinaryReader(stream, Encoding.UTF8, true))
            {
                return ParseHeader(reader, out _);
            }
        });

        private static ReplayHeader ParseHeader(BinaryReader reader, out int count)
        {
            if (reader.ReadUInt32() != Magic)
            {
                throw new InvalidDataException("Not a REDLINE replay.");
            }

            ushort version = reader.ReadUInt16();
            if (version != Version)
            {
                throw new InvalidDataException("Unsupported replay version " + version + ".");
            }

            string track = reader.ReadString();
            var recordedAt = new DateTime(reader.ReadInt64(), DateTimeKind.Utc);
            float duration = reader.ReadSingle();
            long score = reader.ReadInt64();
            count = reader.ReadInt32();
            if (count < 1 || count > MaxFrames || !MathUtil.IsFinite(duration))
            {
                throw new InvalidDataException("Replay header is damaged.");
            }

            return new ReplayHeader(track, recordedAt, duration, score);
        }

        private static byte[] PackFrames(ReplayData replay)
        {
            var bytes = new MemoryStream(replay.FrameCount * FrameBytes);
            using (var writer = new BinaryWriter(bytes))
            {
                for (int i = 0; i < replay.FrameCount; i++)
                {
                    ReplayState s = replay[i].State;
                    writer.Write(replay[i].Time);
                    writer.Write(s.X);
                    writer.Write(s.Y);
                    writer.Write(s.Z);
                    writer.Write(s.RotationX);
                    writer.Write(s.RotationY);
                    writer.Write(s.RotationZ);
                    writer.Write(s.RotationW);
                    writer.Write(s.SpeedKmh);
                    writer.Write(s.Rpm);
                    writer.Write(s.DriftAngle);
                    writer.Write(s.Steering);
                    writer.Write(s.Throttle);
                    writer.Write(s.Brake);
                    writer.Write(s.Handbrake);
                    writer.Write((sbyte)Math.Max(-1, Math.Min(sbyte.MaxValue, s.Gear)));
                }
            }

            return bytes.ToArray();
        }

        private static byte[] Unpack(Stream stream, int count)
        {
            var frames = new byte[count * FrameBytes];
            using (var deflate = new DeflateStream(stream, CompressionMode.Decompress, true))
            {
                int offset = 0;
                while (offset < frames.Length)
                {
                    int read = deflate.Read(frames, offset, frames.Length - offset);
                    if (read == 0)
                    {
                        throw new InvalidDataException("Replay is incomplete.");
                    }

                    offset += read;
                }
            }

            return frames;
        }

        private static ReplayFrame[] ParseFrames(byte[] bytes, int count)
        {
            var frames = new ReplayFrame[count];
            using (var reader = new BinaryReader(new MemoryStream(bytes)))
            {
                for (int i = 0; i < count; i++)
                {
                    float time = Number(reader);
                    var state = new ReplayState
                    {
                        X = Number(reader),
                        Y = Number(reader),
                        Z = Number(reader),
                        RotationX = Number(reader),
                        RotationY = Number(reader),
                        RotationZ = Number(reader),
                        RotationW = Number(reader),
                        SpeedKmh = Number(reader),
                        Rpm = Number(reader),
                        DriftAngle = Number(reader),
                        Steering = Number(reader),
                        Throttle = Number(reader),
                        Brake = Number(reader),
                        Handbrake = Number(reader),
                        Gear = reader.ReadSByte(),
                    };
                    frames[i] = new ReplayFrame(time, state);
                }
            }

            return frames;
        }

        private static float Number(BinaryReader reader) => MathUtil.Finite(reader.ReadSingle());

        /// <summary>Every kind of damage reaches the caller as one exception type.</summary>
        private static T Guard<T>(Func<T> read)
        {
            try
            {
                return read();
            }
            catch (Exception exception) when (exception is EndOfStreamException || exception is ArgumentException
                || exception is FormatException || exception is OverflowException)
            {
                throw new InvalidDataException("Replay is damaged.", exception);
            }
        }
    }
}
