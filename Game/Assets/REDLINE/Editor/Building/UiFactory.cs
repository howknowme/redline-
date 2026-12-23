using System;
using Redline.UI;
using TMPro;
using UnityEngine;
using UnityEngine.UI;
using static Redline.UI.UiTokens;

namespace Redline.Editor.Building
{
    /// <summary>Builds the primitives every screen is made of.</summary>
    internal sealed class UiFactory
    {
        public UiFactory(UiTheme theme) => Theme = theme;

        public UiTheme Theme { get; }

        public SkewedGraphic Shape(Transform parent, string name, Color color, Action<RectTransform> place,
            float skew = 0f, float outline = 0f, bool raycast = false, Color? fadeTo = null)
        {
            RectTransform rect = Nodes.Get(parent, name, place);
            return Nodes.Component<SkewedGraphic>(rect, shape =>
            {
                shape.color = color;
                if (fadeTo.HasValue)
                {
                    shape.SetGradient(color, fadeTo.Value);
                }

                shape.Skew = skew;
                shape.Outline = outline;
                shape.raycastTarget = raycast;
            });
        }

        public void Divider(Transform parent, string name, Action<RectTransform> place) =>
            Shape(parent, name, Palette.WithAlpha(Palette.WarmWhite, 0.45f), place);

        /// <summary>Dark side of a screen: solid up to one share of the width, then fading out.</summary>
        public void Shade(Transform parent, float solidTo, float fadeTo, float alpha)
        {
            Color dark = Palette.WithAlpha(Palette.GraphiteBlack, alpha);
            Shape(parent, "ShadeSolid", dark, r => r.Between(Vector2.zero, new Vector2(solidTo, 1f)));
            Shape(parent, "ShadeFade", dark, r => r.Between(new Vector2(solidTo, 0f), new Vector2(fadeTo, 1f)),
                fadeTo: Palette.WithAlpha(Palette.GraphiteBlack, 0f));
        }

        public TMP_Text Text(Transform parent, string name, TMP_FontAsset font, float size, Action<RectTransform> place,
            string key = null, TextAlignmentOptions align = TextAlignmentOptions.CaplineLeft, bool slanted = false,
            Color? color = null, float spacing = 0f, bool wrap = false)
        {
            RectTransform rect = Nodes.Get(parent, name, place);
            TextMeshProUGUI text = Nodes.Component<TextMeshProUGUI>(rect, t =>
            {
                t.font = font;
                t.fontSize = size;
                t.alignment = align;
                t.fontStyle = slanted ? FontStyles.Italic : FontStyles.Normal;
                t.color = color ?? Palette.WarmWhite;
                t.characterSpacing = spacing;
                t.textWrappingMode = wrap ? TextWrappingModes.Normal : TextWrappingModes.NoWrap;
                t.overflowMode = TextOverflowModes.Overflow;
                t.raycastTarget = false;
                t.text = string.Empty;
            });
            if (!string.IsNullOrEmpty(key))
            {
                Nodes.Component<LocalizedText>(rect, l => l.key = key);
            }

            return text;
        }

        /// <summary>Slanted heading followed by the two red slashes of the brand.</summary>
        public void Title(Transform parent, string name, string key, float size, float x, float y)
        {
            float cap = size * 0.81f;
            RectTransform row = Nodes.Get(parent, name, r => r.TopLeft(x, y, 1000f, cap));
            Nodes.Component<HorizontalLayoutGroup>(row, group =>
            {
                group.spacing = size * 0.32f;
                group.childAlignment = TextAnchor.MiddleLeft;
                group.childControlWidth = true;
                group.childControlHeight = true;
                group.childForceExpandWidth = false;
                group.childForceExpandHeight = true;
            });
            Text(row, "Label", Theme.Display, size, r => r.Stretch(), key, slanted: true, spacing: -1f);
            RectTransform slashes = Nodes.Get(row, "Slashes", r => r.Stretch());
            Nodes.Component<LayoutElement>(slashes, e => e.preferredWidth = size * 0.44f);
            for (int i = 0; i < 2; i++)
            {
                float left = i * size * 0.21f;
                Shape(slashes, "Slash" + (i + 1), Palette.RacingRed,
                    r => r.Between(Vector2.zero, new Vector2(0f, 1f), left, 0f, -(left + (size * 0.12f)), 0f), 0.38f);
            }
        }

