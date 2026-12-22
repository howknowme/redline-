using System;

namespace Redline.Input.Model
{
    public enum RebindOutcome { Completed, Cancelled, Conflict }

    public readonly struct RebindResult
    {
        public RebindResult(RebindOutcome outcome, string actionId, string conflictActionId, string newPath)
        {
            Outcome = outcome;
            ActionId = actionId;
            ConflictActionId = conflictActionId;
            NewPath = newPath;
        }

        public RebindOutcome Outcome { get; }
        public string ActionId { get; }
        public string ConflictActionId { get; }
        public string NewPath { get; }
    }

    /// <summary>What the controls screen needs from the input backend.</summary>
    public interface IBindingService
    {
        bool IsListening { get; }
        /// <summary>Raised after any binding change.</summary>
        event Action BindingsChanged;
        /// <summary>Human-readable control name, or an empty string when nothing is bound.</summary>
        string GetDisplayName(string actionId, string group);
        /// <summary>Waits for a control. On conflict nothing changes until <see cref="ResolveConflict"/>.</summary>
        void StartRebind(string actionId, string group, Action<RebindResult> completed);
        void CancelRebind();
        /// <summary>Gives the control to the new action; the previous owner receives the old control in exchange.</summary>
        void ResolveConflict(in RebindResult conflict, string group);
        string ExportOverrides();
        void ImportOverrides(string json);
    }
}
