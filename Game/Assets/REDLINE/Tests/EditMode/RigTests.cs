using System;
using NUnit.Framework;
using Redline.Data;
using Redline.Input.Model;

namespace Redline.Tests
{
    /// <summary>Uses invented readings. Real wheels and pedals are not covered by these tests.</summary>
    public sealed class RigTests
    {
        private static AxisReading[] Read(float wheel, float throttle, float brake) => new[]
        {
            new AxisReading("Wheel", "x", wheel), new AxisReading("Pedals", "z", throttle), new AxisReading("Pedals", "rz", brake),
        };

        private static AxisAssignment Axis(AxisRole role, float low, float high, string control = "z", string device = "Pedals",
            float center = 0f) =>
            new AxisAssignment { Role = role, Device = device, Control = control, Low = low, Center = center, High = high };

        [Test]
        public void InvertedPedalIsFoundAndCalibrated()
        {
            var capture = new AxisCapture(AxisRole.Throttle);
            Assert.That(capture.Confirm(Read(0f, 1f, 1f)), Is.EqualTo(CaptureStep.Full));
            // The wheel shook a little while the pedal was pressed.
            Assert.That(capture.Confirm(Read(0.05f, -1f, 0.9f)), Is.EqualTo(CaptureStep.Done));
            AxisAssignment axis = capture.Result;
            Assert.That(axis.Control, Is.EqualTo("z"));
            Assert.That(AxisCalibration.Pedal(axis, 1f), Is.Zero);
            Assert.That(AxisCalibration.Pedal(axis, 0f), Is.EqualTo(0.5f).Within(0.001f));
            Assert.That(AxisCalibration.Pedal(axis, -1f), Is.EqualTo(1f));
            Assert.That(AxisCalibration.Pedal(axis, float.NaN), Is.Zero);
        }

        [Test]
        public void SteeringUsesBothSidesOfItsCenter()
        {
            var capture = new AxisCapture(AxisRole.Steering);
            capture.Confirm(Read(0.1f, 1f, 1f));
            Assert.That(capture.Confirm(Read(-0.9f, 1f, 1f)), Is.EqualTo(CaptureStep.OtherSide));
            Assert.That(capture.Confirm(Read(0.8f, 1f, 1f)), Is.EqualTo(CaptureStep.Done));
            Assert.That(AxisCalibration.Wheel(capture.Result, -0.9f), Is.EqualTo(-1f));
            Assert.That(AxisCalibration.Wheel(capture.Result, 0.1f), Is.Zero);
            Assert.That(AxisCalibration.Wheel(capture.Result, 0.45f), Is.EqualTo(0.5f).Within(0.001f));
            Assert.That(AxisCalibration.Wheel(capture.Result, 5f), Is.EqualTo(1f));
        }

        [Test]
        public void InvertedSteeringKeepsLeftAndRight()
        {
            AxisAssignment axis = Axis(AxisRole.Steering, 1f, -1f, "x", "Wheel");
            Assert.That(AxisCalibration.IsValid(axis), Is.True);
            Assert.That(AxisCalibration.Wheel(axis, 0.5f), Is.EqualTo(-0.5f).Within(0.001f));
            Assert.That(AxisCalibration.Wheel(axis, -0.5f), Is.EqualTo(0.5f).Within(0.001f));
        }

        [Test]
        public void CalibrationFailsWithoutMovementOrDevice()
        {
            var still = new AxisCapture(AxisRole.Brake);
            still.Confirm(Read(0f, 1f, 1f));
            Assert.That(still.Confirm(Read(0f, 1f, 0.95f)), Is.EqualTo(CaptureStep.Failed));
            Assert.That(new AxisCapture(AxisRole.Brake).Confirm(Array.Empty<AxisReading>()), Is.EqualTo(CaptureStep.Failed));

            var sameSide = new AxisCapture(AxisRole.Steering);
            sameSide.Confirm(Read(0f, 1f, 1f));
            sameSide.Confirm(Read(-0.9f, 1f, 1f));
            Assert.That(sameSide.Confirm(Read(-0.5f, 1f, 1f)), Is.EqualTo(CaptureStep.Failed));
            Assert.That(sameSide.Result, Is.Null);
        }

