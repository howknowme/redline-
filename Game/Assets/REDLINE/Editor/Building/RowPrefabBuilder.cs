using System;
using System.IO;
using Redline.UI;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.UI;
using static Redline.UI.UiTokens;

namespace Redline.Editor.Building
{
    /// <summary>Creates the reusable row prefabs used by the garage and settings lists.</summary>
    internal sealed class RowPrefabBuilder
    {
        private const string Folder = "Assets/REDLINE/UI/Components/Prefabs";
        private const int SwatchCount = 5;

        private readonly UiFactory _ui;

        public RowPrefabBuilder(UiFactory ui) => _ui = ui;

        public void Build()
        {
            UiTheme theme = _ui.Theme;
            Nodes.Wire(ref theme.sliderRow, Prefab("SliderRow", Size.TallRowHeight, r => BuildSlider(r, false)));
            Nodes.Wire(ref theme.sliderRowWide, Prefab("SliderRowWide", Size.RowHeight, r => BuildSlider(r, true)));
            Nodes.Wire(ref theme.dropdownRow, Prefab("DropdownRow", Size.RowHeight, BuildDropdown));
            Nodes.Wire(ref theme.toggleRow, Prefab("ToggleRow", Size.RowHeight, BuildToggle));
            Nodes.Wire(ref theme.swatchRow, Prefab("SwatchRow", 136f, BuildSwatches));
            Nodes.Wire(ref theme.bindingRow, Prefab("BindingRow", Size.RowHeight, BuildBinding));
            Nodes.Wire(ref theme.valueRow, Prefab("ValueRow", Size.RowHeight, BuildValue));
            EditorUtility.SetDirty(theme);
        }

        private static T Prefab<T>(string name, float height, Func<RectTransform, T> build) where T : OptionRow
        {
            string path = Folder + "/" + name + ".prefab";
            T existing = AssetDatabase.LoadAssetAtPath<T>(path);
            if (existing != null)
            {
                return existing;
            }

            Directory.CreateDirectory(Folder);
            var root = new GameObject(name, typeof(RectTransform)) { layer = 5 };
            try
            {
                var rect = (RectTransform)root.transform;
                rect.sizeDelta = new Vector2(1000f, height);
                Nodes.Component<LayoutElement>(rect, e => e.preferredHeight = height);
                build(rect);
                PrefabUtility.SaveAsPrefabAsset(root, path);
                Nodes.CreatedCount++;
            }
            finally
            {
                UnityEngine.Object.DestroyImmediate(root);
            }

            return AssetDatabase.LoadAssetAtPath<T>(path);
        }

        private SliderRow BuildSlider(RectTransform root, bool wide)
        {
            SliderRow row = Nodes.Component<SliderRow>(root);
            BuildCommon(row, root, wide ? 0.42f : 0.7f, wide);

            // The selectable covers the whole row, so the row is one focus and hover target.
            RectTransform control = Control(row, root);
            RectTransform sliderRect = Nodes.Get(control, "Slider", r => r.Stretch());
            Highlight(sliderRect);
            RectTransform bar = Nodes.Get(sliderRect, "Bar", r =>
            {
                if (wide)
                {
                    r.Between(new Vector2(0.44f, 0.5f), new Vector2(1f, 0.5f), 0f, -10f, 152f, -10f);
                }
                else
                {
                    r.Between(Vector2.zero, new Vector2(1f, 0f), 16f, -42f, 16f, 22f);
                }
            });
            _ui.Shape(bar, "Track", Palette.GraphiteLine,
                r => r.Between(new Vector2(0f, 0.5f), new Vector2(1f, 0.5f), 0f, -2f, 0f, -2f));
            RectTransform fillArea = Nodes.Get(bar, "FillArea", r => r.Stretch());
            SkewedGraphic fill = _ui.Shape(fillArea, "Fill", Palette.RacingRed,
                r => r.Between(new Vector2(0f, 0.5f), new Vector2(1f, 0.5f), 0f, -2f, 0f, -2f));
            RectTransform handleArea = Nodes.Get(bar, "HandleArea", r => r.Stretch());
            SkewedGraphic handle = _ui.Shape(handleArea, "Handle", Palette.WarmWhite,
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), -8f, 0f, -8f, 0f), raycast: true);
            StepSlider slider = Nodes.Component<StepSlider>(sliderRect, s =>
            {
                s.transition = Selectable.Transition.None;
                s.targetGraphic = handle;
                s.fillRect = fill.rectTransform;
                s.handleRect = handle.rectTransform;
                s.direction = Slider.Direction.LeftToRight;
            });
            Nodes.Component<FocusHighlight>(sliderRect);
            WireHighlight(sliderRect);

