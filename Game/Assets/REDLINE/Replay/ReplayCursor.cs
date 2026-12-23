using System;
using Redline.Core;
using Redline.Data;

namespace Redline.Replay
{
    /// <summary>Reads a replay at any moment and interpolates between frames. Forward playback costs O(1).</summary>
    public sealed class ReplayCursor
    {
        /// <summary>A faster change of position is a reset of the car, not movement, and is not interpolated.</summary>
        private const float TeleportSpeed = 200f;

        private readonly ReplayData _data;
        private int _index;

        public ReplayCursor(ReplayData data) => _data = data ?? throw new ArgumentNullException(nameof(data));

        /// <param name="time">Clamped to the recorded range.</param>
        public ReplayState At(float time)
        {
            time = MathUtil.Clamp(MathUtil.Finite(time), 0f, _data.Duration);
            _index = Find(time);
            if (_index == _data.FrameCount - 1)
            {
                return _data[_index].State;
            }

            ref readonly ReplayFrame from = ref _data[_index];
            ref readonly ReplayFrame to = ref _data[_index + 1];
            float span = to.Time - from.Time;
            float t = span > 0f ? MathUtil.Clamp01((time - from.Time) / span) : 1f;
            return Interpolate(from.State, to.State, t, span);
        }

        /// <summary>Last frame that is not later than the given time.</summary>
        private int Find(float time)
        {
            int last = _data.FrameCount - 1;
            if (_data[_index].Time <= time)
            {
                for (int step = 0; step < 4; step++)
                {
                    if (_index == last || _data[_index + 1].Time > time)
                    {
                        return _index;
                    }

                    _index++;
                }
            }

            int low = 0;
            int high = last;
            while (low < high)
            {
                int middle = (low + high + 1) / 2;
                if (_data[middle].Time <= time)
                {
                    low = middle;
                }
                else
                {
                    high = middle - 1;
                }
            }

            return low;
        }

        private static ReplayState Interpolate(in ReplayState a, in ReplayState b, float t, float seconds)
        {
            float dx = b.X - a.X;
            float dy = b.Y - a.Y;
            float dz = b.Z - a.Z;
            float limit = TeleportSpeed * seconds;
            if ((dx * dx) + (dy * dy) + (dz * dz) > limit * limit)
            {
                return t < 1f ? a : b;
            }

            // Gear and other steps keep the earlier value until the next frame.
            ReplayState result = t < 1f ? a : b;
            result.X = a.X + (dx * t);
            result.Y = a.Y + (dy * t);
            result.Z = a.Z + (dz * t);
            result.SpeedKmh = MathUtil.Lerp(a.SpeedKmh, b.SpeedKmh, t);
            result.Rpm = MathUtil.Lerp(a.Rpm, b.Rpm, t);
            result.DriftAngle = MathUtil.Lerp(a.DriftAngle, b.DriftAngle, t);
            result.Steering = MathUtil.Lerp(a.Steering, b.Steering, t);
            result.Throttle = MathUtil.Lerp(a.Throttle, b.Throttle, t);
            result.Brake = MathUtil.Lerp(a.Brake, b.Brake, t);
            result.Handbrake = MathUtil.Lerp(a.Handbrake, b.Handbrake, t);
            Rotate(a, b, t, ref result);
            return result;
        }

        /// <summary>Normalized linear interpolation along the shorter arc. Exact enough for neighbouring frames.</summary>
        private static void Rotate(in ReplayState a, in ReplayState b, float t, ref ReplayState result)
        {
            float dot = (a.RotationX * b.RotationX) + (a.RotationY * b.RotationY) + (a.RotationZ * b.RotationZ)
                + (a.RotationW * b.RotationW);
            float sign = dot < 0f ? -1f : 1f;
            float x = MathUtil.Lerp(a.RotationX, b.RotationX * sign, t);
            float y = MathUtil.Lerp(a.RotationY, b.RotationY * sign, t);
            float z = MathUtil.Lerp(a.RotationZ, b.RotationZ * sign, t);
            float w = MathUtil.Lerp(a.RotationW, b.RotationW * sign, t);
            float length = (float)Math.Sqrt((x * x) + (y * y) + (z * z) + (w * w));
            if (length < 1e-6f)
            {
                return;
            }

            result.RotationX = x / length;
            result.RotationY = y / length;
            result.RotationZ = z / length;
            result.RotationW = w / length;
        }
    }
}