        public RedlineButton Button(Transform parent, string name, string key, ButtonVariant variant,
            Action<RectTransform> place, float fontSize = 0f)
        {
            RectTransform rect = Nodes.Get(parent, name, place);
            float skew = variant == ButtonVariant.Tab ? 0f : Size.Skew;
            SkewedGraphic plate = Nodes.Component<SkewedGraphic>(rect, p =>
            {
                p.Skew = skew;
                p.raycastTarget = true;
                float alpha = variant == ButtonVariant.Primary ? 1f : 0f;
                p.SetGradient(Palette.WithAlpha(Palette.RacingRed, alpha), Palette.WithAlpha(Palette.RedShade, alpha));
            });

            SkewedGraphic frame = null;
            if (variant == ButtonVariant.Primary || variant == ButtonVariant.Secondary)
            {
                frame = Shape(rect, "Frame", Palette.GraphiteLine, r => r.Stretch(), skew, Size.Hairline);
            }

            SkewedGraphic marker = null;
            if (variant == ButtonVariant.Menu)
            {
                marker = Shape(rect, "FocusMarker", Palette.WithAlpha(Palette.WarmWhite, 0f),
                    r => r.Between(Vector2.zero, new Vector2(0f, 1f), 0f, 0f, -8f, 0f), skew);
            }
            else if (variant == ButtonVariant.Tab)
            {
                marker = Shape(rect, "CurrentMarker", Palette.WithAlpha(Palette.RacingRed, 0f),
                    r => r.Between(Vector2.zero, new Vector2(1f, 0f), 0f, -4f, 0f, 0f));
            }

            bool isTab = variant == ButtonVariant.Tab;
            float size = fontSize > 0f ? fontSize : variant == ButtonVariant.Menu ? UiTokens.Type.Menu
                : isTab ? UiTokens.Type.Tab : UiTokens.Type.Action;
            TextAlignmentOptions align = isTab || variant == ButtonVariant.Secondary
                ? TextAlignmentOptions.Capline : TextAlignmentOptions.CaplineLeft;
            float pad = isTab || variant == ButtonVariant.Secondary ? 0f : 40f;
            TMP_Text label = Text(rect, "Label", isTab ? Theme.TextBold : Theme.Display, size, r => r.Stretch(pad), key, align,
                !isTab);

            RedlineButton button = Nodes.Component<RedlineButton>(rect, b =>
            {
                b.variant = variant;
                b.transition = Selectable.Transition.None;
                b.targetGraphic = plate;
            });
            Nodes.Wire(ref button.theme, Theme);
            Nodes.Wire(ref button.plate, plate);
            Nodes.Wire(ref button.frame, frame);
            Nodes.Wire(ref button.marker, marker);
            Nodes.Wire(ref button.label, label);
            return button;
        }

        /// <summary>Vertical list with a thin scrollbar. Pages are stacked inside the content.</summary>
        public ScrollRect ScrollList(Transform parent, string name, Action<RectTransform> place, string[] pageNames,
            float spacing, out RectTransform[] pages)
        {
            RectTransform root = Nodes.Get(parent, name, place);
            RectTransform viewport = Nodes.Get(root, "Viewport", r => r.Stretch(0f, 0f, 24f));
            Nodes.Component<RectMask2D>(viewport);
            // Receives drag and wheel between rows.
            Nodes.Component<SkewedGraphic>(viewport, g =>
            {
                g.color = Color.clear;
                g.raycastTarget = true;
            });
            RectTransform content = Nodes.Get(viewport, "Content", r =>
            {
                r.Between(new Vector2(0f, 1f), Vector2.one);
                r.pivot = new Vector2(0.5f, 1f);
            });
            Nodes.Component<VerticalLayoutGroup>(content, SetupColumn);
            Nodes.Component<ContentSizeFitter>(content, f => f.verticalFit = ContentSizeFitter.FitMode.PreferredSize);

            pages = new RectTransform[pageNames.Length];
            for (int i = 0; i < pageNames.Length; i++)
            {
                pages[i] = Nodes.Get(content, pageNames[i], r => r.Stretch());
                Nodes.Component<VerticalLayoutGroup>(pages[i], group =>
                {
                    SetupColumn(group);
                    group.spacing = spacing;
                });
            }

            Scrollbar bar = BuildScrollbar(root);
            ScrollRect scroll = Nodes.Component<ScrollRect>(root, s =>
            {
                s.horizontal = false;
                s.movementType = ScrollRect.MovementType.Clamped;
                s.scrollSensitivity = 60f;
                s.viewport = viewport;
                s.content = content;
                s.verticalScrollbar = bar;
                s.verticalScrollbarVisibility = ScrollRect.ScrollbarVisibility.AutoHide;
            });
            Nodes.Component<ScrollToFocus>(root);
            return scroll;
        }

        public TabStrip Tabs(Transform parent, string name, Action<RectTransform> place, string[] keys, string[] names,
            int columns, float columnWidth, float rowHeight, RectTransform[] pages, float fontSize = 0f)
        {
            RectTransform root = Nodes.Get(parent, name, place);
            var tabs = new RedlineButton[keys.Length];
            for (int i = 0; i < keys.Length; i++)
            {
                float x = i % columns * columnWidth;
                float y = i / columns * rowHeight;
                tabs[i] = Button(root, names[i], keys[i], ButtonVariant.Tab,
                    r => r.TopLeft(x, y, columnWidth - Spacing.Unit, rowHeight - Spacing.Unit), fontSize);
            }

            TabStrip strip = Nodes.Component<TabStrip>(root);
            Nodes.WireAll(ref strip.tabs, tabs);
            Nodes.WireAll(ref strip.pages, pages);
            return strip;
        }

        public static void SetupColumn(VerticalLayoutGroup group)
        {
            group.childControlWidth = true;
            group.childControlHeight = true;
            group.childForceExpandWidth = true;
            group.childForceExpandHeight = false;
        }

        private Scrollbar BuildScrollbar(RectTransform root)
        {
            SkewedGraphic track = Shape(root, "Scrollbar", Palette.WithAlpha(Palette.GraphiteLine, 0.6f),
                r => r.Between(new Vector2(1f, 0f), Vector2.one, -4f), raycast: true);
            RectTransform area = Nodes.Get(track.transform, "SlidingArea", r => r.Stretch());
            SkewedGraphic handle = Shape(area, "Handle", Palette.WarmWhite, r => r.Stretch(), raycast: true);
            return Nodes.Component<Scrollbar>(track, bar =>
            {
                bar.handleRect = handle.rectTransform;
                bar.targetGraphic = handle;
                bar.direction = Scrollbar.Direction.BottomToTop;
                bar.transition = Selectable.Transition.None;
                // The list follows the focused row, so the bar itself is for the mouse only.
                bar.navigation = new Navigation { mode = Navigation.Mode.None };
            });
        }
    }
}
