namespace Redline.Data
{
    /// <summary>Ready-made drift metrics produced by the (future) vehicle simulation.</summary>
    public readonly struct DriftSample
    {
        public DriftSample(float speedKmh, float driftAngle, float driftDuration, CollisionState collision,
            float proximity, TransitionState transition, float checkpointProgress)
        {
            SpeedKmh = speedKmh;
            DriftAngle = driftAngle;
            DriftDuration = driftDuration;
            Collision = collision;
            Proximity = proximity;
            Transition = transition;
            CheckpointProgress = checkpointProgress;
        }

        public float SpeedKmh { get; }
        /// <summary>Signed degrees between heading and velocity.</summary>
        public float DriftAngle { get; }
        /// <summary>Seconds since the current slide started.</summary>
        public float DriftDuration { get; }
        public CollisionState Collision { get; }
        /// <summary>0 = far from walls and clipping points, 1 = touching distance.</summary>
        public float Proximity { get; }
        public TransitionState Transition { get; }
        /// <summary>Cumulative laps: 0.5 is half a lap, 1.25 is a quarter into the second lap.</summary>
        public float CheckpointProgress { get; }
    }

    public readonly struct VehicleControls
    {
        public VehicleControls(float throttle, float brake, float steering, float clutch, float handbrake)
        {
            Throttle = throttle;
            Brake = brake;
            Steering = steering;
            Clutch = clutch;
            Handbrake = handbrake;
        }

        public float Throttle { get; }
        public float Brake { get; }
        /// <summary>-1 full left, 1 full right.</summary>
        public float Steering { get; }
        public float Clutch { get; }
        /// <summary>0 released, 1 fully pulled. A key or a button gives only these two values.</summary>
        public float Handbrake { get; }
    }

    public readonly struct ScoreSnapshot
    {
        public ScoreSnapshot(long total, long chain, int multiplier, float comboTime01, bool isDrifting, bool isFarmLimited)
        {
            Total = total;
            Chain = chain;
            Multiplier = multiplier;
            ComboTime01 = comboTime01;
            IsDrifting = isDrifting;
            IsFarmLimited = isFarmLimited;
        }

        /// <summary>Banked points.</summary>
        public long Total { get; }
        /// <summary>Points of the active combo before the multiplier.</summary>
        public long Chain { get; }
        public int Multiplier { get; }
        public float ComboTime01 { get; }
        public bool IsDrifting { get; }
        public bool IsFarmLimited { get; }
        public bool HasCombo => ComboTime01 > 0f;
    }

    public readonly struct DisplayResolution : System.IEquatable<DisplayResolution>
    {
        public DisplayResolution(int width, int height)
        {
            Width = width;
            Height = height;
        }

        public int Width { get; }
        public int Height { get; }

        public bool Equals(DisplayResolution other) => Width == other.Width && Height == other.Height;
        public override bool Equals(object? obj) => obj is DisplayResolution other && Equals(other);
        public override int GetHashCode() => (Width * 397) ^ Height;
        public override string ToString() => Width + " × " + Height;
    }

    /// <summary>Point of the track outline in any consistent planar unit.</summary>
    public readonly struct TrackPoint
    {
        public TrackPoint(float x, float y)
        {
            X = x;
            Y = y;
        }

        public float X { get; }
        public float Y { get; }
    }
}
