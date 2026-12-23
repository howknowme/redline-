using System;
using UnityEngine;

namespace Redline.Editor.Building
{
    /// <summary>
    /// Find-or-create helpers. An existing object is returned untouched, so running the setup again adds only
    /// what is missing and keeps manual changes.
    /// </summary>
    internal static class Nodes
    {
        private const int UiLayer = 5;

        /// <summary>Number of objects created since the last reset. Zero after a repeated setup.</summary>
        public static int CreatedCount { get; set; }

        public static RectTransform Get(Transform parent, string name, Action<RectTransform> configure)
        {
            Transform existing = parent.Find(name);
            if (existing != null)
            {
                return (RectTransform)existing;
            }

            var created = new GameObject(name, typeof(RectTransform)) { layer = UiLayer };
            var rect = (RectTransform)created.transform;
            rect.SetParent(parent, false);
            configure(rect);
            CreatedCount++;
            return rect;
        }

        public static T Component<T>(Component owner, Action<T> configure = null) where T : Component
        {
            T component = owner.GetComponent<T>();
            if (component == null)
            {
                component = owner.gameObject.AddComponent<T>();
                configure?.Invoke(component);
            }

            return component;
        }

        /// <summary>TextMeshPro needs the extra vertex channels on every canvas that draws text.</summary>
        public static Canvas Canvas(Component owner, Action<Canvas> configure = null) => Component<Canvas>(owner, canvas =>
        {
            canvas.additionalShaderChannels = AdditionalCanvasShaderChannels.TexCoord1
                | AdditionalCanvasShaderChannels.Normal | AdditionalCanvasShaderChannels.Tangent;
            configure?.Invoke(canvas);
        });

        /// <summary>Fills an empty reference and leaves an assigned one alone.</summary>
        public static void Wire<T>(ref T field, T value) where T : UnityEngine.Object
        {
            if (field == null)
            {
                field = value;
            }
        }

        public static void WireAll<T>(ref T[] field, T[] values) where T : UnityEngine.Object
        {
            bool complete = field != null && field.Length == values.Length && Array.TrueForAll(field, item => item != null);
            if (!complete)
            {
                field = values;
            }
        }
    }

    /// <summary>Placement with design coordinates: pixels at 1920x1080, y grows downwards from the top.</summary>
    internal static class RectPlacement
    {
        public static void TopLeft(this RectTransform rect, float x, float y, float width, float height) =>
            Set(rect, new Vector2(0f, 1f), new Vector2(x, -y), new Vector2(width, height));

        public static void TopRight(this RectTransform rect, float x, float y, float width, float height) =>
            Set(rect, new Vector2(1f, 1f), new Vector2(-x, -y), new Vector2(width, height));

        public static void TopCenter(this RectTransform rect, float x, float y, float width, float height) =>
            Set(rect, new Vector2(0.5f, 1f), new Vector2(x, -y), new Vector2(width, height));

        public static void BottomLeft(this RectTransform rect, float x, float y, float width, float height) =>
            Set(rect, Vector2.zero, new Vector2(x, y), new Vector2(width, height));

        public static void BottomRight(this RectTransform rect, float x, float y, float width, float height) =>
            Set(rect, new Vector2(1f, 0f), new Vector2(-x, y), new Vector2(width, height));

        public static void Center(this RectTransform rect, float x, float y, float width, float height) =>
            Set(rect, new Vector2(0.5f, 0.5f), new Vector2(x, -y), new Vector2(width, height));

        /// <summary>Fills the parent with margins.</summary>
        public static void Stretch(this RectTransform rect, float left = 0f, float top = 0f, float right = 0f, float bottom = 0f) =>
            Between(rect, Vector2.zero, Vector2.one, left, top, right, bottom);

        /// <summary>Fills a relative part of the parent with margins.</summary>
        public static void Between(this RectTransform rect, Vector2 min, Vector2 max, float left = 0f, float top = 0f,
            float right = 0f, float bottom = 0f)
        {
            rect.anchorMin = min;
            rect.anchorMax = max;
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.offsetMin = new Vector2(left, bottom);
            rect.offsetMax = new Vector2(-right, -top);
        }

        private static void Set(RectTransform rect, Vector2 anchor, Vector2 position, Vector2 size)
        {
            rect.anchorMin = anchor;
            rect.anchorMax = anchor;
            rect.pivot = anchor;
            rect.sizeDelta = size;
            rect.anchoredPosition = position;
        }
    }
}
