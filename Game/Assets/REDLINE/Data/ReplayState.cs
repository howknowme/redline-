namespace Redline.Data
{
    /// <summary>Everything needed to show a car at one moment: pose, visible controls and dashboard values.</summary>
    public struct ReplayState
    {
        /// <summary>World position in meters.</summary>
        public float X, Y, Z;
        /// <summary>World rotation as a unit quaternion.</summary>
        public float RotationX, RotationY, RotationZ, RotationW;
        public float SpeedKmh;
        public float Rpm;
        /// <summary>Signed degrees between heading and velocity.</summary>
        public float DriftAngle;
        /// <summary>-1 full left, 1 full right.</summary>
        public float Steering;
        public float Throttle;
        public float Brake;
        public float Handbrake;
        /// <summary>-1 reverse, 0 neutral, 1..n forward.</summary>
        public int Gear;
    }
}
