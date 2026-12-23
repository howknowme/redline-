using Redline.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using static Redline.UI.UiTokens;

namespace Redline.Editor.Building
{
    internal sealed class HudBuilder
    {
        private const int MarkCount = 13;

        private readonly UiFactory _ui;
        private readonly ScreenBuilder _screens;

        public HudBuilder(UiFactory ui, ScreenBuilder screens)
        {
            _ui = ui;
            _screens = screens;
        }

        private UiTheme Theme => _ui.Theme;

        public HudScreen Hud(Transform parent)
        {
            HudScreen screen = _screens.Screen<HudScreen>(parent, "Hud", out RectTransform content);
            Nodes.Wire(ref screen.readouts, Nodes.Component<CanvasGroup>(content, g =>
            {
                g.interactable = false;
                g.blocksRaycasts = false;
            }));

            RectTransform top = Nodes.Get(content, "ScoreGroup", r => r.TopCenter(0f, 32f, 640f, 232f));
            RectTransform dash = Nodes.Get(content, "DashGroup", r => r.BottomRight(48f, 40f, 440f, 400f));
            // Values change every frame; a separate canvas keeps the static screen out of the rebuild.
            Nodes.Canvas(top);
            Nodes.Canvas(dash);
            Nodes.WireAll(ref screen.scaledGroups, new[] { top, dash });

            Nodes.Wire(ref screen.score, Score(top, out RectTransform scoreRoot));
            Nodes.Wire(ref screen.scoreGroup, scoreRoot.gameObject);
            Nodes.Wire(ref screen.driftAngle, DriftAngle(top));
            Nodes.Wire(ref screen.dash, Dash(dash));
            Nodes.Wire(ref screen.dashGroup, dash.gameObject);
            Nodes.Wire(ref screen.tachometer, dash.Find("Tachometer").GetComponent<TachometerView>());
            return screen;
        }

        public TelemetryOverlay Telemetry(Transform parent)
        {
            RectTransform root = Nodes.Get(parent, "Telemetry", r => r.Stretch());
            Nodes.Canvas(root);
            _ui.Shape(root, "Shade", Palette.WithAlpha(Palette.GraphiteBlack, 0.75f), r => r.TopLeft(24f, 24f, 680f, 176f));
            TMP_Text output = _ui.Text(root, "Output", Theme.Text, UiTokens.Type.Caption, r => r.TopLeft(48f, 44f, 640f, 144f),
                align: TextAlignmentOptions.TopLeft);
            TelemetryOverlay overlay = Nodes.Component<TelemetryOverlay>(root);
            Nodes.Wire(ref overlay.output, output);
            return overlay;
        }

