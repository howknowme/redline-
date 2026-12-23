using System.Collections.Generic;
using NUnit.Framework;
using Redline.Input.Model;

namespace Redline.Tests
{
    public sealed class InputModelTests
    {
        [TestCase(ActionIds.Throttle, "<Keyboard>/w")]
        [TestCase(ActionIds.Brake, "<Keyboard>/s")]
        [TestCase(ActionIds.SteerLeft, "<Keyboard>/a")]
        [TestCase(ActionIds.SteerRight, "<Keyboard>/d")]
        [TestCase(ActionIds.Handbrake, "<Keyboard>/space")]
        [TestCase(ActionIds.Clutch, "<Keyboard>/leftShift")]
        [TestCase(ActionIds.ShiftDown, "<Keyboard>/q")]
        [TestCase(ActionIds.ShiftUp, "<Keyboard>/e")]
        [TestCase(ActionIds.Camera, "<Keyboard>/c")]
        [TestCase(ActionIds.Recover, "<Keyboard>/r")]
        [TestCase(ActionIds.Headlights, "<Keyboard>/f")]
        [TestCase(ActionIds.ToggleHud, "<Keyboard>/h")]
        [TestCase(ActionIds.PhotoMode, "<Keyboard>/p")]
        [TestCase(ActionIds.Pause, "<Keyboard>/escape")]
        [TestCase(ActionIds.Telemetry, "<Keyboard>/f3")]
        public void DefaultKeysMatchSpecification(string actionId, string path)
        {
            foreach (ActionDefinition action in ActionCatalog.Actions)
            {
                if (action.Id == actionId)
                {
                    Assert.That(action.Keyboard, Is.EqualTo(path));
                    return;
                }
            }

            Assert.Fail("Missing action " + actionId);
        }

        [Test]
        public void DefaultsHaveNoConflicts()
        {
            var entries = new List<BindingEntry>(BindingConflicts.Defaults());
            foreach (BindingEntry entry in entries)
            {
                bool found = BindingConflicts.TryFind(entries, entry.Map, entry.ActionId, entry.Path, out BindingEntry other);
                Assert.That(found, Is.False, entry.ActionId + " conflicts with " + other.ActionId);
            }
        }

        [Test]
        public void ConflictIsFoundInSameAndGlobalMapOnly()
        {
            var entries = new List<BindingEntry>(BindingConflicts.Defaults());
            Assert.That(BindingConflicts.TryFind(entries, ActionMaps.Gameplay, ActionIds.Camera, "<keyboard>/W", out BindingEntry gameplay), Is.True);
            Assert.That(gameplay.ActionId, Is.EqualTo(ActionIds.Throttle));
            Assert.That(BindingConflicts.TryFind(entries, ActionMaps.Gameplay, ActionIds.Camera, "<Keyboard>/f3", out BindingEntry global), Is.True);
            Assert.That(global.Map, Is.EqualTo(ActionMaps.Global));
            Assert.That(BindingConflicts.TryFind(entries, ActionMaps.Gameplay, ActionIds.Camera, "<Keyboard>/enter", out _), Is.False);
            Assert.That(BindingConflicts.TryFind(entries, ActionMaps.Gameplay, ActionIds.Throttle, "<Keyboard>/w", out _), Is.False);
        }

        [Test]
        public void OverridesRoundTripAndIgnoreGarbage()
        {
            var map = new BindingOverrideMap();
            map.Set(ActionIds.Throttle, ActionCatalog.KeyboardGroup, "<Keyboard>/upArrow");
            map.Set(ActionIds.Camera, ActionCatalog.GamepadGroup, "<Gamepad>/dpad/left");
            string text = map.Serialize();
            BindingOverrideMap parsed = BindingOverrideMap.Parse(text + ";broken;x|y;Nitro|Gamepad=<Gamepad>/start;Throttle|Gamepad=oops;|=;"
                + "Telemetry|KeyboardMouse=<Keyboard>/k");
            Assert.That(parsed.Count, Is.EqualTo(2));
            Assert.That(parsed.Serialize(), Is.EqualTo(text));
            Assert.That(BindingOverrideMap.Parse(null).Count, Is.Zero);
        }

        [Test]
        public void DeadZoneIsContinuous()
        {
            Assert.That(AxisProcessor.Signed(0.1f, 0.12f, 1f, 1f), Is.Zero);
            Assert.That(AxisProcessor.Signed(0.1201f, 0.12f, 1f, 1f), Is.EqualTo(0f).Within(0.001f));
            Assert.That(AxisProcessor.Signed(1f, 0.12f, 1f, 1f), Is.EqualTo(1f));
            Assert.That(AxisProcessor.Signed(-1f, 0.12f, 2f, 1f), Is.EqualTo(-1f));
            Assert.That(AxisProcessor.Signed(float.NaN, 0.12f, 1f, 1f), Is.Zero);
            Assert.That(AxisProcessor.Unsigned(5f, 0.05f), Is.EqualTo(1f));
        }

        [Test]
        public void SensitivityNeverExceedsFullLock() =>
            Assert.That(AxisProcessor.Signed(0.8f, 0f, 1f, 3f), Is.EqualTo(1f));

        [Test]
        public void KeyboardSteeringIsFrameRateIndependent()
        {
            var slow = new KeyboardSteering();
            var fast = new KeyboardSteering();
            for (int i = 0; i < 6; i++)
            {
                slow.Tick(1f, 1f, 1f / 30f);
            }

            for (int i = 0; i < 24; i++)
            {
                fast.Tick(1f, 1f, 1f / 120f);
            }

            Assert.That(slow.Value, Is.EqualTo(fast.Value).Within(1e-4f));
            Assert.That(slow.Value, Is.InRange(0.1f, 0.99f));
            for (int i = 0; i < 60; i++)
            {
                slow.Tick(0f, 1f, 1f / 60f);
            }

            Assert.That(slow.Value, Is.Zero);
        }

        [Test]
        public void WheelRangeIsMapped()
        {
            Assert.That(AxisProcessor.Wheel(0.5f, 900f, 540f), Is.EqualTo(0.8333f).Within(1e-3f));
            Assert.That(AxisProcessor.Wheel(1f, 900f, 540f), Is.EqualTo(1f));
        }
    }
}