            TMP_InputField input = BuildInput(control, wide, out TMP_Text value);
            Nodes.Wire(ref row.slider, slider);
            Nodes.Wire(ref row.input, input);
            Nodes.Wire(ref row.valueText, value);
            return row;
        }

        private TMP_InputField BuildInput(RectTransform control, bool wide, out TMP_Text value)
        {
            RectTransform root = Nodes.Get(control, "Value", r =>
            {
                if (wide)
                {
                    r.Between(new Vector2(1f, 0f), Vector2.one, -136f, 12f, 16f, 12f);
                }
                else
                {
                    r.TopRight(16f, 12f, 168f, 36f);
                }
            });
            SkewedGraphic hit = Nodes.Component<SkewedGraphic>(root, g =>
            {
                g.color = Color.clear;
                g.raycastTarget = true;
            });
            RectTransform area = Nodes.Get(root, "TextArea", r => r.Stretch());
            Nodes.Component<RectMask2D>(area);
            TMP_Text text = _ui.Text(area, "Text", _ui.Theme.Text, UiTokens.Type.Body, r => r.Stretch(),
                align: TextAlignmentOptions.CaplineRight);
            value = text;
            return Nodes.Component<TMP_InputField>(root, i =>
            {
                i.textViewport = area;
                i.textComponent = text;
                i.targetGraphic = hit;
                i.transition = Selectable.Transition.None;
                i.customCaretColor = true;
                i.caretColor = Palette.RacingRed;
                i.caretWidth = 3;
                i.selectionColor = Palette.WithAlpha(Palette.RacingRed, 0.6f);
                i.characterLimit = 12;
                // Typing is a mouse shortcut; keyboard and gamepad change the slider.
                i.navigation = new Navigation { mode = Navigation.Mode.None };
            });
        }

        private DropdownRow BuildDropdown(RectTransform root)
        {
            DropdownRow row = Nodes.Component<DropdownRow>(root);
            BuildCommon(row, root, 0.42f, true);
            RectTransform control = Control(row, root);
            RectTransform rect = Nodes.Get(control, "Dropdown", r => r.Stretch());
            Highlight(rect);
            RectTransform box = Nodes.Get(rect, "Box", r => r.Between(new Vector2(0.44f, 0f), Vector2.one, 0f, 10f, 16f, 10f));
            _ui.Shape(box, "Fill", Palette.GraphiteRaised, r => r.Stretch(), Size.Skew);
            _ui.Shape(box, "Frame", Palette.GraphiteLine, r => r.Stretch(), Size.Skew, Size.Hairline);
            TMP_Text caption = _ui.Text(box, "Caption", _ui.Theme.Text, UiTokens.Type.Label, r => r.Stretch(28f, 0f, 48f));
            caption.overflowMode = TextOverflowModes.Ellipsis;
            RectTransform arrow = Nodes.Get(box, "Arrow", r => r.Between(new Vector2(1f, 0.5f), new Vector2(1f, 0.5f), -44f, -6f, 26f, -6f));
            Nodes.Component<PolylineGraphic>(arrow, p =>
            {
                p.color = Palette.RacingRed;
                p.raycastTarget = false;
                p.Thickness = 4f;
                p.SetPoints(new[] { new Vector2(0f, 1f), new Vector2(0.5f, 0f), new Vector2(1f, 1f) }, false);
            });

            RectTransform template = BuildDropdownTemplate(box, out TMP_Text item);
            TMP_Dropdown dropdown = Nodes.Component<TMP_Dropdown>(rect, d =>
            {
                d.transition = Selectable.Transition.None;
                d.targetGraphic = rect.GetComponent<Graphic>();
                d.template = template;
                d.captionText = caption;
                d.itemText = item;
                d.alphaFadeSpeed = Timing.Focus;
            });
            Nodes.Component<FocusHighlight>(rect);
            WireHighlight(rect);
            Nodes.Wire(ref row.dropdown, dropdown);
            return row;
        }

        private RectTransform BuildDropdownTemplate(RectTransform box, out TMP_Text itemText)
        {
            RectTransform template = Nodes.Get(box, "Template", r =>
            {
                r.Between(Vector2.zero, new Vector2(1f, 0f));
                r.pivot = new Vector2(0.5f, 1f);
                r.sizeDelta = new Vector2(0f, 336f);
                r.anchoredPosition = new Vector2(0f, -Spacing.Unit);
            });
            Nodes.Component<SkewedGraphic>(template, g =>
            {
                g.color = Palette.GraphiteRaised;
                g.raycastTarget = true;
            });
            _ui.Shape(template, "Frame", Palette.GraphiteLine, r => r.Stretch(), 0f, Size.Hairline);
            RectTransform viewport = Nodes.Get(template, "Viewport", r => r.Stretch(2f, 2f, 2f, 2f));
            Nodes.Component<RectMask2D>(viewport);
            RectTransform content = Nodes.Get(viewport, "Content", r =>
            {
                r.Between(new Vector2(0f, 1f), Vector2.one);
                r.pivot = new Vector2(0.5f, 1f);
                r.sizeDelta = new Vector2(0f, 48f);
            });
            RectTransform item = Nodes.Get(content, "Item", r =>
            {
                r.Between(new Vector2(0f, 0.5f), new Vector2(1f, 0.5f));
                r.sizeDelta = new Vector2(0f, 48f);
            });
            SkewedGraphic background = Nodes.Component<SkewedGraphic>(item, g =>
            {
                g.color = Color.white;
                g.raycastTarget = true;
            });
            SkewedGraphic check = _ui.Shape(item, "Current", Palette.RacingRed,
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), 0f, 0f, -6f, 0f));
            itemText = _ui.Text(item, "Label", _ui.Theme.Text, UiTokens.Type.Label, r => r.Stretch(26f, 0f, 16f));
            Nodes.Component<Toggle>(item, t =>
            {
                t.targetGraphic = background;
                t.graphic = check;
                t.isOn = true;
                t.transition = Selectable.Transition.ColorTint;
                t.colors = new ColorBlock
                {
                    normalColor = Palette.WithAlpha(Palette.GraphiteRaised, 0f),
                    highlightedColor = Palette.RacingRed,
                    selectedColor = Palette.RacingRed,
                    pressedColor = Palette.RedShade,
                    disabledColor = Color.clear,
                    colorMultiplier = 1f,
                    fadeDuration = Timing.Press,
                };
            });
            Nodes.Component<ScrollRect>(template, s =>
            {
                s.viewport = viewport;
                s.content = content;
                s.horizontal = false;
                s.movementType = ScrollRect.MovementType.Clamped;
                s.scrollSensitivity = 48f;
            });
            Nodes.Component<ScrollToFocus>(template);
            template.gameObject.SetActive(false);
            return template;
        }

        private ToggleRow BuildToggle(RectTransform root)
        {
            ToggleRow row = Nodes.Component<ToggleRow>(root);
            BuildCommon(row, root, 0.42f, true);
            RectTransform control = Control(row, root);
            RectTransform rect = Nodes.Get(control, "Toggle", r => r.Stretch());
            Highlight(rect);
            SkewedGraphic track = _ui.Shape(rect, "Track", Palette.GraphiteLine,
                r => r.Between(new Vector2(0.44f, 0.5f), new Vector2(0.44f, 0.5f), 8f, -16f, -88f, -16f), Size.Skew);
            SkewedGraphic knob = _ui.Shape(track.transform, "Knob", Palette.WarmWhite, r => r.Center(0f, 0f, 32f, 24f), Size.Skew);
            TMP_Text value = _ui.Text(rect, "State", _ui.Theme.Text, UiTokens.Type.Label,
                r => r.Between(new Vector2(0.44f, 0f), Vector2.one, 116f, 0f, 16f));
            Toggle toggle = Nodes.Component<Toggle>(rect, t =>
            {
                t.transition = Selectable.Transition.None;
                t.targetGraphic = rect.GetComponent<Graphic>();
            });
            Nodes.Component<FocusHighlight>(rect);
            WireHighlight(rect);
            Nodes.Wire(ref row.theme, _ui.Theme);
            Nodes.Wire(ref row.toggle, toggle);
            Nodes.Wire(ref row.track, track);
            Nodes.Wire(ref row.knob, knob.rectTransform);
            Nodes.Wire(ref row.valueText, value);
            return row;
        }

        private SwatchRow BuildSwatches(RectTransform root)
        {
            SwatchRow row = Nodes.Component<SwatchRow>(root);
            BuildCommon(row, root, 0.5f, false);
            RectTransform control = Control(row, root);
            TMP_Text value = _ui.Text(control, "PaintName", _ui.Theme.Text, UiTokens.Type.Label,
                r => r.TopRight(16f, 12f, 240f, 36f), align: TextAlignmentOptions.CaplineRight, color: Palette.TextMuted);
            var swatches = new ColorSwatch[SwatchCount];
            for (int i = 0; i < SwatchCount; i++)
            {
                float x = 24f + (i * 92f);
                RectTransform rect = Nodes.Get(control, "Swatch" + (i + 1), r => r.TopLeft(x, 62f, 72f, 56f));
                SkewedGraphic fill = Nodes.Component<SkewedGraphic>(rect, g =>
                {
                    g.Skew = Size.Skew;
                    g.raycastTarget = true;
                });
                SkewedGraphic frame = _ui.Shape(rect, "Frame", Palette.TextMuted, r => r.Stretch(-5f, -5f, -5f, -5f), Size.Skew, 3f);
                RectTransform mark = Nodes.Get(rect, "Check", r => r.Center(0f, 0f, 26f, 18f));
                PolylineGraphic check = Nodes.Component<PolylineGraphic>(mark, p =>
                {
                    p.raycastTarget = false;
                    p.Thickness = 4f;
                    p.SetPoints(new[] { new Vector2(0f, 0.45f), new Vector2(0.36f, 0f), new Vector2(1f, 1f) }, false);
                });
                ColorSwatch swatch = Nodes.Component<ColorSwatch>(rect, s =>
                {
                    s.transition = Selectable.Transition.None;
                    s.targetGraphic = fill;
                });
                Nodes.Wire(ref swatch.fill, fill);
                Nodes.Wire(ref swatch.frame, frame);
                Nodes.Wire(ref swatch.check, check);
                swatches[i] = swatch;
            }

            Nodes.WireAll(ref row.swatches, swatches);
            Nodes.Wire(ref row.valueText, value);
            return row;
        }

        private BindingRow BuildBinding(RectTransform root)
        {
            BindingRow row = Nodes.Component<BindingRow>(root);
            BuildCommon(row, root, 0.42f, true);
            RectTransform control = Control(row, root);
            RedlineButton keyboard = _ui.Button(control, "Keyboard", null, ButtonVariant.Secondary,
                r => r.Between(new Vector2(0.44f, 0f), new Vector2(0.71f, 1f), 0f, 10f, 0f, 10f), UiTokens.Type.Label);
            RedlineButton gamepad = _ui.Button(control, "Gamepad", null, ButtonVariant.Secondary,
                r => r.Between(new Vector2(0.73f, 0f), Vector2.one, 0f, 10f, 16f, 10f), UiTokens.Type.Label);
            Nodes.Wire(ref row.keyboardButton, keyboard);
            Nodes.Wire(ref row.gamepadButton, gamepad);
            return row;
        }

        private ValueRow BuildValue(RectTransform root)
        {
            ValueRow row = Nodes.Component<ValueRow>(root);
            BuildCommon(row, root, 0.46f, true);
            RectTransform control = Control(row, root);
            RectTransform rect = Nodes.Get(control, "Button", r => r.Stretch());
            Highlight(rect);
            TMP_Text first = Column(rect, "FirstColumn", 0.46f, 0.62f, Palette.TextMuted);
            TMP_Text second = Column(rect, "SecondColumn", 0.62f, 0.74f, Palette.TextMuted);
            TMP_Text value = Column(rect, "Value", 0.7f, 1f, Palette.WarmWhite);
            SkewedGraphic meter = _ui.Shape(rect, "Meter", Palette.GraphiteLine,
                r => r.Between(new Vector2(0.46f, 0.5f), new Vector2(0.7f, 0.5f), 0f, -4f, 0f, -4f), Size.Skew);
            SkewedGraphic fill = _ui.Shape(meter.transform, "Fill", Palette.RacingRed,
                r => r.Between(Vector2.zero, new Vector2(0f, 1f)), Size.Skew);
            meter.gameObject.SetActive(false);
            RowButton button = Nodes.Component<RowButton>(rect, b =>
            {
                b.transition = Selectable.Transition.None;
                b.targetGraphic = rect.GetComponent<Graphic>();
            });
            Nodes.Component<FocusHighlight>(rect);
            WireHighlight(rect);
            Nodes.Wire(ref row.button, button);
            Nodes.Wire(ref row.labelText, row.label.GetComponent<TMP_Text>());
            Nodes.Wire(ref row.firstColumn, first);
            Nodes.Wire(ref row.secondColumn, second);
            Nodes.Wire(ref row.valueText, value);
            Nodes.Wire(ref row.meter, meter.gameObject);
            Nodes.Wire(ref row.meterFill, fill.rectTransform);
            return row;
        }

        private TMP_Text Column(RectTransform row, string name, float from, float to, Color color)
        {
            TMP_Text text = _ui.Text(row, name, _ui.Theme.Text, UiTokens.Type.Label,
                r => r.Between(new Vector2(from, 0f), new Vector2(to, 1f), 8f, 0f, 16f), align: TextAlignmentOptions.CaplineRight,
                color: color);
            text.overflowMode = TextOverflowModes.Ellipsis;
            return text;
        }

        /// <summary>Label on the left and the "not connected" note that replaces a missing control.</summary>
        private void BuildCommon(OptionRow row, RectTransform root, float labelShare, bool oneLine)
        {
            _ui.Shape(root, "Separator", Palette.WithAlpha(Palette.WarmWhite, 0.08f),
                r => r.Between(Vector2.zero, new Vector2(1f, 0f), 0f, -1f));
            TMP_Text label = _ui.Text(root, "Label", _ui.Theme.Text, UiTokens.Type.Label, r =>
            {
                if (oneLine)
                {
                    r.Between(Vector2.zero, new Vector2(labelShare, 1f), 24f);
                }
                else
                {
                    r.Between(new Vector2(0f, 1f), new Vector2(labelShare, 1f), 24f, 12f, 0f, -48f);
                }
            }, "common.reset", spacing: 2f);
            TMP_Text status = _ui.Text(root, "Status", _ui.Theme.Text, UiTokens.Type.Caption, r =>
            {
                if (oneLine)
                {
                    r.Between(new Vector2(0.44f, 0f), Vector2.one, 8f);
                }
                else
                {
                    r.Between(Vector2.zero, new Vector2(1f, 0f), 24f, -44f, 0f, 16f);
                }
            }, "common.not_connected", color: Palette.WheelGold, spacing: 2f);
            status.gameObject.SetActive(false);
            Nodes.Wire(ref row.label, label.GetComponent<LocalizedText>());
            Nodes.Wire(ref row.status, status.GetComponent<LocalizedText>());
        }

        private static RectTransform Control(OptionRow row, RectTransform root)
        {
            RectTransform control = Nodes.Get(root, "Control", r => r.Stretch());
            // Drawn under the label, because its focus tint covers the whole row.
            control.SetSiblingIndex(1);
            Nodes.Wire(ref row.control, Nodes.Component<CanvasGroup>(control));
            return control;
        }

        private void Highlight(RectTransform rect)
        {
            Nodes.Component<SkewedGraphic>(rect, g =>
            {
                g.color = Palette.WithAlpha(Palette.WarmWhite, 0f);
                g.raycastTarget = true;
            });
            _ui.Shape(rect, "FocusEdge", Palette.WithAlpha(Palette.RacingRed, 0f),
                r => r.Between(Vector2.zero, new Vector2(0f, 1f), 0f, 0f, -6f, 0f));
        }

        private void WireHighlight(RectTransform rect)
        {
            FocusHighlight highlight = rect.GetComponent<FocusHighlight>();
            Nodes.Wire(ref highlight.theme, _ui.Theme);
            Nodes.Wire(ref highlight.background, rect.GetComponent<Graphic>());
            Nodes.Wire(ref highlight.edge, rect.Find("FocusEdge").GetComponent<Graphic>());
        }
    }
}
