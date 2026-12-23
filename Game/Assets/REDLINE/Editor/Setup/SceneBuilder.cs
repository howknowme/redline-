using System.IO;
using Redline.App;
using Redline.Editor.Building;
using Redline.PreviewData;
using Redline.UI;
using TMPro;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem.UI;
using UnityEngine.SceneManagement;
using UnityEngine.UI;

namespace Redline.Editor.Setup
{
    /// <summary>Creates or completes the game scene and the interface preview scene.</summary>
    internal sealed class SceneBuilder
    {
        public const string AppName = "REDLINE App";
        public const string CanvasName = "REDLINE UI";

        private UiTheme _theme;

        public void Build(string path, bool preview)
        {
            Scene scene = File.Exists(path)
                ? EditorSceneManager.OpenScene(path, OpenSceneMode.Single)
                : EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
            // Opening a scene unloads assets that only local variables refer to, so the theme is loaded after it.
            _theme = RedlineProjectBootstrap.GetOrCreateTheme();
            BuildContents(preview);
            Directory.CreateDirectory(RedlinePaths.Scenes);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene, path);
        }

        private void BuildContents(bool preview)
        {
            BuildCamera();
            InputSystemUIInputModule module = BuildEventSystem();
            ScreenRouter router = BuildInterface();
            AppRoot app = BuildApp(router, module, preview);
            if (preview)
            {
                BuildPreview(app, router.transform);
            }
        }

        private static GameObject Root(string name, params System.Type[] components)
        {
            foreach (GameObject candidate in SceneManager.GetActiveScene().GetRootGameObjects())
            {
                if (candidate.name == name)
                {
                    return candidate;
                }
            }

            Nodes.CreatedCount++;
            return new GameObject(name, components);
        }

        private static void BuildCamera()
        {
            // A camera added later by the developer takes over this role.
            if (Object.FindAnyObjectByType<Camera>(FindObjectsInactive.Include) != null)
            {
                return;
            }

            GameObject cameraObject = Root("Main Camera", typeof(Camera), typeof(AudioListener));
            cameraObject.tag = "MainCamera";
            Camera camera = cameraObject.GetComponent<Camera>();
            camera.clearFlags = CameraClearFlags.SolidColor;
            camera.backgroundColor = UiTokens.Palette.GraphiteBlack;
        }

        private static InputSystemUIInputModule BuildEventSystem()
        {
            EventSystem existing = Object.FindAnyObjectByType<EventSystem>(FindObjectsInactive.Include);
            GameObject owner = existing != null ? existing.gameObject : Root("EventSystem", typeof(EventSystem));
            StandaloneInputModule legacy = owner.GetComponent<StandaloneInputModule>();
            if (legacy != null)
            {
                Object.DestroyImmediate(legacy);
            }

            return Nodes.Component<InputSystemUIInputModule>(owner.transform);
        }

        private ScreenRouter BuildInterface()
        {
            Transform canvas = Root(CanvasName, typeof(RectTransform)).transform;
            Nodes.Canvas(canvas, c =>
            {
                c.renderMode = RenderMode.ScreenSpaceOverlay;
                c.pixelPerfect = false;
            });
            Nodes.Component<CanvasScaler>(canvas, s =>
            {
                s.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
                s.referenceResolution = UiTokens.Size.Reference;
                s.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
                // Height drives the scale: ultrawide screens gain scene width, not larger panels.
                s.matchWidthOrHeight = 1f;
            });
            Nodes.Component<GraphicRaycaster>(canvas);

            var factory = new UiFactory(_theme);
            new RowPrefabBuilder(factory).Build();
            var screens = new ScreenBuilder(factory);
            var hud = new HudBuilder(factory, screens);
            ScreenRouter router = Nodes.Component<ScreenRouter>(canvas);

            // Order defines drawing: HUD below menus, dialog and telemetry on top.
            Nodes.Wire(ref router.hud, hud.Hud(canvas));
            Nodes.Wire(ref router.mainMenu, screens.MainMenu(canvas));
            Nodes.Wire(ref router.garage, screens.Garage(canvas));
            Nodes.Wire(ref router.results, screens.Results(canvas));
            Nodes.Wire(ref router.pause, screens.Pause(canvas));
            Nodes.Wire(ref router.settings, screens.Settings(canvas));
            Nodes.Wire(ref router.records, screens.Records(canvas));
            Nodes.Wire(ref router.devices, screens.Devices(canvas));
            Nodes.Wire(ref router.loading, screens.Loading(canvas));
            Nodes.Wire(ref router.dialog, screens.Dialog(canvas));
            Nodes.Wire(ref router.toasts, screens.Toasts(canvas));
            Nodes.Wire(ref router.telemetry, hud.Telemetry(canvas));
            Nodes.Wire(ref router.orbitArea, router.garage.GetComponentInChildren<OrbitArea>(true));
            return router;
        }

        private AppRoot BuildApp(ScreenRouter router, InputSystemUIInputModule module, bool preview)
        {
            Transform owner = Root(AppName).transform;
            AudioSource audio = Nodes.Component<AudioSource>(owner, a => a.playOnAwake = false);
            AppRoot app = Nodes.Component<AppRoot>(owner, a => a.saveFolder = preview ? "PreviewSave" : "Save");
            Nodes.Wire(ref app.theme, _theme);
            Nodes.Wire(ref app.router, router);
            Nodes.Wire(ref app.inputModule, module);
            Nodes.Wire(ref app.uiAudio, audio);
            Nodes.WireAll(ref app.languageTables, new[]
            {
                AssetDatabase.LoadAssetAtPath<TextAsset>(RedlinePaths.Tables + "/ru.json"),
                AssetDatabase.LoadAssetAtPath<TextAsset>(RedlinePaths.Tables + "/en.json"),
            });
            return app;
        }

        private void BuildPreview(AppRoot app, Transform canvas)
        {
            PreviewInstaller installer = Nodes.Component<PreviewInstaller>(Root("Preview Data").transform);
            Nodes.Wire(ref installer.root, app);
            RectTransform layer = Nodes.Get(canvas, "PreviewWatermark", r => r.Stretch());
            Nodes.Canvas(layer);
            var factory = new UiFactory(_theme);
            TMP_Text text = factory.Text(layer, "Label", _theme.TextBold, UiTokens.Type.Caption,
                r => r.TopRight(32f, 20f, 640f, 28f), "preview.watermark", TextAlignmentOptions.CaplineRight,
                color: UiTokens.Palette.WheelGold, spacing: 4f);
            Nodes.Wire(ref installer.watermark, text.GetComponent<LocalizedText>());
        }
    }
}