        [Test]
        public void ShifterIgnoresContactBounceAndReturnsToNeutral()
        {
            var shifter = new HPatternShifter();
            Assert.That(shifter.Tick(2, 0.01f), Is.False);
            Assert.That(shifter.Tick(0, 0.01f), Is.False);
            Assert.That(shifter.Tick(2, 0.01f), Is.False);
            Assert.That(shifter.Tick(2, 0.02f), Is.False);
            Assert.That(shifter.Tick(2, 0.02f), Is.True);
            Assert.That(shifter.Gear, Is.EqualTo(2));
            shifter.Tick(0, 0.02f);
            Assert.That(shifter.Tick(0, 0.04f), Is.True);
            Assert.That(shifter.Gear, Is.Zero);
            Assert.That(shifter.Tick(0, 1f), Is.False);
            shifter.Reset();
            Assert.That(shifter.Tick(0, 0.04f), Is.True, "After a restart the lever position is reported again.");
        }

        [TestCase(RigButton.GearReverse, -1)]
        [TestCase(RigButton.Gear1, 1)]
        [TestCase(RigButton.Gear7, 7)]
        [TestCase(RigButton.ShiftUp, null)]
        public void ShifterButtonsMapToGears(RigButton button, int? gear) =>
            Assert.That(HPatternShifter.GearOf(button), Is.EqualTo(gear));

        [Test]
        public void OnePhysicalControlHasOneRole()
        {
            var profiles = new DeviceProfiles(new DeviceData());
            int changes = 0;
            profiles.Changed += () => changes++;
            profiles.SetAxis(Axis(AxisRole.Throttle, 0f, 1f));
            profiles.SetAxis(Axis(AxisRole.Brake, 0f, 1f));
            Assert.That(profiles.FindAxis(AxisRole.Throttle), Is.Null);
            Assert.That(profiles.FindAxis(AxisRole.Brake), Is.Not.Null);
            profiles.SetButton(RigButton.Gear1, "Shifter", "button1");
            profiles.SetButton(RigButton.Gear2, "Shifter", "button1");
            Assert.That(profiles.FindButton(RigButton.Gear1), Is.Null);
            Assert.That(changes, Is.EqualTo(4));
            Assert.Throws<ArgumentException>(() => profiles.SetAxis(Axis(AxisRole.Clutch, 0.5f, 0.5f)));
        }

        [Test]
        public void ProfileFollowsConnectedDevices()
        {
            var profiles = new DeviceProfiles(new DeviceData());
            profiles.SetAxis(Axis(AxisRole.Throttle, 0f, 1f, "z", "Old pedals"));
            profiles.Create();
            profiles.SetAxis(Axis(AxisRole.Throttle, 0f, 1f, "z", "New pedals"));
            DeviceProfile second = profiles.Active;

            profiles.SelectFor(new[] { "Old pedals" });
            Assert.That(profiles.Active, Is.Not.SameAs(second));
            profiles.SelectFor(Array.Empty<string>());
            Assert.That(profiles.Active, Is.Not.SameAs(second), "Nothing fits, so the choice stays.");
            profiles.SelectFor(new[] { "New pedals", "Old pedals" });
            Assert.That(profiles.Active, Is.Not.SameAs(second), "The active profile fits.");
            profiles.SelectFor(new[] { "New pedals" });
            Assert.That(profiles.Active, Is.SameAs(second));

            profiles.DeleteActive();
            Assert.That(profiles.All, Has.Count.EqualTo(1));
            Assert.That(profiles.CanDelete, Is.False);
        }

        [Test]
        public void DamagedProfilesAreRepaired()
        {
            var data = new DeviceData { ActiveProfileId = "gone" };
            data.Profiles.Add(null);
            data.Profiles.Add(new DeviceProfile { Id = "rig1", WheelDegrees = 99999, Buttons = null });
            data.Profiles.Add(new DeviceProfile { Id = "rig1" });
            data.Profiles[1].Axes.Add(Axis(AxisRole.Brake, float.NaN, 1f));
            data.Profiles[1].Axes.Add(Axis(AxisRole.Throttle, 0f, 1f));
            data.Profiles[1].Axes.Add(Axis(AxisRole.Throttle, 0f, 1f, "rz"));
            DeviceProfiles.Sanitize(data);
            Assert.That(data.Profiles, Has.Count.EqualTo(2));
            Assert.That(data.Profiles[0].Id, Is.Not.EqualTo(data.Profiles[1].Id));
            Assert.That(data.ActiveProfileId, Is.EqualTo(data.Profiles[0].Id));
            Assert.That(data.Profiles[0].Axes, Has.Count.EqualTo(1));
            Assert.That(data.Profiles[0].WheelDegrees, Is.EqualTo(DeviceProfiles.MaxWheelDegrees));
        }
    }
}
