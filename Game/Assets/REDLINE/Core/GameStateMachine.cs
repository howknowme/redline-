using System;

namespace Redline.Core
{
    public enum GameState { Boot = 0, MainMenu, Garage, Settings, Race, Paused, PhotoMode, Results }

    /// <summary>Single authority over which screen flow step is active. Rejects impossible jumps.</summary>
    public sealed class GameStateMachine
    {
        private GameState _settingsOrigin = GameState.MainMenu;

        public GameState Current { get; private set; } = GameState.Boot;

        /// <summary>Arguments: previous state, new state.</summary>
        public event Action<GameState, GameState>? Changed;

        public bool CanGo(GameState next)
        {
            switch (Current)
            {
                case GameState.Boot:
                    return next == GameState.MainMenu;
                case GameState.MainMenu:
                    return next == GameState.Garage || next == GameState.Settings || next == GameState.Race;
                case GameState.Garage:
                    return next == GameState.MainMenu;
                case GameState.Settings:
                    return next == _settingsOrigin;
                case GameState.Race:
                    return next == GameState.Paused || next == GameState.PhotoMode || next == GameState.Results;
                case GameState.Paused:
                    return next == GameState.Race || next == GameState.Settings || next == GameState.Results
                        || next == GameState.MainMenu;
                case GameState.PhotoMode:
                    return next == GameState.Race;
                case GameState.Results:
                    return next == GameState.Race || next == GameState.Garage || next == GameState.MainMenu;
                default:
                    return false;
            }
        }

        public bool TryGo(GameState next)
        {
            if (!CanGo(next))
            {
                return false;
            }

            GameState previous = Current;
            if (next == GameState.Settings)
            {
                _settingsOrigin = previous;
            }

            Current = next;
            Changed?.Invoke(previous, next);
            return true;
        }

        /// <summary>State that Cancel leads to, or null when the current state has no parent.</summary>
        public GameState? BackTarget
        {
            get
            {
                switch (Current)
                {
                    case GameState.Garage:
                    case GameState.Results:
                        return GameState.MainMenu;
                    case GameState.Settings:
                        return _settingsOrigin;
                    case GameState.Paused:
                    case GameState.PhotoMode:
                        return GameState.Race;
                    default:
                        return null;
                }
            }
        }
    }
}
