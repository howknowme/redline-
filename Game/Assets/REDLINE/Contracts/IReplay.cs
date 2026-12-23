using Redline.Data;

namespace Redline.Contracts
{
    /// <summary>Car that can be recorded. Implemented together with the vehicle.</summary>
    public interface IReplaySource
    {
        bool IsAvailable { get; }
        void Capture(out ReplayState state);
    }

    /// <summary>Car that repeats a recording: the ghost or the player's own model during a replay. It has no physics.</summary>
    public interface IReplayTarget
    {
        bool IsAvailable { get; }
        void Apply(in ReplayState state);
        void SetVisible(bool visible);
    }
}
