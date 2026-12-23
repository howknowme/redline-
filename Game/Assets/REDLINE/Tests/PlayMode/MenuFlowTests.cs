using System.Collections;
using System.IO;
using NUnit.Framework;
using Redline.App;
using Redline.Contracts;
using Redline.Core;
using Redline.Data;
using Redline.UI;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using UnityEngine.TestTools;

namespace Redline.Tests.PlayMode
{
    /// <summary>Runs the real game scene. Requires REDLINE > Setup Project.</summary>
    public sealed class MenuFlowTests
    {
        private const string SceneName = "REDLINE_Main";
        private const string TestFolder = "TestSave";

        private AppRoot _app;

        private static string SavePath => Path.Combine(Application.persistentDataPath, TestFolder);

        [UnitySetUp]
        public IEnumerator Load()
        {
            DeleteSave();
            AppRoot.SaveFolderOverride = TestFolder;
            yield return SceneManager.LoadSceneAsync(SceneName);
            yield return null;
            _app = Object.FindAnyObjectByType<AppRoot>();
            Assert.That(_app, Is.Not.Null, "Run REDLINE > Setup Project first.");
        }

        [UnityTearDown]
        public IEnumerator Unload()
        {
            AppRoot.SaveFolderOverride = null;
            Time.timeScale = 1f;
            DeleteSave();
            yield return null;
        }

        [UnityTest]
        public IEnumerator StartsInMainMenuWithFocus()
        {
            yield return null;
            Assert.That(_app.States.Current, Is.EqualTo(GameState.MainMenu));
            Assert.That(_app.router.mainMenu.IsShown, Is.True);
            Assert.That(EventSystem.current.currentSelectedGameObject, Is.EqualTo(_app.router.mainMenu.raceButton.gameObject));
        }

        [UnityTest]
        public IEnumerator OpensAndClosesScreens()
        {
            foreach (GameState state in new[] { GameState.Garage, GameState.Records, GameState.Settings })
            {
                _app.Flow.GoTo(state);
                yield return null;
                Assert.That(_app.States.Current, Is.EqualTo(state));
                Assert.That(EventSystem.current.currentSelectedGameObject, Is.Not.Null);
                _app.Flow.GoTo(GameState.MainMenu);
                yield return null;
                Assert.That(_app.router.mainMenu.IsShown, Is.True);
            }
        }

        [UnityTest]
        public IEnumerator RaceIsHonestlyUnavailableWithoutVehicle()
        {
            _app.Flow.StartRun();
            yield return null;
            Assert.That(_app.States.Current, Is.EqualTo(GameState.MainMenu));
            Assert.That(_app.router.Dialog.IsOpen, Is.True);
            _app.router.Dialog.Cancel();
            yield return null;
            Assert.That(_app.router.Dialog.IsOpen, Is.False);
            Assert.That(EventSystem.current.currentSelectedGameObject, Is.Not.Null);
        }

        [UnityTest]
        public IEnumerator LanguageChangesImmediately()
        {
            string before = _app.router.mainMenu.raceButton.Label.text;
            _app.Settings.Draft.Interface.Language = before == "RACE" ? "ru" : "en";
            _app.Settings.Apply();
            yield return null;
            Assert.That(_app.router.mainMenu.raceButton.Label.text, Is.Not.EqualTo(before));
        }

        [UnityTest]
        public IEnumerator DevicesReturnToSettings()
        {
            _app.Flow.GoTo(GameState.Settings);
            yield return null;
            _app.Flow.GoTo(GameState.Devices);
            yield return null;
            Assert.That(_app.router.devices.IsShown, Is.True);
            _app.router.devices.HandleCancel();
            yield return null;
            Assert.That(_app.States.Current, Is.EqualTo(GameState.Settings));
        }

        [UnityTest]
        public IEnumerator SavingIsReported()
        {
            _app.Settings.Draft.Interface.SpeedUnit = SpeedUnit.MilesPerHour;
            _app.Settings.Apply();
            yield return null;
            yield return null;
            Assert.That(_app.router.Toasts.IsShown, Is.True);
            Assert.That(_app.router.Toasts.Current, Is.EqualTo(_app.Localization.Get("toast.saved")));
        }

        [UnityTest]
        public IEnumerator LoadingLeadsToTheRunAndCanBeCancelled()
        {
            var loader = new ManualLoader();
            _app.Systems.RegisterLoader(loader);
            _app.Flow.StartRun();
            yield return null;
            Assert.That(_app.States.Current, Is.EqualTo(GameState.Loading));
            _app.router.loading.HandleCancel();
            yield return null;
            Assert.That(_app.States.Current, Is.EqualTo(GameState.MainMenu));
            Assert.That(loader.State, Is.EqualTo(RunLoadState.Idle));

            _app.Flow.StartRun();
            loader.State = RunLoadState.Failed;
            yield return null;
            yield return null;
            Assert.That(_app.States.Current, Is.EqualTo(GameState.MainMenu));
            Assert.That(_app.router.Dialog.IsOpen, Is.True, "A failure must be explained.");
        }

        private sealed class ManualLoader : IRunLoader
        {
            public bool IsAvailable => true;
            public RunLoadState State { get; set; }
            public float Progress => 0.5f;
            public void Begin() => State = RunLoadState.Loading;
            public void Cancel() => State = RunLoadState.Idle;
        }

        private static void DeleteSave()
        {
            if (Directory.Exists(SavePath))
            {
                Directory.Delete(SavePath, true);
            }
        }
    }
}
