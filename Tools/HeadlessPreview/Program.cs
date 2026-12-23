using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Reflection;
using Redline.App;
using Redline.Core;
using Redline.Data;
using Redline.Editor;
using Redline.Editor.Building;
using Redline.Input.Model;
using Redline.Replay;
using Redline.UI;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.InputSystem;
using UnityEngine.InputSystem.Controls;
using UnityEngine.UI;

namespace HeadlessPreview
{
    /// <summary>
    /// Runs the project setup twice, plays both scenes and draws every screen.
    /// Arguments: output folder, optional --size=1920x1080 for a single resolution.
    /// </summary>
    internal static class Program
    {
        private static readonly List<string> Failures = new List<string>();
        private static readonly HashSet<string> Reported = new HashSet<string>();
        private static string _output;
        private static AppRoot _app;
        private static InputActionAsset _input;
        private static int _images;

        private static int Main(string[] args)
        {
            _output = Path.GetFullPath(args.FirstOrDefault(a => !a.StartsWith("--", StringComparison.Ordinal)) ?? "out");
            string only = args.FirstOrDefault(a => a.StartsWith("--size=", StringComparison.Ordinal))?.Substring(7);
            string workspace = PrepareWorkspace();
            try
            {
                CheckSetup();
                CheckGameScene();
                CheckInteraction();
                CheckEquipment();
                var sizes = new[] { (1920, 1080), (2560, 1440), (3440, 1440), (3840, 2160) }
                    .Where(s => only == null || only == s.Item1 + "x" + s.Item2);
                foreach ((int width, int height) in sizes)
                {
                    foreach (string language in new[] { "ru", "en" })
                    {
                        DrawScreens(width, height, language);
                    }
                }
            }
            finally
            {
                Directory.SetCurrentDirectory(Path.GetTempPath());
                Directory.Delete(workspace, true);
            }

            foreach (string failure in Failures)
            {
                Console.WriteLine("FAIL " + failure);
            }

            Console.WriteLine(_images + " images in " + _output + ". Headless approximation, not a Unity run.");
            Console.WriteLine(Failures.Count == 0 ? "PASS" : "FAILED: " + Failures.Count);
            return Failures.Count == 0 ? 0 : 1;
        }

        /// <summary>The setup writes scenes, so it works on a copy.</summary>
        private static string PrepareWorkspace()
        {
            string source = AppContext.BaseDirectory;
            while (!Directory.Exists(Path.Combine(source, "Game", "Assets")))
            {
                source = Path.GetDirectoryName(source) ?? throw new DirectoryNotFoundException("Run inside the repository.");
            }

            source = Path.Combine(source, "Game");
            string target = Path.Combine(Path.GetTempPath(), "redline-headless-" + Guid.NewGuid().ToString("N"));
            foreach (string file in Directory.GetFiles(Path.Combine(source, "Assets"), "*", SearchOption.AllDirectories))
            {
                string copy = Path.Combine(target, Path.GetRelativePath(source, file));
                Directory.CreateDirectory(Path.GetDirectoryName(copy));
                File.Copy(file, copy);
            }

            Directory.CreateDirectory(Path.Combine(target, "Assets/TextMesh Pro/Resources"));
            File.WriteAllText(Path.Combine(target, "Assets/TextMesh Pro/Resources/TMP Settings.asset"), string.Empty);
            Directory.SetCurrentDirectory(target);
            Application.persistentDataPath = Path.Combine(target, "Data");
            return target;
        }

        private static void CheckSetup()
        {
            RedlineProjectBootstrap.SetupProject();
            int created = Nodes.CreatedCount;
            Check(created > 0, "setup created nothing");
            CollectErrors("first setup");
            Check(File.Exists(RedlinePaths.MainScene), "setup did not create the game scene");

            // A manual change must survive the second run.
            EditorSceneManager.OpenScene(RedlinePaths.MainScene);
            var router = UnityEngine.Object.FindAnyObjectByType<ScreenRouter>();
            router.mainMenu.raceButton.label.fontSize = 71f;
            router.mainMenu.raceButton.name = "Race";
            EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), RedlinePaths.MainScene);

