using System.Collections;
using System.IO;
using NUnit.Framework;
using Redline.App;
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
            foreach (GameState state in new[] { GameState.Garage, GameState.Settings })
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

        private static void DeleteSave()
        {
            if (Directory.Exists(SavePath))
            {
                Directory.Delete(SavePath, true);
            }
        }
    }
}