        private ScoreView Score(RectTransform parent, out RectTransform root)
        {
            root = Nodes.Get(parent, "Score", r => r.Stretch());
            Color dark = Palette.WithAlpha(Palette.GraphiteBlack, Opacity.HudShade);
            Color clear = Palette.WithAlpha(Palette.GraphiteBlack, 0f);
            _ui.Shape(root, "ShadeLeft", clear, r => r.TopCenter(-150f, -32f, 300f, 200f), fadeTo: dark);
            _ui.Shape(root, "ShadeRight", dark, r => r.TopCenter(150f, -32f, 300f, 200f), fadeTo: clear);

            // Points and multiplier stay centered together at any length.
            RectTransform row = Nodes.Get(root, "Row", r => r.TopCenter(0f, 12f, 640f, 76f));
            Nodes.Component<HorizontalLayoutGroup>(row, group =>
            {
                group.spacing = Spacing.Medium;
                group.childAlignment = TextAnchor.MiddleCenter;
                group.childControlWidth = true;
                group.childControlHeight = true;
                group.childForceExpandWidth = false;
                group.childForceExpandHeight = true;
            });
            TMP_Text points = _ui.Text(row, "Points", Theme.Display, UiTokens.Type.HudScore, r => r.Stretch(), slanted: true);
            RectTransform combo = Nodes.Get(row, "Combo", r => r.Stretch());
            Nodes.Component<LayoutElement>(combo, e => e.preferredWidth = 88f);
            CanvasGroup comboGroup = Nodes.Component<CanvasGroup>(combo);
            TMP_Text multiplier = _ui.Text(combo, "Multiplier", Theme.Display, UiTokens.Type.HudScore, r => r.Stretch(),
                slanted: true, color: Palette.RacingRed);

            _ui.Shape(root, "TimeTrack", Palette.WithAlpha(Palette.WarmWhite, 0.25f), r => r.TopCenter(0f, 104f, 360f, 6f), Size.Skew);
            SkewedGraphic line = _ui.Shape(root, "TimeLine", Palette.RacingRed, r => r.TopCenter(0f, 104f, 360f, 6f), Size.Skew);
            TMP_Text total = _ui.Text(root, "Total", Theme.TextBold, UiTokens.Type.Tab, r => r.TopCenter(0f, 122f, 480f, 28f),
                align: TextAlignmentOptions.Capline);

            ScoreView view = Nodes.Component<ScoreView>(root, v => v.lineWidth = 360f);
            Nodes.Wire(ref view.pointsText, points);
            Nodes.Wire(ref view.multiplierText, multiplier);
            Nodes.Wire(ref view.timeLine, line.rectTransform);
            Nodes.Wire(ref view.comboGroup, comboGroup);
            Nodes.Wire(ref view.totalText, total);
            return view;
        }

        private DriftAngleView DriftAngle(RectTransform parent)
        {
            RectTransform root = Nodes.Get(parent, "DriftAngle", r => r.TopCenter(0f, 164f, 360f, 64f));
            CanvasGroup group = Nodes.Component<CanvasGroup>(root);
            _ui.Shape(root, "Axis", Palette.WithAlpha(Palette.WarmWhite, 0.5f), r => r.TopCenter(0f, 14f, 320f, 2f));
            for (int i = -4; i <= 4; i++)
            {
                float x = i * 40f;
                float height = i == 0 ? 20f : i % 2 == 0 ? 14f : 8f;
                _ui.Shape(root, "Tick" + (i + 4), Palette.WarmWhite, r => r.TopCenter(x, 14f - (height * 0.5f), 2f, height));
            }

            SkewedGraphic pointer = _ui.Shape(root, "Pointer", Palette.RacingRed, r => r.TopCenter(0f, 0f, 10f, 28f), Size.Skew);
            TMP_Text value = _ui.Text(root, "Value", Theme.TextBold, UiTokens.Type.Label, r => r.TopCenter(0f, 36f, 120f, 28f),
                align: TextAlignmentOptions.Capline);
            DriftAngleView view = Nodes.Component<DriftAngleView>(root, v => v.halfWidth = 160f);
            Nodes.Wire(ref view.pointer, pointer.rectTransform);
            Nodes.Wire(ref view.valueText, value);
            Nodes.Wire(ref view.group, group);
            return view;
        }

