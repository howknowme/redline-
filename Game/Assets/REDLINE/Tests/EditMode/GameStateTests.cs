using System;
using System.Collections.Generic;
using NUnit.Framework;
using Redline.Core;
using Redline.Core.Motion;

namespace Redline.Tests
{
    public sealed class GameStateTests
    {
        private static GameStateMachine At(params GameState[] path)
        {
            var machine = new GameStateMachine();
            foreach (GameState state in path)
            {
                Assert.That(machine.TryGo(state), Is.True, "Path step " + state);
            }

            return machine;
        }

        [Test]
        public void FullRunCycleIsReachable() => At(GameState.MainMenu, GameState.Race, GameState.Paused, GameState.Race,
            GameState.PhotoMode, GameState.Race, GameState.Results, GameState.Race, GameState.Results, GameState.Garage,
            GameState.MainMenu);

        [Test]
        public void DevicesReturnToSettingsAndKeepTheirOrigin()
        {
            GameStateMachine machine = At(GameState.MainMenu, GameState.Race, GameState.Paused, GameState.Settings,
                GameState.Devices);
            Assert.That(machine.BackTarget, Is.EqualTo(GameState.Settings));
            machine.TryGo(GameState.Settings);
            Assert.That(machine.BackTarget, Is.EqualTo(GameState.Paused));
        }

        [Test]
        public void LoadingLeadsToTheRaceOrBack()
        {
            Assert.That(At(GameState.MainMenu, GameState.Loading).CanGo(GameState.Race), Is.True);
            Assert.That(At(GameState.MainMenu, GameState.Loading).BackTarget, Is.EqualTo(GameState.MainMenu));
        }

        [TestCase(GameState.Results)]
        [TestCase(GameState.Paused)]
        [TestCase(GameState.PhotoMode)]
        [TestCase(GameState.MainMenu)]
        [TestCase(GameState.Boot)]
        public void ImpossibleJumpFromMenuIsRejected(GameState target)
        {
            GameStateMachine machine = At(GameState.MainMenu);
            int events = 0;
            machine.Changed += (_, __) => events++;
            Assert.That(machine.TryGo(target), Is.False);
            Assert.That(machine.Current, Is.EqualTo(GameState.MainMenu));
            Assert.That(events, Is.Zero);
        }

        [Test]
        public void SettingsReturnToTheirOrigin()
        {
            GameStateMachine fromMenu = At(GameState.MainMenu, GameState.Settings);
            Assert.That(fromMenu.BackTarget, Is.EqualTo(GameState.MainMenu));
            Assert.That(fromMenu.CanGo(GameState.Paused), Is.False);

            GameStateMachine fromPause = At(GameState.MainMenu, GameState.Race, GameState.Paused, GameState.Settings);
            Assert.That(fromPause.BackTarget, Is.EqualTo(GameState.Paused));
            Assert.That(fromPause.CanGo(GameState.MainMenu), Is.False);
        }

        [Test]
        public void EveryBackTargetIsAllowed()
        {
            foreach (GameStateMachine machine in new[]
            {
                At(GameState.MainMenu, GameState.Garage),
                At(GameState.MainMenu, GameState.Records),
                At(GameState.MainMenu, GameState.Loading),
                At(GameState.MainMenu, GameState.Settings, GameState.Devices),
                At(GameState.MainMenu, GameState.Settings),
                At(GameState.MainMenu, GameState.Race, GameState.Paused),
                At(GameState.MainMenu, GameState.Race, GameState.PhotoMode),
                At(GameState.MainMenu, GameState.Race, GameState.Results),
            })
            {
                Assert.That(machine.BackTarget, Is.Not.Null);
                Assert.That(machine.TryGo(machine.BackTarget.Value), Is.True);
            }
        }

        [Test]
        public void ChangedReportsBothStates()
        {
            var log = new List<string>();
            var machine = new GameStateMachine();
            machine.Changed += (from, to) => log.Add(from + ">" + to);
            machine.TryGo(GameState.MainMenu);
            machine.TryGo(GameState.Garage);
            Assert.That(log, Is.EqualTo(new[] { "Boot>MainMenu", "MainMenu>Garage" }));
        }
    }

    public sealed class MotionTests
    {
        [Test]
        public void EasingStartsAtZeroAndEndsAtOne()
        {
            foreach (Ease ease in (Ease[])Enum.GetValues(typeof(Ease)))
            {
                Assert.That(Easing.Evaluate(ease, 0f), Is.EqualTo(0f).Within(1e-5f), ease.ToString());
                Assert.That(Easing.Evaluate(ease, 1f), Is.EqualTo(1f).Within(1e-5f), ease.ToString());
                Assert.That(Easing.Evaluate(ease, 5f), Is.EqualTo(1f).Within(1e-5f), ease.ToString());
            }
        }

        [Test]
        public void TweenRetargetsFromCurrentValue()
        {
            var tween = new FloatTween(0f);
            tween.To(1f, 0.2f, Ease.Linear);
            tween.Tick(0.1f);
            Assert.That(tween.Value, Is.EqualTo(0.5f).Within(1e-4f));
            tween.To(0f, 0.2f, Ease.Linear);
            Assert.That(tween.Value, Is.EqualTo(0.5f).Within(1e-4f));
            tween.Tick(1f);
            Assert.That(tween.Value, Is.Zero);
            Assert.That(tween.IsRunning, Is.False);
        }

        [Test]
        public void ZeroDurationJumpsToTarget()
        {
            var tween = new FloatTween(0f);
            tween.To(3f, 0f, Ease.OutBack);
            Assert.That(tween.Value, Is.EqualTo(3f));
            Assert.That(tween.IsRunning, Is.False);
        }

        [TestCase(-3.04f, -8f, 0f, 0.1f, -3f)]
        [TestCase(99f, 0f, 1f, 0.05f, 1f)]
        [TestCase(0.33f, 0f, 1f, 0.05f, 0.35f)]
        public void SnapFollowsGrid(float value, float min, float max, float step, float expected) =>
            Assert.That(MathUtil.Snap(value, min, max, step), Is.EqualTo(expected).Within(1e-5f));
    }
}
