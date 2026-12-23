using Redline.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using static Redline.UI.UiTokens;

namespace Redline.Editor.Building
{
    /// <summary>Builds menu screens. Coordinates follow References/REDLINE.png scaled to 1920x1080.</summary>
    internal sealed class ScreenBuilder
    {
        private readonly UiFactory _ui;

        public ScreenBuilder(UiFactory ui) => _ui = ui;

        private UiTheme Theme => _ui.Theme;

        public T Screen<T>(Transform parent, string name, out RectTransform content) where T : UiScreen
        {
            RectTransform root = Layer(parent, name);
            T screen = Nodes.Component<T>(root);
            content = Nodes.Get(root, "Content", r => r.Stretch());
            Nodes.Wire(ref screen.content, content);
            return screen;
        }

        public MainMenuScreen MainMenu(Transform parent)
        {
            MainMenuScreen screen = Screen<MainMenuScreen>(parent, "MainMenu", out RectTransform content);
            Background(screen.transform, r => _ui.Shade(r, 0.16f, Size.MenuFade, 0.98f));
            _ui.Title(content, "Logo", "brand.logo", UiTokens.Type.Logo, Spacing.MarginX + 12f, 92f);
            _ui.Text(content, "Tagline", Theme.Text, UiTokens.Type.Tab, r => r.TopLeft(Spacing.MarginX + 12f, 252f, 560f, 32f),
                "brand.tagline", slanted: true, spacing: 42f);
            _ui.Divider(content, "TaglineMark", r => r.TopLeft(Spacing.MarginX + 12f, 324f, 98f, Size.Hairline));

            Nodes.Wire(ref screen.raceButton, MenuItem(content, "Race", "menu.race", 0, 412f));
            Nodes.Wire(ref screen.garageButton, MenuItem(content, "Garage", "menu.garage", 1, 412f));
            Nodes.Wire(ref screen.recordsButton, MenuItem(content, "Records", "menu.records", 2, 412f));
            Nodes.Wire(ref screen.settingsButton, MenuItem(content, "Settings", "menu.settings", 3, 412f));
            Nodes.Wire(ref screen.exitButton, MenuItem(content, "Exit", "menu.exit", 4, 412f));
            Nodes.Wire(ref screen.firstSelected, screen.raceButton);
            return screen;
        }

        public PauseScreen Pause(Transform parent)
        {
            PauseScreen screen = Screen<PauseScreen>(parent, "Pause", out RectTransform content);
            Background(screen.transform, r =>
            {
                _ui.Shape(r, "Dim", Palette.WithAlpha(Palette.GraphiteBlack, Opacity.PauseShade), d => d.Stretch(), raycast: true);
                _ui.Shade(r, 0.16f, Size.MenuFade, 0.85f);
            });
            _ui.Title(content, "Title", "pause.title", UiTokens.Type.Title, Spacing.MarginX + 12f, 92f);
            _ui.Divider(content, "TitleDivider", r => r.TopLeft(Spacing.MarginX + 12f, 252f, 98f, Size.Hairline));
            Nodes.Wire(ref screen.resumeButton, MenuItem(content, "Resume", "pause.resume", 0, 316f, Size.PauseItemWidth));
            Nodes.Wire(ref screen.restartButton, MenuItem(content, "Restart", "pause.restart", 1, 316f, Size.PauseItemWidth));
            Nodes.Wire(ref screen.settingsButton, MenuItem(content, "Settings", "menu.settings", 2, 316f, Size.PauseItemWidth));
            Nodes.Wire(ref screen.finishButton, MenuItem(content, "Finish", "pause.finish", 3, 316f, Size.PauseItemWidth));
            Nodes.Wire(ref screen.menuButton, MenuItem(content, "Menu", "pause.menu", 4, 316f, Size.PauseItemWidth));
            Nodes.Wire(ref screen.firstSelected, screen.resumeButton);
            return screen;
        }

