// Headless stand-in for the UnityEditor API used by the project setup. Not Unity code.
using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using HeadlessPreview;
using UnityEngine;
using Object = UnityEngine.Object;

namespace UnityEditor.Build
{
    public struct NamedBuildTarget
    {
        public static NamedBuildTarget Standalone => default;
    }
}

namespace UnityEditor.SceneManagement
{
    using UnityEngine.SceneManagement;

    public enum OpenSceneMode { Single, Additive }

    public enum NewSceneSetup { EmptyScene, DefaultGameObjects }

    public enum NewSceneMode { Single, Additive }

    public static class EditorSceneManager
    {
        internal static readonly Dictionary<string, List<GameObject>> Saved = new Dictionary<string, List<GameObject>>();

        public static bool SaveCurrentModifiedScenesIfUserWantsTo() => true;
        public static bool MarkSceneDirty(Scene scene) => true;

        public static Scene NewScene(NewSceneSetup setup, NewSceneMode mode = NewSceneMode.Single)
        {
            Clear();
            AssetDatabase.UnloadUnused();
            SceneManager.ActivePath = string.Empty;
            return SceneManager.GetActiveScene();
        }

        public static Scene OpenScene(string scenePath, OpenSceneMode mode = OpenSceneMode.Single)
        {
            Clear();
            World.Load(Saved[scenePath]);
            SceneManager.ActivePath = scenePath;
            return SceneManager.GetActiveScene();
        }

        public static bool SaveScene(Scene scene, string dstScenePath = "")
        {
            List<GameObject> open = World.Roots;
            World.Load(open);
            Saved[dstScenePath] = World.Roots;
            World.Load(open);
            SceneManager.ActivePath = dstScenePath;
            var guids = World.Roots.SelectMany(r => r.GetComponentsInChildren<MonoBehaviour>(true))
                .Select(b => AssetDatabase.ScriptGuid(b.GetType())).Distinct();
            File.WriteAllLines(dstScenePath, guids);
            return true;
        }

        private static void Clear()
        {
            foreach (GameObject root in World.Roots.ToArray())
            {
                World.DestroyNow(root);
            }

            UnityEngine.UI.Selectable.ResetAll();
        }
    }
}

namespace UnityEditor
{
    public enum BuildTarget { StandaloneWindows = 5, StandaloneWindows64 = 19, StandaloneLinux64 = 24 }

    public enum BuildTargetGroup { Standalone = 1 }

    [AttributeUsage(AttributeTargets.Method)]
    public sealed class MenuItem : Attribute
    {
        public MenuItem(string itemName) => this.itemName = itemName;
        public string itemName { get; }
        public int priority { get; set; }
    }

    public static class EditorApplication
    {
        public delegate void CallbackFunction();
        public static CallbackFunction delayCall;
        public static bool isPlaying { get; set; }
        public static void Exit(int returnValue) => Environment.Exit(returnValue);
        public static bool isPlayingOrWillChangePlaymode => isPlaying;
    }

    public static class EditorUserBuildSettings
    {
        public static BuildTarget activeBuildTarget { get; private set; } = BuildTarget.StandaloneLinux64;

        public static bool SwitchActiveBuildTarget(BuildTargetGroup group, BuildTarget target)
        {
            activeBuildTarget = target;
            return true;
        }
    }

    public sealed class EditorBuildSettingsScene
    {
        public EditorBuildSettingsScene(string path, bool enabled)
        {
            this.path = path;
            this.enabled = enabled;
        }

        public string path { get; set; }
        public bool enabled { get; set; }
    }

    public static class EditorBuildSettings
    {
        public static EditorBuildSettingsScene[] scenes { get; set; } = Array.Empty<EditorBuildSettingsScene>();
    }

    public static class PlayerSettings
    {
        public static string companyName { get; set; }
        public static string productName { get; set; }
        public static ColorSpace colorSpace { get; set; }
        public static bool runInBackground { get; set; }
        public static int defaultScreenWidth { get; set; }
        public static int defaultScreenHeight { get; set; }
        public static FullScreenMode fullScreenMode { get; set; }
        public static bool resizableWindow { get; set; }
        public static void SetApplicationIdentifier(Build.NamedBuildTarget target, string identifier) { }
    }

    public static class EditorUtility
    {
        public static void SetDirty(Object target)
        {
            if (target == null)
            {
                throw new ArgumentNullException(nameof(target));
            }

            AssetDatabase.Dirty.Add(target);
        }

        public static void DisplayProgressBar(string title, string info, float progress) { }
        public static void ClearProgressBar() { }
    }

    public sealed class SerializedProperty
    {
        private static int _inputHandler;

        public int intValue
        {
            get => _inputHandler;
            set => _inputHandler = value;
        }
    }

