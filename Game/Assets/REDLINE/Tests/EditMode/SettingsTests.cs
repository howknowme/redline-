using System.Collections.Generic;
using NUnit.Framework;
using Redline.Data;
using Redline.Settings;

namespace Redline.Tests
{
    public sealed class SettingsTests
    {
        private FakeDisplay _display;
        private SettingsService _service;

        [SetUp]
        public void SetUp()
        {
            _display = new FakeDisplay();
            _service = new SettingsService(new SettingsCatalog(_display.Resolutions), new SettingsData(), _display);
        }

        [Test]
        public void SupportedResolutionsMatchSpecification()
        {
            var names = new List<string>();
            foreach (OptionLabel option in _service.Catalog[SettingsCatalog.ResolutionId].Options)
            {
                names.Add(option.Text);
            }

            Assert.That(names, Is.EqualTo(new[] { "1920 × 1080", "2560 × 1440", "3440 × 1440", "3840 × 2160" }));
        }

        [Test]
        public void EveryDefaultIsInsideItsRange()
        {
            var defaults = new SettingsData();
            foreach (SettingDescriptor item in _service.Catalog.Items)
            {
                float value = item.Get(defaults);
                Assert.That(value, Is.InRange(item.Min, item.Max), item.Id);
                item.Set(defaults, value, defaults);
                Assert.That(item.Get(defaults), Is.EqualTo(value).Within(1e-4f), item.Id + " default is off its step grid");
            }
        }

        [Test]
        public void DamagedValuesAreRepaired()
        {
            var data = new SettingsData();
            data.Audio.Master = float.NaN;
            data.Audio.Music = 40f;
            data.Interface.HudScale = -3f;
            data.Interface.Language = "xx";
            data.Graphics.FpsLimit = 37;
            data.Graphics.Shadows = (QualityTier)99;
            data.Controls.BindingOverrides = null;
            _service.Catalog.Sanitize(data);

            Assert.That(data.Audio.Master, Is.EqualTo(0.8f));
            Assert.That(data.Audio.Music, Is.EqualTo(1f));
            Assert.That(data.Interface.HudScale, Is.EqualTo(0.8f));
            Assert.That(data.Interface.Language, Is.EqualTo("ru"));
            Assert.That(data.Graphics.FpsLimit, Is.Zero);
            Assert.That(data.Graphics.Shadows, Is.EqualTo(QualityTier.High));
            Assert.That(data.Controls.BindingOverrides, Is.Empty);
        }

        [Test]
        public void ResolutionUnavailableOnThisMonitorFallsBackToSmallerOne()
        {
            var catalog = new SettingsCatalog(new[] { new DisplayResolution(1920, 1080), new DisplayResolution(2560, 1440) });
            var data = new SettingsData();
            data.Graphics.Width = 3840;
            data.Graphics.Height = 2160;
            catalog.Sanitize(data);
            Assert.That(data.Graphics.Width, Is.EqualTo(2560));
        }

        [Test]
        public void DraftDoesNotTouchActiveUntilApply()
        {
            _service.SetDraft("volume_master", 0.3f);
            Assert.That(_service.IsDirty, Is.True);
            Assert.That(_service.Active.Audio.Master, Is.EqualTo(0.8f));
            _service.CancelDraft();
            Assert.That(_service.IsDirty, Is.False);

            _service.SetDraft("volume_master", 0.3f);
            Assert.That(_service.Apply(), Is.EqualTo(ApplyOutcome.Applied));
            Assert.That(_service.Active.Audio.Master, Is.EqualTo(0.3f));
            Assert.That(_display.Applied, Is.Empty);
        }

        [Test]
        public void ResetChangesOnlyItsSection()
        {
            _service.SetDraft("volume_master", 0.3f);
            _service.SetDraft("hud_scale", 1.2f);
            _service.SetDraftBindings("Throttle|KeyboardMouse=<Keyboard>/k");
            _service.ResetDraft(SettingsSection.Audio);
            Assert.That(_service.Draft.Audio.Master, Is.EqualTo(0.8f));
            Assert.That(_service.Draft.Interface.HudScale, Is.EqualTo(1.2f));
            Assert.That(_service.Draft.Controls.BindingOverrides, Is.Not.Empty);
            _service.ResetDraft(SettingsSection.Controls);
            Assert.That(_service.Draft.Controls.BindingOverrides, Is.Empty);
        }

        [Test]
        public void DisplayChangeRollsBackAfter15Seconds()
        {
            bool? closed = null;
            _service.DisplayConfirmationClosed += kept => closed = kept;
            _service.SetDraft(SettingsCatalog.ResolutionId, 3);
            _service.SetDraft("volume_master", 0.5f);
            Assert.That(_service.Apply(), Is.EqualTo(ApplyOutcome.AwaitingDisplayConfirmation));
            Assert.That(_service.Active.Graphics.Width, Is.EqualTo(3840));
            Assert.That(_service.Persistent.Graphics.Width, Is.EqualTo(1920), "Unconfirmed mode must not be saved.");

            for (int i = 0; i < 149; i++)
            {
                _service.Tick(0.1f);
            }

            Assert.That(_service.AwaitingDisplayConfirmation, Is.True);
            _service.Tick(0.2f);
            Assert.That(closed, Is.False);
            Assert.That(_service.Active.Graphics.Width, Is.EqualTo(1920));
            Assert.That(_service.Draft.Graphics.Width, Is.EqualTo(1920));
            Assert.That(_service.Active.Audio.Master, Is.EqualTo(0.5f), "Only the display part is rolled back.");
            Assert.That(_display.Applied, Is.EqualTo(new[] { "3840x2160:Borderless", "1920x1080:Borderless" }));
        }

        [Test]
        public void ConfirmedDisplayStays()
        {
            _service.SetDraft("display_mode", (float)DisplayMode.ExclusiveFullscreen);
            _service.Apply();
            _service.ConfirmDisplay();
            _service.Tick(60f);
            Assert.That(_service.Active.Graphics.DisplayMode, Is.EqualTo(DisplayMode.ExclusiveFullscreen));
            Assert.That(_service.Persistent.Graphics.DisplayMode, Is.EqualTo(DisplayMode.ExclusiveFullscreen));
            Assert.That(_display.Applied, Has.Count.EqualTo(1));
        }
    }
}
