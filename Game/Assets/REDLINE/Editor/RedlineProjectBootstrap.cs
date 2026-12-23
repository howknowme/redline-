using System;
using System.IO;
using Redline.Editor.Building;
using Redline.Editor.Setup;
using Redline.UI;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace Redline.Editor
{
    /// <summary>
    /// REDLINE > Setup Project: prepares settings, fonts, prefabs and scenes. Safe to repeat: existing objects
    /// and assets are kept, only missing ones are created.
    /// </summary>
    public static class RedlineProjectBootstrap
    {
        private const string TmpSettings = "Assets/TextMesh Pro/Resources/TMP Settings.asset";

        [MenuItem("REDLINE/Setup Project", priority = 0)]
        public static void SetupProject()
        {
            if (EditorApplication.isPlayingOrWillChangePlaymode)
            {
                Debug.LogWarning("[REDLINE] Leave Play Mode before running the setup.");
                return;
            }

            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
            {
                return;
            }

            if (!File.Exists(TmpSettings))
            {
                // The import finishes later, so the setup continues from the callback.
                Debug.Log("[REDLINE] Importing TextMesh Pro resources, the setup continues automatically.");
                AssetDatabase.importPackageCompleted += OnPackageImported;
                AssetDatabase.importPackageFailed += OnPackageFailed;
                TMP_PackageResourceImporter.ImportResources(true, false, false);
                return;
            }

            Run();
        }

        [MenuItem("REDLINE/Open Game Scene", priority = 20)]
        private static void OpenGameScene() => OpenScene(RedlinePaths.MainScene);

        [MenuItem("REDLINE/Open UI Preview Scene", priority = 21)]
        private static void OpenPreviewScene() => OpenScene(RedlinePaths.PreviewScene);

        internal static UiTheme GetOrCreateTheme()
        {
            UiTheme theme = AssetDatabase.LoadAssetAtPath<UiTheme>(RedlinePaths.Theme);
            if (theme == null)
            {
                theme = ScriptableObject.CreateInstance<UiTheme>();
                AssetDatabase.CreateAsset(theme, RedlinePaths.Theme);
                Nodes.CreatedCount++;
            }

            Nodes.Wire(ref theme.display, FontAssetBuilder.GetOrCreate("Oswald-Bold.ttf", "Oswald-Bold SDF"));
            Nodes.Wire(ref theme.text, FontAssetBuilder.GetOrCreate("RobotoCondensed-Medium.ttf", "RobotoCondensed-Medium SDF"));
            Nodes.Wire(ref theme.textBold, FontAssetBuilder.GetOrCreate("RobotoCondensed-Bold.ttf", "RobotoCondensed-Bold SDF"));
            EditorUtility.SetDirty(theme);
            return theme;
        }

        private static void Run()
        {
            Nodes.CreatedCount = 0;
            try
            {
                EditorUtility.DisplayProgressBar("REDLINE", "Project settings", 0.1f);
                bool restartNeeded = ProjectConfigurator.Configure();
                EditorUtility.DisplayProgressBar("REDLINE", "Fonts and theme", 0.3f);
                UiTheme theme = GetOrCreateTheme();
                AssetDatabase.SaveAssets();
                var scenes = new SceneBuilder(theme);
                EditorUtility.DisplayProgressBar("REDLINE", "Preview scene", 0.6f);
                scenes.Build(RedlinePaths.PreviewScene, true);
                EditorUtility.DisplayProgressBar("REDLINE", "Game scene", 0.8f);
                scenes.Build(RedlinePaths.MainScene, false);
                ProjectConfigurator.RegisterMainScene();
                AssetDatabase.SaveAssets();
                Debug.Log("[REDLINE] Setup finished. New objects: " + Nodes.CreatedCount + ".");
                RedlineProjectValidator.Validate();
                if (restartNeeded)
                {
                    Debug.LogWarning("[REDLINE] Restart the Unity Editor to switch to the new Input System.");
                }
            }
            catch (Exception exception)
            {
                Debug.LogException(exception);
                Debug.LogError("[REDLINE] Setup stopped. Fix the error above and run it again: finished steps are kept.");
            }
            finally
            {
                EditorUtility.ClearProgressBar();
            }
        }

        private static void OpenScene(string path)
        {
            if (!File.Exists(path))
            {
                Debug.LogWarning("[REDLINE] Scene is missing. Run REDLINE > Setup Project first.");
            }
            else if (EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())
            {
                EditorSceneManager.OpenScene(path);
            }
        }

        private static void OnPackageImported(string packageName)
        {
            Unsubscribe();
            EditorApplication.delayCall += Run;
        }

        private static void OnPackageFailed(string packageName, string error)
        {
            Unsubscribe();
            Debug.LogError("[REDLINE] TextMesh Pro resources were not imported: " + error);
        }

        private static void Unsubscribe()
        {
            AssetDatabase.importPackageCompleted -= OnPackageImported;
            AssetDatabase.importPackageFailed -= OnPackageFailed;
        }
    }
}
