using System;
using System.Collections.Generic;
using NUnit.Framework;
using Redline.Data;
using Redline.Garage;

namespace Redline.Tests
{
    public sealed class GarageTests
    {
        private GarageService _garage;

        [SetUp]
        public void SetUp() => _garage = new GarageService(new GarageData());

        [Test]
        public void CatalogDefaultsAreValid()
        {
            foreach (TuningParameter parameter in TuningCatalog.Parameters)
            {
                Assert.That(parameter.Limit(parameter.DefaultValue), Is.EqualTo(parameter.DefaultValue).Within(1e-4f), parameter.Id);
            }

            foreach (string preset in TuningCatalog.BuiltInPresets)
            {
                VehicleSetup setup = TuningCatalog.CreatePreset(preset);
                foreach (TuningParameter parameter in TuningCatalog.Parameters)
                {
                    float value = setup.Parameters[parameter.Id];
                    Assert.That(parameter.Limit(value), Is.EqualTo(value).Within(1e-4f), preset + "/" + parameter.Id);
                }

                Assert.That(TuningCatalog.HasValidGearOrder(setup), Is.True, preset);
            }
        }

        [TestCase("camber_front", -20f, -8f)]
        [TestCase("camber_front", 5f, 0f)]
        [TestCase("ride_height", 85.4f, 85f)]
        [TestCase("steering_angle", float.NaN, 56f)]
        public void ValuesAreLimited(string id, float value, float expected) =>
            Assert.That(_garage.SetParameter(id, value), Is.EqualTo(expected).Within(1e-4f));

        [Test]
        public void UnknownParameterIsRejected() =>
            Assert.Throws<ArgumentException>(() => _garage.SetParameter("nitro", 1f));

        [Test]
        public void GearCannotPassItsNeighbours()
        {
            _garage.SetParameter("gear_3", 4.4f);
            Assert.That(_garage.Draft.Parameters["gear_3"], Is.EqualTo(1.85f).Within(1e-3f));
            _garage.SetParameter("gear_3", 0.5f);
            Assert.That(_garage.Draft.Parameters["gear_3"], Is.EqualTo(1.05f).Within(1e-3f));
            Assert.That(TuningCatalog.HasValidGearOrder(_garage.Draft), Is.True);
        }

        [Test]
        public void ApplyStoresDraftAndRaisesEvent()
        {
            VehicleSetup applied = null;
            _garage.SetupApplied += s => applied = s;
            _garage.SetParameter("ride_height", 70f);
            _garage.SetBodyColor("red");
            Assert.That(_garage.IsDirty, Is.True);
            Assert.That(_garage.Applied.Parameters["ride_height"], Is.EqualTo(85f));
            _garage.Apply();
            Assert.That(applied.Parameters["ride_height"], Is.EqualTo(70f));
            Assert.That(applied.BodyColor, Is.EqualTo("red"));
            Assert.That(_garage.IsDirty, Is.False);
        }

        [Test]
        public void EventsAreRaisedOnlyForRealChanges()
        {
            var changes = new List<string>();
            _garage.ParameterChanged += (id, v) => changes.Add(id);
            _garage.SetParameter("ride_height", 85f);
            _garage.SetParameter("ride_height", 90f);
            Assert.That(changes, Is.EqualTo(new[] { "ride_height" }));
        }

        [Test]
        public void CancelAndResetReplaceDraft()
        {
            _garage.SetParameter("ride_height", 70f);
            _garage.CancelDraft();
            Assert.That(_garage.Draft.Parameters["ride_height"], Is.EqualTo(85f));
            _garage.SetBodyColor("white");
            _garage.Apply();
            _garage.Reset();
            Assert.That(_garage.Draft.BodyColor, Is.EqualTo("olive"));
            Assert.That(_garage.Applied.BodyColor, Is.EqualTo("white"));
        }

        [Test]
        public void BuiltInPresetKeepsPaint()
        {
            _garage.SetBodyColor("graphite");
            _garage.LoadBuiltInPreset("grip");
            Assert.That(_garage.Draft.BodyColor, Is.EqualTo("graphite"));
            Assert.That(_garage.Draft.Parameters["steering_angle"], Is.EqualTo(40f));
        }

        [Test]
        public void UserPresetsAreIndependentCopiesWithLimit()
        {
            _garage.SetParameter("ride_height", 60f);
            VehiclePreset preset = _garage.SavePreset();
            _garage.SetParameter("ride_height", 120f);
            Assert.That(_garage.LoadUserPreset(preset.Id), Is.True);
            Assert.That(_garage.Draft.Parameters["ride_height"], Is.EqualTo(60f));
            _garage.SetParameter("ride_height", 130f);
            Assert.That(preset.Setup.Parameters["ride_height"], Is.EqualTo(60f));

            for (int i = 1; i < GarageService.MaxUserPresets; i++)
            {
                Assert.That(_garage.SavePreset(), Is.Not.Null);
            }

            Assert.That(_garage.SavePreset(), Is.Null);
            Assert.That(_garage.DeletePreset(preset.Id), Is.True);
            Assert.That(_garage.SavePreset().Number, Is.EqualTo(1), "The freed number is used again.");
            Assert.That(_garage.LoadUserPreset("missing"), Is.False);
        }

        [Test]
        public void DamagedSetupIsRepaired()
        {
            var data = new GarageData();
            data.Current.BodyColor = "neon";
            data.Current.Parameters["gear_1"] = 0.6f;
            data.Current.Parameters["gear_2"] = 4f;
            data.Current.Parameters["unknown"] = 1f;
            data.Presets.Add(null);
            data.Presets.Add(new VehiclePreset { Id = "p", Setup = null });
            var garage = new GarageService(data);
            Assert.That(garage.Applied.BodyColor, Is.EqualTo("olive"));
            Assert.That(garage.Applied.Parameters.ContainsKey("unknown"), Is.False);
            Assert.That(TuningCatalog.HasValidGearOrder(garage.Applied), Is.True);
            Assert.That(garage.UserPresets, Is.Empty);
        }
    }
}