    public sealed class SerializedObject
    {
        public SerializedObject(Object target) { }
        public SerializedProperty FindProperty(string path) => path == "activeInputHandler" ? new SerializedProperty() : null;
        public bool ApplyModifiedPropertiesWithoutUndo() => true;
    }

    public static class PrefabUtility
    {
        public static GameObject SaveAsPrefabAsset(GameObject source, string path)
        {
            // Prefab roots stay outside of the scene list.
            Cloner.Clone(source, null, out GameObject copy);
            World.Roots.Remove(copy);
            AssetDatabase.Store(copy, path);
            return copy;
        }

        public static Object InstantiatePrefab(Object source, Transform parent)
        {
            Object copy = Cloner.Clone(source, parent, out GameObject root);
            root.name = source.name;
            World.Activate(root);
            return copy;
        }
    }

    public static class AssetDatabase
    {
        public delegate void ImportPackageCallback(string packageName);
        public delegate void ImportPackageFailedCallback(string packageName, string errorMessage);

        private static readonly Dictionary<string, Object> Assets = new Dictionary<string, Object>();

#pragma warning disable CS0067 // Subscribed by the project, never raised here.
        public static event ImportPackageCallback importPackageCompleted;
        public static event ImportPackageFailedCallback importPackageFailed;
#pragma warning restore CS0067

        internal static readonly HashSet<Object> Dirty = new HashSet<Object>(ReferenceEqualityComparer.Instance);

        public static void SaveAssets() => Dirty.Clear();

        /// <summary>
        /// Unity unloads saved assets on a scene change when only local variables refer to them: the old C# object
        /// becomes null and the asset has to be loaded again. Prefabs refer to the theme, so it stays once they exist.
        /// </summary>
        internal static void UnloadUnused()
        {
            if (Assets.Values.Any(a => a is GameObject))
            {
                return;
            }

            var reloaded = new Dictionary<Object, Object>(ReferenceEqualityComparer.Instance);
            foreach (string path in Assets.Keys.ToArray())
            {
                if (Assets[path] is ScriptableObject asset && !Dirty.Contains(asset))
                {
                    reloaded[asset] = Assets[path] = Cloner.Clone(asset, null, out _);
                }
            }

            const System.Reflection.BindingFlags flags = System.Reflection.BindingFlags.Instance
                | System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.NonPublic;
            foreach (Object asset in Assets.Values.Where(a => a is ScriptableObject))
            {
                foreach (System.Reflection.FieldInfo field in asset.GetType().GetFields(flags))
                {
                    if (field.GetValue(asset) is Object value && reloaded.TryGetValue(value, out Object live))
                    {
                        field.SetValue(asset, live);
                    }
                }
            }

            foreach (Object old in reloaded.Keys)
            {
                old.IsDestroyed = true;
            }
        }

        public static void AddObjectToAsset(Object item, Object asset) { }
        public static string AssetPathToGUID(string path) => File.Exists(path) ? Guid(path) : string.Empty;
        public static Object[] LoadAllAssetsAtPath(string path) => new Object[] { new ScriptableObject() };

        public static void CreateAsset(Object asset, string path)
        {
            if (!Directory.Exists(Path.GetDirectoryName(path)))
            {
                throw new InvalidOperationException("Parent directory must exist before creating asset at " + path);
            }

            Store(asset, path);
        }

        public static T LoadAssetAtPath<T>(string path) where T : Object
        {
            if (!Assets.TryGetValue(path, out Object asset) && File.Exists(path))
            {
                asset = Import(path);
                Assets[path] = asset;
            }

            return asset is GameObject prefab && typeof(Component).IsAssignableFrom(typeof(T))
                ? prefab.GetComponent<T>()
                : asset as T;
        }

        internal static void Store(Object asset, string path)
        {
            asset.name = Path.GetFileNameWithoutExtension(path);
            Assets[path] = asset;
        }

        internal static string ScriptGuid(Type type) =>
            Directory.Exists("Assets") ? Directory.GetFiles("Assets", type.Name + ".cs", SearchOption.AllDirectories)
                .Select(f => Guid(f.Replace('\\', '/'))).FirstOrDefault() ?? type.FullName : type.FullName;

        private static Object Import(string path)
        {
            string name = Path.GetFileNameWithoutExtension(path);
            switch (Path.GetExtension(path))
            {
                case ".ttf":
                    return new Font { name = name, File = Path.GetFullPath(path) };
                case ".json":
                    return new TextAsset(File.ReadAllText(path)) { name = name };
                default:
                    return null;
            }
        }

        private static string Guid(string path) =>
            Convert.ToHexString(System.Security.Cryptography.MD5.HashData(System.Text.Encoding.UTF8.GetBytes(path)));
    }
}