        public GarageScreen Garage(Transform parent)
        {
            GarageScreen screen = Screen<GarageScreen>(parent, "Garage", out RectTransform content);
            const float left = 64f;
            const float width = 525f;
            // The free part of the screen turns the camera around the car.
            RectTransform orbit = Nodes.Get(screen.transform, "OrbitArea", r => r.Stretch(Size.GarageWidth));
            orbit.SetAsFirstSibling();
            Nodes.Component<SkewedGraphic>(orbit, g =>
            {
                g.color = Color.clear;
                g.raycastTarget = true;
            });
            Nodes.Component<OrbitArea>(orbit);

            _ui.Shape(content, "Panel", Palette.GraphiteBlack,
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), -Timing.ScreenShift, 0f, -Size.GarageWidth, 0f), raycast: true);
            _ui.Title(content, "Title", "garage.title", UiTokens.Type.Title, Spacing.MarginX, 84f);
            _ui.Divider(content, "TitleDivider", r => r.TopLeft(Spacing.MarginX, 212f, width - 24f, Size.Hairline));

            string[] pages = { "Appearance", "Suspension", "Wheels", "Transmission", "Engine", "Steering" };
            string[] keys =
            {
                "garage.category.appearance", "garage.category.suspension", "garage.category.wheels",
                "garage.category.transmission", "garage.category.engine", "garage.category.steering",
            };
            screen.scroll = _ui.ScrollList(content, "Parameters",
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), left, 344f, -(left + width + 24f), 316f), pages, 0f,
                out RectTransform[] pageRects);
            Nodes.Wire(ref screen.categories, _ui.Tabs(content, "Categories", r => r.TopLeft(Spacing.MarginX, 232f, width, 96f),
                keys, pages, 3, 175f, 48f, pageRects, 24f));
            RectTransform note = Nodes.Get(pageRects[4], "EmptyNote", r => r.Stretch());
            Nodes.Component<LayoutElement>(note, e => e.preferredHeight = 120f);
            _ui.Text(note, "Text", Theme.Text, UiTokens.Type.Body, r => r.Stretch(24f, 16f, 16f), "garage.engine_empty",
                TextAlignmentOptions.TopLeft, color: Palette.TextMuted, wrap: true);

            _ui.Divider(content, "ListDivider", r => r.BottomLeft(Spacing.MarginX, 304f, width - 24f, Size.Hairline));
            if (screen.presetRow == null)
            {
                Transform existing = content.Find("Preset");
                screen.presetRow = existing != null ? existing.GetComponent<DropdownRow>() : CreatePresetRow(content, left, width);
            }

            Nodes.Wire(ref screen.savePresetButton, _ui.Button(content, "SavePreset", "garage.preset.save",
                ButtonVariant.Secondary, r => r.BottomLeft(Spacing.MarginX + 8f, 172f, 240f, 48f), 28f));
            Nodes.Wire(ref screen.deletePresetButton, _ui.Button(content, "DeletePreset", "garage.preset.delete",
                ButtonVariant.Secondary, r => r.BottomLeft(Spacing.MarginX + 260f, 172f, 233f, 48f), 28f));
            Nodes.Wire(ref screen.applyButton, _ui.Button(content, "Apply", "common.apply", ButtonVariant.Primary,
                r => r.BottomLeft(Spacing.MarginX + 8f, 92f, 208f, 64f), 30f));
            Nodes.Wire(ref screen.resetButton, _ui.Button(content, "Reset", "common.reset", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 230f, 92f, 144f, 64f), 24f));
            Nodes.Wire(ref screen.backButton, _ui.Button(content, "Back", "common.back", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 388f, 92f, 105f, 64f), 24f));
            Nodes.Wire(ref screen.statusText, _ui.Text(content, "Status", Theme.Text, UiTokens.Type.Caption,
                r => r.BottomLeft(Spacing.MarginX, 20f, width - 24f, 60f), align: TextAlignmentOptions.Left,
                color: Palette.TextMuted, wrap: true));
            Nodes.Wire(ref screen.firstSelected, screen.categories.tabs[0]);
            return screen;
        }

        public SettingsScreen Settings(Transform parent)
        {
            SettingsScreen screen = Screen<SettingsScreen>(parent, "Settings", out RectTransform content);
            Background(screen.transform, r => _ui.Shade(r, 0.62f, 0.86f, 0.98f));
            const float width = 1120f;
            _ui.Title(content, "Title", "settings.title", UiTokens.Type.Title, Spacing.MarginX, 84f);
            _ui.Divider(content, "TitleDivider", r => r.TopLeft(Spacing.MarginX, 212f, width, Size.Hairline));

            string[] pages = { "Graphics", "Audio", "Controls", "Interface", "Gameplay" };
            string[] keys =
            {
                "settings.section.graphics", "settings.section.audio", "settings.section.controls",
                "settings.section.interface", "settings.section.gameplay",
            };
            screen.scroll = _ui.ScrollList(content, "Options",
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), Spacing.MarginX, 304f, -(Spacing.MarginX + width + 24f), 192f),
                pages, 0f, out RectTransform[] pageRects);
            Nodes.Wire(ref screen.sections, _ui.Tabs(content, "Sections", r => r.TopLeft(Spacing.MarginX, 232f, width, 56f), keys,
                pages, 5, 224f, 56f, pageRects));

            RectTransform header = Nodes.Get(pageRects[2], "BindingsHeader", r => r.Stretch());
            Nodes.Component<LayoutElement>(header, e => e.preferredHeight = 72f);
            _ui.Text(header, "Keyboard", Theme.TextBold, UiTokens.Type.Caption,
                r => r.Between(new Vector2(0.44f, 0f), new Vector2(0.71f, 1f), 0f, 24f), "controls.keyboard",
                TextAlignmentOptions.Capline, color: Palette.TextMuted, spacing: 4f);
            _ui.Text(header, "Gamepad", Theme.TextBold, UiTokens.Type.Caption,
                r => r.Between(new Vector2(0.73f, 0f), Vector2.one, 0f, 24f, 16f), "controls.gamepad",
                TextAlignmentOptions.Capline, color: Palette.TextMuted, spacing: 4f);
            Nodes.Wire(ref screen.bindingsHeader, header);

            _ui.Divider(content, "ListDivider", r => r.BottomLeft(Spacing.MarginX, 176f, width, Size.Hairline));
            Nodes.Wire(ref screen.applyButton, _ui.Button(content, "Apply", "common.apply", ButtonVariant.Primary,
                r => r.BottomLeft(Spacing.MarginX + 10f, 72f, 296f, 72f), 40f));
            Nodes.Wire(ref screen.revertButton, _ui.Button(content, "Revert", "settings.revert", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 322f, 72f, 232f, 72f), 30f));
            Nodes.Wire(ref screen.resetButton, _ui.Button(content, "ResetSection", "settings.reset_section",
                ButtonVariant.Secondary, r => r.BottomLeft(Spacing.MarginX + 570f, 72f, 320f, 72f), 30f));
            Nodes.Wire(ref screen.backButton, _ui.Button(content, "Back", "common.back", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 906f, 72f, 204f, 72f), 30f));
            Nodes.Wire(ref screen.statusText, _ui.Text(content, "Status", Theme.Text, UiTokens.Type.Caption,
                r => r.BottomLeft(Spacing.MarginX, 24f, width, 32f), color: Palette.TextMuted));
            Nodes.Wire(ref screen.firstSelected, screen.sections.tabs[0]);
            return screen;
        }

        public ResultsScreen Results(Transform parent)
        {
            ResultsScreen screen = Screen<ResultsScreen>(parent, "Results", out RectTransform content);
            Background(screen.transform, r => _ui.Shade(r, 0.3f, 0.56f, 0.98f));
            const float width = 784f;
            _ui.Title(content, "Title", "results.title", UiTokens.Type.Title, Spacing.MarginX, 92f);
            _ui.Divider(content, "TitleDivider", r => r.TopLeft(Spacing.MarginX, 268f, width, Size.Hairline));
            Nodes.Wire(ref screen.scoreText, _ui.Text(content, "Score", Theme.Display, UiTokens.Type.Score,
                r => r.TopLeft(Spacing.MarginX, 334f, width, 150f), slanted: true));
            SkewedGraphic badge = _ui.Shape(content, "RecordBadge", Palette.RacingRed,
                r => r.TopLeft(Spacing.MarginX + 556f, 284f, 216f, 44f), Size.Skew);
            _ui.Text(badge.transform, "Label", Theme.Display, 26f, r => r.Stretch(), "results.record",
                TextAlignmentOptions.Capline, true);
            Nodes.Wire(ref screen.recordBadge, badge.gameObject);
            _ui.Divider(content, "ScoreDivider", r => r.TopLeft(Spacing.MarginX, 540f, width, Size.Hairline));

            RectTransform map = Nodes.Get(content, "TrackMap", r => r.TopLeft(Spacing.MarginX + 4f, 584f, 312f, 180f));
            PolylineGraphic line = Nodes.Component<PolylineGraphic>(map, p =>
            {
                p.color = Palette.WarmWhite;
                p.raycastTarget = false;
                p.Thickness = 5f;
            });
            SkewedGraphic start = _ui.Shape(map, "Start", Palette.RacingRed, r => r.Center(0f, 0f, 12f, 20f), Size.Skew);
            TMP_Text missing = _ui.Text(content, "TrackMissing", Theme.Text, UiTokens.Type.Caption,
                r => r.TopLeft(Spacing.MarginX, 584f, 312f, 180f), "results.no_track", TextAlignmentOptions.Left,
                color: Palette.TextMuted, wrap: true);
            Nodes.Wire(ref screen.trackLine, line);
            Nodes.Wire(ref screen.startMarker, start.rectTransform);
            Nodes.Wire(ref screen.trackMissing, missing.gameObject);
            _ui.Divider(content, "MapDivider", r => r.TopLeft(Spacing.MarginX + 348f, 568f, Size.Hairline, 212f));

            Nodes.Wire(ref screen.bestDriftText, Stat(content, "BestDrift", "results.best_drift", 0));
            Nodes.Wire(ref screen.comboText, Stat(content, "MaxCombo", "results.max_combo", 1));
            Nodes.Wire(ref screen.durationText, Stat(content, "Duration", "results.duration", 2));
            Nodes.Wire(ref screen.lengthText, Stat(content, "TrackLength", "results.track_length", 3));
            Nodes.Wire(ref screen.personalBestText, Stat(content, "PersonalBest", "results.personal_best", 4));
            _ui.Divider(content, "StatsDivider", r => r.TopLeft(Spacing.MarginX, 804f, width, Size.Hairline));

            Nodes.Wire(ref screen.retryButton, _ui.Button(content, "Retry", "results.retry", ButtonVariant.Primary,
                r => r.TopLeft(Spacing.MarginX + 6f, 868f, 310f, 88f)));
            Nodes.Wire(ref screen.garageButton, _ui.Button(content, "Garage", "results.garage", ButtonVariant.Secondary,
                r => r.TopLeft(Spacing.MarginX + 336f, 868f, 160f, 88f), 28f));
            Nodes.Wire(ref screen.menuButton, _ui.Button(content, "Menu", "results.menu", ButtonVariant.Secondary,
                r => r.TopLeft(Spacing.MarginX + 516f, 868f, 268f, 88f), 28f));
            Nodes.Wire(ref screen.firstSelected, screen.retryButton);
            return screen;
        }

        public ConfirmDialog Dialog(Transform parent)
        {
            RectTransform root = Layer(parent, "Dialog");
            _ui.Shape(root, "Dim", Palette.WithAlpha(Palette.GraphiteBlack, 0.8f), r => r.Stretch(), raycast: true);
            RectTransform box = Nodes.Get(root, "Box", r => r.Center(0f, 0f, 960f, 400f));
            _ui.Shape(box, "Fill", Palette.GraphiteRaised, r => r.Stretch(), raycast: true);
            _ui.Shape(box, "Edge", Palette.RacingRed, r => r.Between(Vector2.zero, new Vector2(0f, 1f), 0f, 0f, -8f, 0f));
            TMP_Text title = _ui.Text(box, "Title", Theme.Display, UiTokens.Type.DialogTitle, r => r.TopLeft(64f, 56f, 848f, 56f),
                "dialog.exit.title", slanted: true);
            TMP_Text message = _ui.Text(box, "Message", Theme.Text, UiTokens.Type.Body, r => r.TopLeft(64f, 144f, 832f, 112f),
                align: TextAlignmentOptions.TopLeft, wrap: true);
            RedlineButton confirm = _ui.Button(box, "Confirm", "common.ok", ButtonVariant.Secondary,
                r => r.BottomLeft(72f, 48f, 380f, Size.ButtonHeight), 40f);
            RedlineButton cancel = _ui.Button(box, "Cancel", "common.cancel", ButtonVariant.Secondary,
                r => r.BottomLeft(476f, 48f, 380f, Size.ButtonHeight), 40f);

            ConfirmDialog dialog = Nodes.Component<ConfirmDialog>(root);
            Nodes.Wire(ref dialog.title, title.GetComponent<LocalizedText>());
            Nodes.Wire(ref dialog.message, message);
            Nodes.Wire(ref dialog.confirmButton, confirm);
            Nodes.Wire(ref dialog.cancelButton, cancel);
            Nodes.Wire(ref dialog.confirmLabel, confirm.label.GetComponent<LocalizedText>());
            Nodes.Wire(ref dialog.cancelLabel, cancel.label.GetComponent<LocalizedText>());
            return dialog;
        }

        public LoadingScreen Loading(Transform parent)
        {
            LoadingScreen screen = Screen<LoadingScreen>(parent, "Loading", out RectTransform content);
            Background(screen.transform, r => _ui.Shape(r, "Fill", Palette.GraphiteBlack, d => d.Stretch(), raycast: true));
            _ui.Title(content, "Title", "loading.title", UiTokens.Type.Title, Spacing.MarginX + 12f, 92f);
            _ui.Text(content, "Hint", Theme.Text, UiTokens.Type.Body, r => r.BottomLeft(Spacing.MarginX + 12f, 268f, 900f, 40f),
                "loading.hint", color: Palette.TextMuted);
            SkewedGraphic track = _ui.Shape(content, "Track", Palette.GraphiteLine,
                r => r.Between(Vector2.zero, new Vector2(1f, 0f), Spacing.MarginX + 12f, -248f, 264f, 236f), Size.Skew);
            SkewedGraphic fill = _ui.Shape(track.transform, "Fill", Palette.RacingRed,
                r => r.Between(Vector2.zero, new Vector2(0f, 1f)), Size.Skew);
            Nodes.Wire(ref screen.progressFill, fill.rectTransform);
            Nodes.Wire(ref screen.percentText, _ui.Text(content, "Percent", Theme.Display, UiTokens.Type.Action,
                r => r.BottomRight(Spacing.MarginX, 214f, 168f, 56f), align: TextAlignmentOptions.CaplineRight, slanted: true));
            Nodes.Wire(ref screen.cancelButton, _ui.Button(content, "Cancel", "common.cancel", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 22f, 72f, 296f, 72f), 30f));
            Nodes.Wire(ref screen.firstSelected, screen.cancelButton);
            return screen;
        }

        public RecordsScreen Records(Transform parent)
        {
            RecordsScreen screen = Screen<RecordsScreen>(parent, "Records", out RectTransform content);
            Background(screen.transform, r => _ui.Shade(r, 0.62f, 0.86f, 0.98f));
            const float width = 1120f;
            _ui.Title(content, "Title", "records.title", UiTokens.Type.Title, Spacing.MarginX, 84f);
            _ui.Divider(content, "TitleDivider", r => r.TopLeft(Spacing.MarginX, 212f, width, Size.Hairline));
            string[] pages = { "Tracks", "History", "Totals", "Achievements" };
            string[] keys =
            {
                "records.section.tracks", "records.section.history", "records.section.totals", "records.section.achievements",
            };
            RectTransform columns = Nodes.Get(content, "Columns", r => r.TopLeft(Spacing.MarginX, 304f, width, 40f));
            ColumnTitle(columns, "Drift", "records.column.drift", 0.4f, 0.62f);
            ColumnTitle(columns, "Combo", "records.column.combo", 0.62f, 0.74f);
            ColumnTitle(columns, "Score", "records.column.score", 0.8f, 1f);
            Nodes.Wire(ref screen.columns, columns.gameObject);
            screen.scroll = _ui.ScrollList(content, "List",
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), Spacing.MarginX, 348f, -(Spacing.MarginX + width + 24f), 192f),
                pages, 0f, out RectTransform[] pageRects);
            Nodes.Wire(ref screen.sections, _ui.Tabs(content, "Sections", r => r.TopLeft(Spacing.MarginX, 232f, width, 56f), keys,
                pages, 4, 280f, 56f, pageRects));
            Nodes.Wire(ref screen.emptyText, _ui.Text(content, "Empty", Theme.Text, UiTokens.Type.Body,
                r => r.TopLeft(Spacing.MarginX + 24f, 356f, 900f, 80f), "records.empty", TextAlignmentOptions.TopLeft,
                color: Palette.TextMuted, wrap: true));
            _ui.Divider(content, "ListDivider", r => r.BottomLeft(Spacing.MarginX, 176f, width, Size.Hairline));
            Nodes.Wire(ref screen.backButton, _ui.Button(content, "Back", "common.back", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 10f, 72f, 296f, 72f), 30f));
            Nodes.Wire(ref screen.firstSelected, screen.sections.tabs[0]);
            return screen;
        }

        public DevicesScreen Devices(Transform parent)
        {
            DevicesScreen screen = Screen<DevicesScreen>(parent, "Devices", out RectTransform content);
            Background(screen.transform, r => _ui.Shade(r, 0.62f, 0.86f, 0.98f));
            const float width = 1120f;
            _ui.Title(content, "Title", "devices.title", UiTokens.Type.Title, Spacing.MarginX, 84f);
            _ui.Divider(content, "TitleDivider", r => r.TopLeft(Spacing.MarginX, 212f, width, Size.Hairline));
            Nodes.Wire(ref screen.devicesText, _ui.Text(content, "Connected", Theme.Text, UiTokens.Type.Caption,
                r => r.TopLeft(Spacing.MarginX, 224f, width, 64f), align: TextAlignmentOptions.Left, color: Palette.TextMuted,
                wrap: true));
            screen.scroll = _ui.ScrollList(content, "List",
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), Spacing.MarginX, 304f, -(Spacing.MarginX + width + 24f), 192f),
                new[] { "Assignments" }, 0f, out RectTransform[] pages);
            Nodes.Wire(ref screen.list, pages[0]);
            _ui.Divider(content, "ListDivider", r => r.BottomLeft(Spacing.MarginX, 176f, width, Size.Hairline));
            Nodes.Wire(ref screen.createButton, _ui.Button(content, "Create", "devices.create", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 10f, 72f, 340f, 72f), 30f));
            Nodes.Wire(ref screen.deleteButton, _ui.Button(content, "Delete", "devices.delete", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 366f, 72f, 232f, 72f), 30f));
            Nodes.Wire(ref screen.clearButton, _ui.Button(content, "Clear", "devices.clear", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 614f, 72f, 260f, 72f), 30f));
            Nodes.Wire(ref screen.backButton, _ui.Button(content, "Back", "common.back", ButtonVariant.Secondary,
                r => r.BottomLeft(Spacing.MarginX + 890f, 72f, 220f, 72f), 30f));
            Nodes.Wire(ref screen.firstSelected, screen.backButton);
            return screen;
        }

        public ToastView Toasts(Transform parent)
        {
            RectTransform root = Nodes.Get(parent, "Toasts", r => r.Stretch());
            Nodes.Canvas(root);
            Nodes.Component<CanvasGroup>(root);
            RectTransform plate = Nodes.Get(root, "Plate", r => r.TopRight(Spacing.MarginX, 72f, 640f, 72f));
            _ui.Shape(plate, "Fill", Palette.WithAlpha(Palette.GraphiteRaised, 0.96f), r => r.Stretch());
            SkewedGraphic edge = _ui.Shape(plate, "Edge", Palette.WheelGold,
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), 0f, 0f, -6f, 0f));
            TMP_Text message = _ui.Text(plate, "Message", Theme.Text, UiTokens.Type.Caption, r => r.Stretch(28f, 4f, 20f, 4f),
                align: TextAlignmentOptions.Left, wrap: true);
            ToastView toasts = Nodes.Component<ToastView>(root);
            Nodes.Wire(ref toasts.theme, Theme);
            Nodes.Wire(ref toasts.plate, plate);
            Nodes.Wire(ref toasts.edge, edge);
            Nodes.Wire(ref toasts.message, message);
            return toasts;
        }

        /// <summary>Own canvas per layer: a hidden layer costs nothing and a moving one does not rebuild others.</summary>
        public static RectTransform Layer(Transform parent, string name)
        {
            RectTransform root = Nodes.Get(parent, name, r => r.Stretch());
            Nodes.Canvas(root);
            Nodes.Component<CanvasGroup>(root);
            Nodes.Component<GraphicRaycaster>(root);
            return root;
        }

        private static void Background(Transform screen, System.Action<RectTransform> build)
        {
            RectTransform background = Nodes.Get(screen, "Background", r => r.Stretch());
            background.SetAsFirstSibling();
            build(background);
        }

        private void ColumnTitle(RectTransform columns, string name, string key, float from, float to) =>
            _ui.Text(columns, name, Theme.TextBold, UiTokens.Type.Caption,
                r => r.Between(new Vector2(from, 0f), new Vector2(to, 1f), 0f, 0f, 16f), key, TextAlignmentOptions.CaplineRight,
                color: Palette.TextMuted, spacing: 4f);

        private RedlineButton MenuItem(Transform content, string name, string key, int index, float top,
            float width = Size.MenuItemWidth) =>
            _ui.Button(content, name, key, ButtonVariant.Menu,
                r => r.TopLeft(78f, top + (index * Size.MenuPitch), width, Size.MenuItemHeight));

        private TMP_Text Stat(Transform content, string name, string key, int index)
        {
            float y = 568f + (index * 44f);
            _ui.Text(content, name + "Label", Theme.Text, UiTokens.Type.Tab, r => r.TopLeft(Spacing.MarginX + 388f, y, 240f, 36f), key,
                color: Palette.TextMuted, spacing: 2f);
            return _ui.Text(content, name + "Value", Theme.TextBold, UiTokens.Type.Label,
                r => r.TopLeft(Spacing.MarginX + 604f, y, 180f, 36f), align: TextAlignmentOptions.CaplineRight);
        }

        private DropdownRow CreatePresetRow(RectTransform content, float left, float width)
        {
            var row = (DropdownRow)UnityEditor.PrefabUtility.InstantiatePrefab(Theme.dropdownRow, content);
            row.name = "Preset";
            var rect = (RectTransform)row.transform;
            rect.BottomLeft(left, 228f, width, Size.RowHeight);
            Nodes.CreatedCount++;
            return row;
        }
    }
}
