using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Redline.App;
using Redline.Audio;
using Redline.Editor.Setup;
using Redline.Localization;
using Redline.PreviewData;
using Redline.UI;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Redline.Editor
{
    /// <summary>REDLINE > Validate Project: read-only checks with one message per problem.</summary>
    public static class RedlineProjectValidator
    {
        /// <summary>References that may stay empty.</summary>
        private static readonly HashSet<string> Optional = new HashSet<string>
        {
            "AppRoot.mixer", "AppRoot.vehicleSounds", "UiScreen.firstSelected", "RedlineButton.frame", "RedlineButton.marker",
        };

        [MenuItem("REDLINE/Validate Project", priority = 1)]
        public static void ValidateFromMenu() => Validate();

        /// <summary>Entry for Tools/ValidateProject.ps1. Exit code 0 means PASS.</summary>
        public static void ValidateBatch()
        {
            if (File.Exists(RedlinePaths.MainScene))
            {
                UnityEditor.SceneManagement.EditorSceneManager.OpenScene(RedlinePaths.MainScene);
            }

            EditorApplication.Exit(Validate() == 0 ? 0 : 1);
        }

        /// <returns>Number of problems.</returns>
        public static int Validate()
        {
            var problems = new List<string>();
            CheckSettings(problems);
            CheckAssets(problems);
            CheckLocalization(problems);
            CheckBuildScenes(problems);
            CheckOpenScene(problems);
            foreach (string problem in problems)
            {
                Debug.LogError("[REDLINE] FAIL: " + problem);
            }

            if (problems.Count == 0)
            {
                Debug.Log("[REDLINE] Validation PASS.");
            }

            return problems.Count;
        }

        /// <summary>Finds empty serialized references of the project's own components below the given objects.</summary>
        internal static void CheckReferences(IEnumerable<GameObject> roots, List<string> problems)
        {
            foreach (GameObject root in roots)
            {
                foreach (MonoBehaviour behaviour in root.GetComponentsInChildren<MonoBehaviour>(true))
                {
                    if (behaviour == null)
                    {
                        problems.Add("Missing script under " + root.name);
                        continue;
                    }

                    CheckFields(behaviour, behaviour.name, problems);
                }
            }
        }

        private static void CheckFields(Object target, string owner, List<string> problems)
        {
            for (System.Type type = target.GetType(); type != null; type = type.BaseType)
            {
                if (type.Namespace == null || !type.Namespace.StartsWith("Redline"))
                {
                    continue;
                }

                const BindingFlags flags = BindingFlags.Instance | BindingFlags.NonPublic | BindingFlags.Public | BindingFlags.DeclaredOnly;
                foreach (FieldInfo field in type.GetFields(flags))
                {
                    string id = type.Name + "." + field.Name;
                    if (field.GetCustomAttribute<SerializeField>() == null || Optional.Contains(id))
                    {
                        continue;
                    }

                    object value = field.GetValue(target);
                    if (typeof(Object).IsAssignableFrom(field.FieldType) && (value as Object) == null)
                    {
                        problems.Add(owner + ": empty reference " + id);
                    }
                    else if (value is Object[] items && (items.Length == 0 || items.Any(i => i == null)))
                    {
                        problems.Add(owner + ": incomplete list " + id);
                    }
                }
            }
        }

        private static void CheckSettings(List<string> problems)
        {
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.StandaloneWindows64)
            {
                problems.Add("Build target is not Windows x64.");
            }

            if (!(GraphicsSettings.defaultRenderPipeline is UniversalRenderPipelineAsset))
            {
                problems.Add("Universal Render Pipeline is not active.");
            }

            if (!ProjectConfigurator.IsInputSystemEnabled())
            {
                problems.Add("Active Input Handling is not 'Input System Package (New)'.");
            }

            if (PlayerSettings.colorSpace != ColorSpace.Linear)
            {
                problems.Add("Color space is not Linear.");
            }
        }

        private static void CheckAssets(List<string> problems)
        {
            UiTheme theme = AssetDatabase.LoadAssetAtPath<UiTheme>(RedlinePaths.Theme);
            if (theme == null)
            {
                problems.Add("UiTheme is missing. Run REDLINE > Setup Project.");
                return;
            }

            CheckFields(theme, "UiTheme", problems);
            var rows = new OptionRow[]
            {
                theme.sliderRow, theme.sliderRowWide, theme.dropdownRow, theme.toggleRow, theme.swatchRow, theme.bindingRow,
                theme.valueRow,
            };
            CheckReferences(rows.Where(r => r != null).Select(r => r.gameObject), problems);

            string required = FontAssetBuilder.RequiredCharacters();
            foreach (TMP_FontAsset font in new[] { theme.Display, theme.Text, theme.TextBold })
            {
                if (font != null && !font.HasCharacters(required, out List<char> missing))
                {
                    problems.Add(font.name + " has no glyphs for: " + string.Join(" ", missing));
                }
            }
        }

        private static void CheckLocalization(List<string> problems)
        {
            LocalizationTable first = null;
            foreach (string language in new[] { "ru", "en" })
            {
                string path = RedlinePaths.Tables + "/" + language + ".json";
                if (!File.Exists(path))
                {
                    problems.Add("Missing table " + path);
                    continue;
                }

                LocalizationTable table = LocalizationTable.Parse(language, File.ReadAllText(path));
                if (first == null)
                {
                    first = table;
                    continue;
                }

                foreach (string key in first.Entries.Keys.Except(table.Entries.Keys))
                {
                    problems.Add(language + ".json has no key " + key);
                }

                foreach (string key in table.Entries.Keys.Except(first.Entries.Keys))
                {
                    problems.Add(first.Language + ".json has no key " + key);
                }
            }
        }

        private static void CheckBuildScenes(List<string> problems)
        {
            EditorBuildSettingsScene[] scenes = EditorBuildSettings.scenes;
            if (!scenes.Any(s => s.enabled && s.path == RedlinePaths.MainScene))
            {
                problems.Add("The game scene is not in the build list.");
            }

            if (scenes.Any(s => s.enabled && s.path == RedlinePaths.PreviewScene))
            {
                problems.Add("The preview scene must not be in the build list.");
            }

            // Preview data is only allowed in its own scene file.
            string guid = AssetDatabase.AssetPathToGUID(RedlinePaths.Root + "/Tests/PreviewData/PreviewInstaller.cs");
            if (File.Exists(RedlinePaths.MainScene) && !string.IsNullOrEmpty(guid)
                && File.ReadAllText(RedlinePaths.MainScene).Contains(guid))
            {
                problems.Add("The game scene contains preview data.");
            }
        }

        /// <summary>A mixer is optional, but an assigned one must have every group and exposed volume.</summary>
        private static void CheckMixer(AppRoot app, List<string> problems)
        {
            if (app == null || app.mixer == null)
            {
                return;
            }

            foreach (Data.AudioBus bus in AudioBuses.MixerBuses)
            {
                if (app.mixer.FindMatchingGroups(bus.ToString()).Length == 0)
                {
                    problems.Add("Audio mixer has no group " + bus + ".");
                }

                if (!app.mixer.GetFloat(AudioBuses.Parameter(bus), out _))
                {
                    problems.Add("Audio mixer does not expose the parameter " + AudioBuses.Parameter(bus) + ".");
                }
            }
        }

        private static void CheckOpenScene(List<string> problems)
        {
            GameObject[] roots = UnityEngine.SceneManagement.SceneManager.GetActiveScene().GetRootGameObjects();
            if (!roots.Any(r => r.GetComponentInChildren<AppRoot>(true) != null))
            {
                return;
            }

            CheckReferences(roots, problems);
            foreach (GameObject root in roots)
            {
                CheckMixer(root.GetComponentInChildren<AppRoot>(true), problems);
            }

            int eventSystems = roots.Sum(r => r.GetComponentsInChildren<EventSystem>(true).Length);
            if (eventSystems != 1)
            {
                problems.Add("Expected one EventSystem, found " + eventSystems + ".");
            }

            string scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene().path;
            bool hasPreview = roots.Any(r => r.GetComponentInChildren<PreviewInstaller>(true) != null);
            if (scene == RedlinePaths.MainScene && hasPreview)
            {
                problems.Add("Preview data is connected in the game scene.");
            }
        }
    }
}