        private DashView Dash(RectTransform root)
        {
            RectTransform tach = Nodes.Get(root, "Tachometer", r => r.TopLeft(60f, 0f, Size.Tachometer, Size.Tachometer));
            Nodes.Component<ArcGraphic>(Nodes.Get(tach, "Disc", r => r.Stretch()), a =>
            {
                a.color = Palette.WithAlpha(Palette.GraphiteBlack, 0.42f);
                a.raycastTarget = false;
                a.SetArc(TachometerView.StartAngle, TachometerView.EndAngle, Size.Tachometer * 0.5f);
            });
            ArcGraphic scale = Arc(tach, "Scale", Palette.WarmWhite, 4f);
            ArcGraphic redZone = Arc(tach, "RedZone", Palette.RacingRed, 12f);
            var marks = new TMP_Text[MarkCount];
            for (int i = 0; i < MarkCount; i++)
            {
                marks[i] = _ui.Text(tach, "Mark" + i, Theme.TextBold, UiTokens.Type.Caption, r => r.Center(0f, 0f, 40f, 28f),
                    align: TextAlignmentOptions.Capline, slanted: true);
            }

            RectTransform needle = Nodes.Get(tach, "Needle", r => r.Center(0f, 0f, 4f, 4f));
            // A feathered line: a plain rectangle would show steps when rotated.
            RectTransform blade = Nodes.Get(needle, "Blade", r =>
            {
                r.Center(0f, 0f, 124f, 6f);
                r.pivot = new Vector2(0f, 0.5f);
                r.anchoredPosition = Vector2.zero;
            });
            Nodes.Component<PolylineGraphic>(blade, p =>
            {
                p.color = Palette.RacingRed;
                p.raycastTarget = false;
                p.Thickness = 5f;
                p.SetPoints(new[] { new Vector2(0f, 0.5f), new Vector2(1f, 0.5f) }, false);
            });
            Nodes.Component<ArcGraphic>(Nodes.Get(needle, "Hub", r => r.Center(0f, 0f, 20f, 20f)), a =>
            {
                a.color = Palette.RacingRed;
                a.raycastTarget = false;
                a.SetArc(360f, 0f, 10f);
            });
            TachometerView tachometer = Nodes.Component<TachometerView>(tach, t => t.markRadius = 120f);
            Nodes.Wire(ref tachometer.scale, scale);
            Nodes.Wire(ref tachometer.redZone, redZone);
            Nodes.Wire(ref tachometer.needle, needle);
            Nodes.WireAll(ref tachometer.marks, marks);

            // Readouts sit on their own dark plate, so they stay legible over smoke and sky.
            _ui.Shape(root, "ReadoutShade", Palette.WithAlpha(Palette.GraphiteBlack, 0.6f), r => r.TopLeft(64f, 216f, 344f, 152f), Size.Skew);
            TMP_Text speed = _ui.Text(root, "Speed", Theme.Display, UiTokens.Type.HudSpeed, r => r.TopLeft(88f, 228f, 176f, 80f),
                align: TextAlignmentOptions.Capline, slanted: true);
            TMP_Text unit = _ui.Text(root, "Unit", Theme.Text, UiTokens.Type.Tab, r => r.TopLeft(80f, 322f, 176f, 32f),
                align: TextAlignmentOptions.Capline, slanted: true);
            SkewedGraphic gearFrame = _ui.Shape(root, "GearFrame", Palette.WarmWhite, r => r.TopLeft(288f, 232f, 92f, 80f), Size.Skew, 3f);
            TMP_Text gear = _ui.Text(gearFrame.transform, "Gear", Theme.Display, 68f, r => r.Stretch(),
                align: TextAlignmentOptions.Capline, slanted: true);
            SkewedGraphic brake = _ui.Shape(root, "Handbrake", Palette.WithAlpha(Palette.GraphiteBlack, Opacity.HudShade),
                r => r.TopLeft(262f, 324f, 128f, 32f), Size.Skew);
            TMP_Text brakeText = _ui.Text(brake.transform, "Label", Theme.TextBold, 20f, r => r.Stretch(), "hud.handbrake",
                TextAlignmentOptions.Capline);

            DashView view = Nodes.Component<DashView>(root);
            Nodes.Wire(ref view.speedText, speed);
            Nodes.Wire(ref view.unitText, unit);
            Nodes.Wire(ref view.gearText, gear);
            Nodes.Wire(ref view.handbrakePlate, brake);
            Nodes.Wire(ref view.handbrakeText, brakeText);
            return view;
        }

        private static ArcGraphic Arc(RectTransform parent, string name, Color color, float thickness) =>
            Nodes.Component<ArcGraphic>(Nodes.Get(parent, name, r => r.Stretch()), a =>
            {
                a.color = color;
                a.raycastTarget = false;
                a.SetArc(TachometerView.StartAngle, TachometerView.EndAngle, thickness);
            });
    }
}