            RedlineProjectBootstrap.SetupProject();
            Check(Nodes.CreatedCount == 0, "second setup created " + Nodes.CreatedCount + " objects");
            CollectErrors("second setup");
            router = UnityEngine.Object.FindAnyObjectByType<ScreenRouter>();
            Check(router.mainMenu.raceButton.label.fontSize == 71f, "second setup overwrote a manual change");
            router.mainMenu.raceButton.label.fontSize = UiTokens.Type.Menu;
            EditorSceneManager.SaveScene(UnityEngine.SceneManagement.SceneManager.GetActiveScene(), RedlinePaths.MainScene);
            Console.WriteLine("Setup: " + created + " objects, repeated run: 0 new.");
        }

        /// <summary>The game scene has no vehicle and no track: nothing may be invented.</summary>
        private static void CheckGameScene()
        {
            Open(RedlinePaths.MainScene, 1920, 1080, "ru");
            Save("game_menu_no_data");
            CheckReachable("game menu");
            Press(ActionMaps.UI, ActionIds.Submit);
            Step(0.5f);
            Check(_app.States.Current == GameState.MainMenu, "race started without a vehicle");
            Check(_app.router.dialog.IsOpen, "no explanation without a vehicle");
            Save("game_race_not_connected");
            Press(ActionMaps.UI, ActionIds.Cancel);
            Go(GameState.Garage);
            for (int tab = 0; tab < 6; tab++)
            {
                Save("game_garage_" + tab);
                Press(ActionMaps.UI, ActionIds.NextTab);
                Step(0.5f);
            }

            World.Stop();
        }

        /// <summary>Follows the player through the actions that change and store data.</summary>
        private static void CheckInteraction()
        {
            Open(RedlinePaths.MainScene, 2560, 1440, "ru");
            Go(GameState.Settings);
            ScreenRouter router = _app.router;
            SettingsScreen settings = router.settings;
            Step(0.2f);

            DropdownRow[] dropdowns = settings.GetComponentsInChildren<DropdownRow>().Where(r => r.IsAvailable).ToArray();
            foreach (DropdownRow option in new[] { dropdowns[0], dropdowns[dropdowns.Length - 1] })
            {
                TMPro.TMP_Dropdown list = option.dropdown;
                list.Select();
                Step(0.3f);
                CanvasPainter.Save(Path.Combine(_output, "game_focus_" + option.name + ".png"));
                list.OnSubmit(new BaseEventData(EventSystem.current));
                for (int i = 1; i < list.options.Count; i++)
                {
                    Selectable item = EventSystem.current.currentSelectedGameObject.GetComponent<Selectable>();
                    item.OnMove(new AxisEventData(EventSystem.current) { moveDir = MoveDirection.Down });
                }

                Step(0.3f);
                Check(list.IsExpanded, "the list of " + option.name + " did not open");
                CheckInsideList(list);
                Save("game_list_" + option.name);
                Press(ActionMaps.UI, ActionIds.Cancel);
                Check(_app.States.Current == GameState.Settings, "closing a list also left the settings");
                list.OnCancel(new BaseEventData(EventSystem.current));
                Step(0.2f);
                Check(EventSystem.current.currentSelectedGameObject == list.gameObject, "focus did not return to " + option.name);
            }

            // An unconfirmed resolution returns after 15 seconds.
            DropdownRow resolution = settings.GetComponentsInChildren<DropdownRow>(true)[0];
            int before = resolution.Index;
            resolution.dropdown.value = before == 0 ? 1 : 0;
            settings.applyButton.OnSubmit(new BaseEventData(EventSystem.current));
            Step(0.5f);
            Check(router.dialog.IsOpen, "a new resolution is not confirmed");
            CheckReachableInDialog();
            CanvasPainter.Save(Path.Combine(_output, "game_dialog_display.png"));
            Step(15f);
            Check(!router.dialog.IsOpen && resolution.Index == before, "an unconfirmed resolution did not return");

            // The language changes without reopening the screen.
            string title = settings.applyButton.Label.text;
            _app.Settings.Draft.Interface.Language = "en";
            _app.Settings.Apply();
            Step(0.1f);
            Check(settings.applyButton.Label.text != title, "the language did not change immediately");

            // A busy key asks for an exchange.
            Press(ActionMaps.UI, ActionIds.NextTab);
            Press(ActionMaps.UI, ActionIds.NextTab);
            Step(0.2f);
            BindingRow throttle = settings.GetComponentsInChildren<BindingRow>().First(r => r.name == ActionIds.Throttle);
            BindingRow brake = settings.GetComponentsInChildren<BindingRow>().First(r => r.name == ActionIds.Brake);
            string throttleKey = throttle.keyboardButton.Label.text;
            string brakeKey = brake.keyboardButton.Label.text;
            throttle.keyboardButton.OnSubmit(new BaseEventData(EventSystem.current));
            CanvasPainter.Save(Path.Combine(_output, "game_rebind.png"));
            InputActionRebindingExtensions.RebindingOperation.Current.Match("<Keyboard>/s");
            Step(0.3f);
            Check(router.dialog.IsOpen, "a key conflict is not reported");
            CanvasPainter.Save(Path.Combine(_output, "game_dialog_conflict.png"));
            router.dialog.confirmButton.OnSubmit(new BaseEventData(EventSystem.current));
            Step(0.3f);
            Check(throttle.keyboardButton.Label.text == brakeKey && brake.keyboardButton.Label.text == throttleKey,
                "the exchange of keys failed");
            settings.applyButton.OnSubmit(new BaseEventData(EventSystem.current));
            Step(0.2f);
            Go(GameState.MainMenu);

            // Leaving with changes asks first; applied tuning survives a restart.
            Go(GameState.Garage);
            Press(ActionMaps.UI, ActionIds.NextTab);
            Step(0.2f);
            SliderRow row = router.garage.GetComponentsInChildren<SliderRow>()[0];
            row.slider.Select();
            row.slider.OnMove(new AxisEventData(EventSystem.current) { moveDir = MoveDirection.Right });
            float tuned = row.Value;
            Press(ActionMaps.UI, ActionIds.Cancel);
            Step(0.3f);
            Check(router.dialog.IsOpen && _app.States.Current == GameState.Garage, "unsaved tuning is not reported");
            router.dialog.confirmButton.OnSubmit(new BaseEventData(EventSystem.current));
            Step(0.5f);
            Check(_app.States.Current == GameState.MainMenu, "the garage did not close");
            CollectErrors("interaction");
            World.Stop();

            Open(RedlinePaths.MainScene, 2560, 1440, "ru", true);
            Go(GameState.Garage);
            Press(ActionMaps.UI, ActionIds.NextTab);
            Step(0.2f);
            row = _app.router.garage.GetComponentsInChildren<SliderRow>()[0];
            Check(Mathf.Approximately(row.Value, tuned), "tuning was not restored after a restart");
            throttle = _app.router.settings.GetComponentsInChildren<BindingRow>(true).First(r => r.name == ActionIds.Throttle);
            Check(throttle.keyboardButton.Label.text == brakeKey, "a key binding was not restored after a restart");
            CollectErrors("restart");
            World.Stop();
            Console.WriteLine("Interaction: display rollback, language, key exchange, tuning and restart checked.");
        }

        /// <summary>
        /// Calibrates a virtual wheel through the screen and drives with it. It proves the code path, not the work
        /// with real equipment.
        /// </summary>
        private static void CheckEquipment()
        {
            var wheel = new InputDevice { description = new InputDeviceDescription { product = "Virtual Wheel" } };
            AxisControl steering = wheel.Add<AxisControl>("stick/x");
            AxisControl pedal = wheel.Add<AxisControl>("z");
            ButtonControl paddle = wheel.Add<ButtonControl>("button5");
            ButtonControl third = wheel.Add<ButtonControl>("button13");
            Open(RedlinePaths.PreviewScene, 1920, 1080, "ru");
            Go(GameState.Settings);
            Go(GameState.Devices);
            Save("game_devices_none");
            CheckReachable("devices without equipment");

            InputSystem.Connected.Add(wheel);
            InputSystem.RaiseDeviceChange(wheel, InputDeviceChange.Added);
            pedal.Set(1f);
            steering.Set(0.02f);
            Step(0.2f);
            DevicesScreen screen = _app.router.devices;
            ValueRow[] rows = screen.GetComponentsInChildren<ValueRow>();
            Calibrate(rows, "Steering", steering, 0.02f, -0.9f, 0.94f);
            Calibrate(rows, "Throttle", pedal, 1f, -1f);
            Listen(rows, "ShiftUp", paddle);
            Listen(rows, "Gear3", third);
            Save("game_devices_ready");
            CheckReachable("devices");
            Check(_app.Systems.IsFeatureAvailable(FeatureId.SteeringWheel), "a calibrated wheel is not available");

            pedal.Set(0f);
            steering.Set(0.94f);
            Press(ActionMaps.UI, ActionIds.Cancel);
            Step(0.5f);
            Check(_app.States.Current == GameState.Settings, "the devices screen did not return to the settings");
            Check(_app.router.Toasts.IsShown, "saving the profile is not reported");
            Go(GameState.MainMenu);
            StartRun();
            var input = (Redline.Input.UnityInputProvider)typeof(AppRoot)
                .GetField("_input", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(_app);
            int shifts = 0;
            int gear = 0;
            input.ShiftRequested += d => shifts += d;
            input.GearSelected += g => gear = g;
            paddle.Set(1f);
            third.Set(1f);
            Step(0.3f);
            Check(Mathf.Abs(input.Vehicle.Throttle - 0.5f) < 0.05f, "an inverted pedal gives " + input.Vehicle.Throttle);
            Check(input.Vehicle.Steering > 0.95f, "the wheel gives " + input.Vehicle.Steering);
            Check(shifts == 1 && gear == 3, "shifter: " + shifts + ", gear " + gear);

            InputSystem.Connected.Remove(wheel);
            InputSystem.RaiseDeviceChange(wheel, InputDeviceChange.Removed);
            Step(0.3f);
            Check(_app.States.Current == GameState.Paused, "a lost wheel did not pause the run");
            CollectErrors("equipment");
            World.Stop();
            Console.WriteLine("Equipment: a virtual wheel was calibrated and used. No real device was connected.");
        }

        private static void Calibrate(ValueRow[] rows, string name, AxisControl control, params float[] positions)
        {
            rows.First(r => r.name == name).button.OnSubmit(new BaseEventData(EventSystem.current));
            foreach (float position in positions)
            {
                control.Set(position);
                Step(0.3f);
                Check(_app.router.dialog.IsOpen, "calibration of " + name + " stopped early");
                if (position == positions[0])
                {
                    Save("game_calibration_" + name);
                }

                _app.router.dialog.confirmButton.OnSubmit(new BaseEventData(EventSystem.current));
            }

            Step(0.3f);
            Check(!_app.router.dialog.IsOpen, "calibration of " + name + " did not finish");
        }

        private static void Listen(ValueRow[] rows, string name, ButtonControl control)
        {
            rows.First(r => r.name == name).button.OnSubmit(new BaseEventData(EventSystem.current));
            Step(0.1f);
            control.Set(1f);
            Step(0.1f);
            control.Set(0f);
            Step(0.1f);
        }

        /// <summary>The preview loader needs about a second.</summary>
        private static void StartRun(string image = null)
        {
            _app.Flow.StartRun();
            Step(0.6f);
            Check(_app.States.Current == GameState.Loading, "the loading screen did not open");
            if (image != null)
            {
                Save(image);
                CheckReachable("loading");
            }

            Step(1f);
            Check(_app.States.Current == GameState.Race, "race did not start with preview data");
        }

        /// <summary>The last item was chosen with the keyboard, so the list must have scrolled to it.</summary>
        private static void CheckInsideList(TMPro.TMP_Dropdown dropdown)
        {
            GameObject item = EventSystem.current.currentSelectedGameObject;
            var mask = item.transform.GetComponentInParent<RectMask2D>();
            var outer = new Vector3[4];
            var inner = new Vector3[4];
            ((RectTransform)mask.transform).GetWorldCorners(outer);
            ((RectTransform)item.transform).GetWorldCorners(inner);
            Check(mask.transform.IsChildOf(dropdown.transform) && inner[0].y >= outer[0].y - 1f && inner[1].y <= outer[1].y + 1f,
                "the chosen item of " + dropdown.name + " is hidden");
            Check(outer[0].y >= 0f && outer[1].y <= Screen.height, "the list of " + dropdown.name + " crosses the screen edge");
        }

        private static void CheckReachableInDialog()
        {
            ConfirmDialog dialog = _app.router.dialog;
            foreach (MoveDirection direction in new[] { MoveDirection.Up, MoveDirection.Down, MoveDirection.Left, MoveDirection.Right })
            {
                dialog.FocusDefault();
                Selectable selected = EventSystem.current.currentSelectedGameObject.GetComponent<Selectable>();
                selected.OnMove(new AxisEventData(EventSystem.current) { moveDir = direction });
                Check(EventSystem.current.currentSelectedGameObject.transform.IsChildOf(dialog.transform),
                    "focus leaves the dialog with " + direction);
            }

            dialog.FocusDefault();
        }

        private static void DrawScreens(int width, int height, string language)
        {
            string prefix = height + (width * 9 > height * 16 ? "w" : string.Empty) + "_" + language + "_";
            Open(RedlinePaths.PreviewScene, width, height, language);
            Save(prefix + "menu");
            CheckReachable("menu");

            Go(GameState.Garage);
            for (int tab = 0; tab < 6; tab++)
            {
                Save(prefix + "garage_" + tab);
                CheckReachable("garage tab " + tab);
                Press(ActionMaps.UI, ActionIds.NextTab);
                Step(0.5f);
            }

            Go(GameState.MainMenu);
            Go(GameState.Settings);
            for (int tab = 0; tab < 5; tab++)
            {
                Save(prefix + "settings_" + tab);
                CheckReachable("settings tab " + tab);
                Press(ActionMaps.UI, ActionIds.NextTab);
                Step(0.5f);
            }

            Go(GameState.Devices);
            Save(prefix + "devices");
            Go(GameState.Settings);
            Go(GameState.MainMenu);
            _app.router.mainMenu.exitButton.OnSubmit(new BaseEventData(EventSystem.current));
            Step(0.5f);
            Save(prefix + "dialog_exit");
            Press(ActionMaps.UI, ActionIds.Cancel);
            Step(0.5f);

            Go(GameState.Records);
            Save(prefix + "records_empty");
            CheckReachable("empty records");
            Go(GameState.MainMenu);
            StartRun(prefix + "loading");
            Step(7.4f);
            Save(prefix + "hud");
            Press(ActionMaps.Global, ActionIds.Telemetry);
            Step(0.6f);
            Save(prefix + "hud_telemetry");
            Press(ActionMaps.Global, ActionIds.Telemetry);
            Press(ActionMaps.Gameplay, ActionIds.Pause);
            Step(0.6f);
            Check(_app.States.Current == GameState.Paused && Time.timeScale == 0f, "pause did not stop the game");
            Save(prefix + "pause");
            CheckReachable("pause");
            _app.Flow.ResumeRun();
            Step(20f);
            _app.Flow.FinishRun();
            Step(2.5f);
            Check(_app.States.Current == GameState.Results, "results did not open");
            Save(prefix + "results");
            CheckReachable("results");
            Check(_app.router.Toasts.IsShown, "saving is not reported");
            Check(_app.Replay.Last != null && _app.Replays.LoadBest(_app.Replay.Last.Header.TrackId) != null, "the replay was not stored");
            Go(GameState.MainMenu);
            Go(GameState.Records);
            for (int tab = 0; tab < 4; tab++)
            {
                Save(prefix + "records_" + tab);
                CheckReachable("records tab " + tab);
                Press(ActionMaps.UI, ActionIds.NextTab);
                Step(0.5f);
            }

            Go(GameState.MainMenu);
            _app.Flow.StartRun();
            Step(0.5f);
            Check(_app.States.Current == GameState.Race && _app.Replay.HasGhost, "the second run has no ghost");
            CollectErrors(prefix + "run");
            World.Stop();
        }

        private static void Open(string scene, int width, int height, string language, bool keepSaves = false)
        {
            string saves = Application.persistentDataPath;
            if (!keepSaves && Directory.Exists(saves))
            {
                Directory.Delete(saves, true);
            }

            Display.main.systemWidth = width;
            Display.main.systemHeight = height;
            EditorSceneManager.OpenScene(scene);
            var roots = World.Roots.ToArray();
            Selectable.ResetAll();
            World.Play(roots);
            _app = UnityEngine.Object.FindAnyObjectByType<AppRoot>();
            _input = (InputActionAsset)typeof(AppRoot).GetField("_inputAsset", BindingFlags.Instance | BindingFlags.NonPublic).GetValue(_app);
            Screen.SetResolution(width, height, FullScreenMode.FullScreenWindow);
            _app.Settings.Draft.Interface.Language = language;
            _app.Settings.Apply();
            Step(0.6f);
            Screen.SetResolution(width, height, FullScreenMode.FullScreenWindow);
            Step(0.1f);
            CollectErrors("opening " + scene);
        }

        private static void Go(GameState state)
        {
            _app.Flow.GoTo(state);
            Step(0.6f);
            Check(_app.States.Current == state, "could not open " + state);
        }

        private static void Step(float seconds)
        {
            int frames = Mathf.CeilToInt(seconds * 60f);
            for (int i = 0; i < frames; i++)
            {
                // Layout only matters after a change and before a picture.
                World.Frame(1f / 60f, i < 3 || i == frames - 1);
            }
        }

        private static void Press(string map, string action)
        {
            InputActionMap owner = _input.FindActionMap(map, true);
            Check(owner.enabled, map + " controls are disabled for " + action);
            GameObject selected = EventSystem.current.currentSelectedGameObject;
            if (action == ActionIds.Submit)
            {
                EventSystem.Send<ISubmitHandler>(selected, h => h.OnSubmit(new BaseEventData(EventSystem.current)));
            }

            owner.FindAction(action, true).Perform();
        }

        /// <summary>Walks the screen with the four directions, as a keyboard or gamepad player does.</summary>
        private static void CheckReachable(string screen)
        {
            GameObject start = EventSystem.current.currentSelectedGameObject;
            Check(start != null, screen + ": nothing is focused");
            var expected = new HashSet<GameObject>(Selectable.Active
                .Where(s => s.IsInteractable() && s.navigation.mode != Navigation.Mode.None).Select(s => s.gameObject));
            var visited = new HashSet<GameObject>();
            var queue = new Queue<GameObject>();
            queue.Enqueue(start);
            while (queue.Count > 0)
            {
                GameObject current = queue.Dequeue();
                if (current == null || !visited.Add(current))
                {
                    continue;
                }

                Selectable selectable = current.GetComponent<Selectable>();
                queue.Enqueue(selectable.FindSelectableOnUp()?.gameObject);
                queue.Enqueue(selectable.FindSelectableOnDown()?.gameObject);
                queue.Enqueue(selectable.FindSelectableOnLeft()?.gameObject);
                queue.Enqueue(selectable.FindSelectableOnRight()?.gameObject);
            }

            foreach (GameObject missed in expected.Where(e => !visited.Contains(e)))
            {
                Report(screen + ": not reachable without a mouse: " + CanvasPainter.PathOf(missed.transform));
            }

            foreach (GameObject foreign in visited.Where(v => !v.activeInHierarchy))
            {
                Report(screen + ": focus can move to a hidden control: " + CanvasPainter.PathOf(foreign.transform));
            }
        }

        private static void Save(string name)
        {
            foreach (string problem in CanvasPainter.FindOverflow())
            {
                Report("overflow " + problem);
            }

            foreach (string problem in CanvasPainter.FindOffScreen())
            {
                Report("off screen at " + Screen.width + "x" + Screen.height + " " + problem);
            }

            CanvasPainter.Save(Path.Combine(_output, name + ".png"));
            _images++;
        }

        private static void Report(string problem)
        {
            if (Reported.Add(problem))
            {
                Failures.Add(problem);
            }
        }

        private static void Check(bool condition, string message)
        {
            if (!condition)
            {
                Report(message);
            }
        }

        private static void CollectErrors(string stage)
        {
            foreach (string error in Debug.Errors)
            {
                Report(stage + ": " + error);
            }

            Debug.Errors.Clear();
        }
    }
}
