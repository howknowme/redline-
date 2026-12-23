using NUnit.Framework;
using Redline.Audio.Model;
using Redline.Core.Motion;

namespace Redline.Tests
{
    public sealed class AudioModelTests
    {
        private static readonly float[] Centers = { 1500f, 3500f, 6500f };

        private static VehicleAudioInput Input(float speed = 100f, float rpm = 6000f, float throttle = 1f, float angle = 0f) =>
            new VehicleAudioInput(speed, rpm, 8000f, throttle, angle);

        private static void Run(VehicleAudioModel model, VehicleAudioInput input, float seconds, int fps = 60)
        {
            for (int i = 0; i < seconds * fps; i++)
            {
                model.Tick(input, 1f / fps);
            }
        }

        [Test]
        public void CrossfadeKeepsConstantPower()
        {
            var gains = new float[3];
            for (float rpm = 0f; rpm <= 9000f; rpm += 50f)
            {
                LayerBlend.Crossfade(Centers, rpm, gains);
                float power = (gains[0] * gains[0]) + (gains[1] * gains[1]) + (gains[2] * gains[2]);
                Assert.That(power, Is.EqualTo(1f).Within(0.001f), "rpm " + rpm);
            }

            LayerBlend.Crossfade(Centers, 3500f, gains);
            Assert.That(gains[1], Is.EqualTo(1f));
            Assert.DoesNotThrow(() => LayerBlend.Crossfade(new float[0], 1f, new float[0]));
        }

        [Test]
        public void LoadAndCoastRecordingsSwapWithTheThrottle()
        {
            var model = new VehicleAudioModel();
            Run(model, Input(throttle: 1f), 1f);
            Assert.That(model.LoadGain, Is.GreaterThan(0.99f));
            Assert.That(model.CoastGain, Is.LessThan(0.05f));
            model.Tick(Input(throttle: 0f), 1f / 60f);
            Assert.That(model.CoastGain, Is.LessThan(0.6f), "The change must not be a step.");
            Run(model, Input(throttle: 0f), 1f);
            Assert.That(model.CoastGain, Is.GreaterThan(0.99f));
        }

        [Test]
        public void BlowOffSoundsOnceAfterBoost()
        {
            var model = new VehicleAudioModel();
            model.Tick(Input(throttle: 0f), 0.02f);
            Assert.That(model.BlowOff, Is.False);
            Run(model, Input(), 3f);
            int count = 0;
            for (int i = 0; i < 120; i++)
            {
                model.Tick(Input(throttle: 0f), 1f / 60f);
                count += model.BlowOff ? 1 : 0;
            }

            Assert.That(count, Is.EqualTo(1));
        }

        [Test]
        public void TyresNeedAngleAndSpeed()
        {
            var model = new VehicleAudioModel();
            Run(model, Input(speed: 0f, angle: 60f), 1f);
            Assert.That(model.TyreGain, Is.LessThan(0.01f));
            Run(model, Input(speed: 90f, angle: -40f), 1f);
            Assert.That(model.TyreGain, Is.GreaterThan(0.95f));
        }

        [Test]
        public void BrokenTelemetryStaysFinite()
        {
            var model = new VehicleAudioModel();
            model.Tick(new VehicleAudioInput(float.NaN, float.PositiveInfinity, 0f, float.NaN, float.NaN), 0.016f);
            foreach (float value in new[] { model.Rpm, model.LoadGain, model.Boost, model.TyreGain, model.WindGain, model.WindPitch })
            {
                Assert.That(float.IsNaN(value) || float.IsInfinity(value), Is.False);
            }
        }

        [Test]
        public void SmoothingDoesNotDependOnFrameRate()
        {
            var slow = new SmoothedValue();
            var fast = new SmoothedValue();
            slow.Tick(0f, 10f, 0f);
            fast.Tick(0f, 10f, 0f);
            for (int i = 0; i < 30; i++)
            {
                slow.Tick(100f, 10f, 1f / 30f / 10f);
            }

            for (int i = 0; i < 240; i++)
            {
                fast.Tick(100f, 10f, 1f / 240f / 10f);
            }

            Assert.That(slow.Value, Is.EqualTo(fast.Value).Within(0.05f));
            slow.Reset();
            Assert.That(slow.Tick(7f, 10f, 0.01f), Is.EqualTo(7f), "The first value after a reset is taken at once.");
        }
    }
}
