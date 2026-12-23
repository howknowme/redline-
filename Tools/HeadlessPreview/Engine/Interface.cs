// Headless stand-in for UnityEngine.UI. Follows the documented behaviour of uGUI, not Unity code.
using System;
using System.Collections.Generic;
using System.Linq;
using HeadlessPreview;
using UnityEngine.Events;
using UnityEngine.EventSystems;

namespace UnityEngine
{
    public enum RenderMode { ScreenSpaceOverlay, ScreenSpaceCamera, WorldSpace }

    public enum TextAnchor { UpperLeft, UpperCenter, UpperRight, MiddleLeft, MiddleCenter, MiddleRight, LowerLeft, LowerCenter, LowerRight }

    [Flags]
    public enum AdditionalCanvasShaderChannels { None = 0, TexCoord1 = 1, TexCoord2 = 2, TexCoord3 = 4, Normal = 8, Tangent = 16 }

    public class CanvasRenderer : Component { }

    public class Canvas : Behaviour
    {
        public RenderMode renderMode { get; set; }
        public bool pixelPerfect { get; set; }
        public float scaleFactor { get; set; } = 1f;
        public AdditionalCanvasShaderChannels additionalShaderChannels { get; set; }

        public Canvas rootCanvas
        {
            get
            {
                Canvas result = this;
                for (Transform t = transform.parent; t != null; t = t.parent)
                {
                    Canvas found = t.GetComponent<Canvas>();
                    result = found != null ? found : result;
                }

                return result;
            }
        }

        public bool isRootCanvas => rootCanvas == this;
        public bool overrideSorting { get; set; }
        public int sortingOrder { get; set; }
    }

    public class CanvasGroup : Behaviour
    {
        private bool _interactable = true;

        public float alpha { get; set; } = 1f;
        public bool blocksRaycasts { get; set; } = true;
        public bool ignoreParentGroups { get; set; }

        public bool interactable
        {
            get => _interactable;
            set
            {
                _interactable = value;
                foreach (UIBehaviour behaviour in GetComponentsInChildren<UIBehaviour>(true))
                {
                    behaviour.RaiseCanvasGroupChanged();
                }
            }
        }
    }
}

namespace UnityEngine.UI
{
    public sealed class VertexHelper
    {
        internal readonly List<Vector3> Positions = new List<Vector3>();
        internal readonly List<Color32> Colors = new List<Color32>();
        internal readonly List<ushort> Indices = new List<ushort>();

        public int currentVertCount => Positions.Count;

        public void AddVert(Vector3 position, Color32 color, Vector4 uv0)
        {
            Positions.Add(position);
            Colors.Add(color);
        }

        public void AddTriangle(int a, int b, int c)
        {
            Indices.Add((ushort)a);
            Indices.Add((ushort)b);
            Indices.Add((ushort)c);
        }

        public void Clear()
        {
            Positions.Clear();
            Colors.Clear();
            Indices.Clear();
        }
    }

    [DisallowMultipleComponent, RequireComponent(typeof(RectTransform))]
    public abstract class Graphic : UIBehaviour
    {
        /// <summary>Color of the canvas renderer, multiplied with the vertex colors.</summary>
        internal Color Tint { get; set; } = Color.white;

        public virtual Color color { get; set; } = Color.white;
        public virtual bool raycastTarget { get; set; } = true;
        public RectTransform rectTransform => (RectTransform)transform;
        public Canvas canvas => GetComponentInParent<Canvas>(true);
        public virtual void SetVerticesDirty() { }
        public virtual void SetLayoutDirty() { }
        public virtual void SetAllDirty() { }
        public Rect GetPixelAdjustedRect() => rectTransform.rect;
        protected virtual void OnPopulateMesh(VertexHelper vh) { }
        internal void Populate(VertexHelper vh) => OnPopulateMesh(vh);
    }

    public abstract class MaskableGraphic : Graphic
    {
        public bool maskable { get; set; } = true;
    }

    public class Image : MaskableGraphic { }

    public class RectMask2D : UIBehaviour { }

    public class GraphicRaycaster : UIBehaviour { }

    public class CanvasScaler : UIBehaviour
    {
        public enum ScaleMode { ConstantPixelSize, ScaleWithScreenSize, ConstantPhysicalSize }

        public enum ScreenMatchMode { MatchWidthOrHeight, Expand, Shrink }

        public ScaleMode uiScaleMode { get; set; }
        public Vector2 referenceResolution { get; set; } = new Vector2(800f, 600f);
        public ScreenMatchMode screenMatchMode { get; set; }
        public float matchWidthOrHeight { get; set; }

        internal float Scale => uiScaleMode == ScaleMode.ConstantPixelSize ? 1f : (float)Math.Pow(2.0, Mathf.Lerp(
            (float)Math.Log(Screen.width / referenceResolution.x, 2.0),
            (float)Math.Log(Screen.height / referenceResolution.y, 2.0), matchWidthOrHeight));
    }

    public struct Navigation
    {
        [Flags]
        public enum Mode { None = 0, Horizontal = 1, Vertical = 2, Automatic = 3, Explicit = 4 }

        public Mode mode { get; set; }
        public bool wrapAround { get; set; }
        public Selectable selectOnUp { get; set; }
        public Selectable selectOnDown { get; set; }
        public Selectable selectOnLeft { get; set; }
        public Selectable selectOnRight { get; set; }
    }

    public struct ColorBlock
    {
        public Color normalColor { get; set; }
        public Color highlightedColor { get; set; }
        public Color pressedColor { get; set; }
        public Color selectedColor { get; set; }
        public Color disabledColor { get; set; }
        public float colorMultiplier { get; set; }
        public float fadeDuration { get; set; }
    }

    public class Selectable : UIBehaviour, IMoveHandler, ISelectHandler, IDeselectHandler, IPointerEnterHandler, IPointerExitHandler
    {
        public enum Transition { None, ColorTint, SpriteSwap, Animation }

        protected enum SelectionState { Normal, Highlighted, Pressed, Selected, Disabled }

        private static readonly List<Selectable> All = new List<Selectable>();

        [NonSerialized] private bool _groupsAllow = true;
        [NonSerialized] private bool _hasSelection;
        [NonSerialized] private bool _isInside;
        private bool _interactable = true;

        public Navigation navigation { get; set; } = new Navigation { mode = Navigation.Mode.Automatic };
        public Transition transition { get; set; } = Transition.ColorTint;
        public ColorBlock colors { get; set; }
        public Graphic targetGraphic { get; set; }

        public bool interactable
        {
            get => _interactable;
            set
            {
                if (_interactable == value)
                {
                    return;
                }

                _interactable = value;
                if (!value && EventSystem.current != null && EventSystem.current.currentSelectedGameObject == gameObject)
                {
                    EventSystem.current.SetSelectedGameObject(null);
                }

                Refresh(!World.IsPlaying);
            }
        }

        protected SelectionState currentSelectionState => !IsInteractable() ? SelectionState.Disabled
            : _hasSelection ? SelectionState.Selected : _isInside ? SelectionState.Highlighted : SelectionState.Normal;

        public virtual bool IsInteractable() => _groupsAllow && _interactable;

        public virtual void Select() => EventSystem.current?.SetSelectedGameObject(gameObject);

        protected override void OnEnable()
        {
            All.Add(this);
            _groupsAllow = GroupsAllow();
            _hasSelection = EventSystem.current != null && EventSystem.current.currentSelectedGameObject == gameObject;
            DoStateTransition(currentSelectionState, true);
        }

        protected override void OnDisable()
        {
            All.Remove(this);
            _hasSelection = false;
            _isInside = false;
            DoStateTransition(currentSelectionState, true);
        }

        protected override void OnCanvasGroupChanged()
        {
            bool allow = GroupsAllow();
            if (allow != _groupsAllow)
            {
                _groupsAllow = allow;
                Refresh(!World.IsPlaying);
            }
        }

        protected virtual void DoStateTransition(SelectionState state, bool instant)
        {
            if (transition == Transition.ColorTint && targetGraphic != null && World.IsPlaying)
            {
                targetGraphic.Tint = state == SelectionState.Selected ? colors.selectedColor
                    : state == SelectionState.Highlighted ? colors.highlightedColor
                    : state == SelectionState.Pressed ? colors.pressedColor
                    : state == SelectionState.Disabled ? colors.disabledColor : colors.normalColor;
            }
        }

        public virtual void OnSelect(BaseEventData eventData)
        {
            _hasSelection = true;
            Refresh(false);
        }

        public virtual void OnDeselect(BaseEventData eventData)
        {
            _hasSelection = false;
            Refresh(false);
        }

        public virtual void OnPointerEnter(PointerEventData eventData)
        {
            _isInside = true;
            Refresh(false);
        }

        public virtual void OnPointerExit(PointerEventData eventData)
        {
            _isInside = false;
            Refresh(false);
        }

        public virtual void OnMove(AxisEventData eventData)
        {
            Selectable target = null;
            switch (eventData.moveDir)
            {
                case MoveDirection.Left: target = FindSelectableOnLeft(); break;
                case MoveDirection.Right: target = FindSelectableOnRight(); break;
                case MoveDirection.Up: target = FindSelectableOnUp(); break;
                case MoveDirection.Down: target = FindSelectableOnDown(); break;
            }

            if (target != null && target.IsActive())
            {
                eventData.selectedObject = target.gameObject;
            }
        }

        public virtual Selectable FindSelectableOnLeft() =>
            Pick(navigation.selectOnLeft, Navigation.Mode.Horizontal, new Vector3(-1f, 0f));

        public virtual Selectable FindSelectableOnRight() =>
            Pick(navigation.selectOnRight, Navigation.Mode.Horizontal, new Vector3(1f, 0f));

        public virtual Selectable FindSelectableOnUp() =>
            Pick(navigation.selectOnUp, Navigation.Mode.Vertical, new Vector3(0f, 1f));

        public virtual Selectable FindSelectableOnDown() =>
            Pick(navigation.selectOnDown, Navigation.Mode.Vertical, new Vector3(0f, -1f));

        public Selectable FindSelectable(Vector3 direction)
        {
            Rect area = ((RectTransform)transform).rect;
            Vector3 origin = transform.TransformPoint(area.center + Vector2.Scale(area.size, new Vector2(direction.x, direction.y) * 0.5f));
            float bestScore = float.NegativeInfinity;
            Selectable best = null;
            foreach (Selectable candidate in All)
            {
                if (candidate == this || !candidate.IsInteractable() || candidate.navigation.mode == Navigation.Mode.None)
                {
                    continue;
                }

                Vector3 offset = candidate.transform.TransformPoint(((RectTransform)candidate.transform).rect.center) - origin;
                float dot = Vector3.Dot(direction, offset);
                if (dot > 0f && dot / offset.sqrMagnitude > bestScore)
                {
                    bestScore = dot / offset.sqrMagnitude;
                    best = candidate;
                }
            }

            return best;
        }

        internal static void ResetAll() => All.Clear();
        internal static IEnumerable<Selectable> Active => All;

        private Selectable Pick(Selectable explicitTarget, Navigation.Mode mode, Vector3 direction)
        {
            if (navigation.mode == Navigation.Mode.Explicit)
            {
                return explicitTarget;
            }

            return (navigation.mode & mode) != 0 ? FindSelectable(direction) : null;
        }

        private void Refresh(bool instant)
        {
            if (IsActive())
            {
                DoStateTransition(currentSelectionState, instant);
            }
        }

        private bool GroupsAllow()
        {
            for (Transform t = transform; t != null; t = t.parent)
            {
                CanvasGroup group = t.GetComponent<CanvasGroup>();
                if (group != null && group.enabled)
                {
                    if (!group.interactable)
                    {
                        return false;
                    }

                    if (group.ignoreParentGroups)
                    {
                        return true;
                    }
                }
            }

            return true;
        }
    }

    public class Slider : Selectable
    {
        public enum Direction { LeftToRight, RightToLeft, BottomToTop, TopToBottom }

        public class SliderEvent : UnityEvent<float> { }

        private float _value;

        public RectTransform fillRect { get; set; }
        public RectTransform handleRect { get; set; }
        public Direction direction { get; set; }
        public float minValue { get; set; }
        public float maxValue { get; set; } = 1f;
        public bool wholeNumbers { get; set; }
        public SliderEvent onValueChanged { get; set; } = new SliderEvent();
        public float normalizedValue => Mathf.InverseLerp(minValue, maxValue, value);

        public virtual float value
        {
            get => wholeNumbers ? Mathf.Round(_value) : _value;
            set => Set(value, true);
        }

        public virtual void SetValueWithoutNotify(float input) => Set(input, false);

        public override Selectable FindSelectableOnLeft() => null;
        public override Selectable FindSelectableOnRight() => null;

        private void Set(float input, bool notify)
        {
            float next = Mathf.Clamp(input, minValue, maxValue);
            next = wholeNumbers ? Mathf.Round(next) : next;
            bool changed = next != _value;
            _value = next;
            if (fillRect != null)
            {
                fillRect.anchorMin = new Vector2(0f, fillRect.anchorMin.y);
                fillRect.anchorMax = new Vector2(normalizedValue, fillRect.anchorMax.y);
            }

            if (handleRect != null)
            {
                handleRect.anchorMin = new Vector2(normalizedValue, handleRect.anchorMin.y);
                handleRect.anchorMax = new Vector2(normalizedValue, handleRect.anchorMax.y);
            }

            if (changed && notify)
            {
                onValueChanged.Invoke(value);
            }
        }
    }

    public class Toggle : Selectable, ISubmitHandler
    {
        public class ToggleEvent : UnityEvent<bool> { }

        private bool _isOn;

        public Graphic graphic { get; set; }
        public ToggleEvent onValueChanged { get; set; } = new ToggleEvent();

        public bool isOn
        {
            get => _isOn;
            set
            {
                if (_isOn != value)
                {
                    _isOn = value;
                    onValueChanged.Invoke(value);
                }
            }
        }

        public void SetIsOnWithoutNotify(bool value) => _isOn = value;
        public virtual void OnSubmit(BaseEventData eventData) => isOn = !isOn;
    }

    public class Scrollbar : Selectable
    {
        public enum Direction { LeftToRight, RightToLeft, BottomToTop, TopToBottom }

        public RectTransform handleRect { get; set; }
        public Direction direction { get; set; }
        public float value { get; set; }
        public float size { get; set; } = 0.2f;

        internal void Place()
        {
            float movement = value * (1f - size);
            handleRect.anchorMin = new Vector2(0f, movement);
            handleRect.anchorMax = new Vector2(1f, movement + size);
        }
    }

    public class ScrollRect : UIBehaviour, IScrollHandler
    {
        public enum MovementType { Unrestricted, Elastic, Clamped }

        public enum ScrollbarVisibility { Permanent, AutoHide, AutoHideAndExpandViewport }

        public RectTransform content { get; set; }
        public RectTransform viewport { get; set; }
        public bool horizontal { get; set; } = true;
        public bool vertical { get; set; } = true;
        public MovementType movementType { get; set; } = MovementType.Elastic;
        public float scrollSensitivity { get; set; } = 1f;
        public Scrollbar verticalScrollbar { get; set; }
        public ScrollbarVisibility verticalScrollbarVisibility { get; set; }
        public Vector2 velocity { get; set; }
        private float Hidden => content.rect.height - viewport.rect.height;

        public float verticalNormalizedPosition
        {
            get => Hidden <= 0f ? 1f : 1f - (content.anchoredPosition.y / Hidden);
            set => content.anchoredPosition = new Vector2(content.anchoredPosition.x, Mathf.Max(0f, Hidden) * (1f - value));
        }

        public void StopMovement() => velocity = Vector2.zero;

        public virtual void OnScroll(PointerEventData eventData)
        {
            content.anchoredPosition += new Vector2(0f, -eventData.scrollDelta.y * scrollSensitivity);
            Settle();
        }

        internal void Settle()
        {
            if (content == null || viewport == null)
            {
                return;
            }

            content.anchoredPosition = new Vector2(content.anchoredPosition.x,
                Mathf.Clamp(content.anchoredPosition.y, 0f, Mathf.Max(0f, Hidden)));
            if (verticalScrollbar != null)
            {
                verticalScrollbar.gameObject.SetActive(Hidden > 0.01f || verticalScrollbarVisibility == ScrollbarVisibility.Permanent);
                verticalScrollbar.size = Mathf.Clamp01(viewport.rect.height / Mathf.Max(1f, content.rect.height));
                verticalScrollbar.value = Mathf.Clamp01(verticalNormalizedPosition);
                verticalScrollbar.Place();
            }
        }
    }

    public interface ILayoutElement
    {
        void CalculateLayoutInputHorizontal();
        void CalculateLayoutInputVertical();
        float minWidth { get; }
        float preferredWidth { get; }
        float flexibleWidth { get; }
        float minHeight { get; }
        float preferredHeight { get; }
        float flexibleHeight { get; }
        int layoutPriority { get; }
    }

    public interface ILayoutController
    {
        void SetLayoutHorizontal();
        void SetLayoutVertical();
    }

    public class LayoutElement : UIBehaviour, ILayoutElement
    {
        public bool ignoreLayout { get; set; }
        public float minWidth { get; set; } = -1f;
        public float preferredWidth { get; set; } = -1f;
        public float flexibleWidth { get; set; } = -1f;
        public float minHeight { get; set; } = -1f;
        public float preferredHeight { get; set; } = -1f;
        public float flexibleHeight { get; set; } = -1f;
        public int layoutPriority { get; set; } = 1;
        public void CalculateLayoutInputHorizontal() { }
        public void CalculateLayoutInputVertical() { }
    }

    public class ContentSizeFitter : UIBehaviour, ILayoutController
    {
        public enum FitMode { Unconstrained, MinSize, PreferredSize }

        public FitMode horizontalFit { get; set; }
        public FitMode verticalFit { get; set; }
        public void SetLayoutHorizontal() => Fit(0, horizontalFit);
        public void SetLayoutVertical() => Fit(1, verticalFit);

        private void Fit(int axis, FitMode mode)
        {
            if (mode != FitMode.Unconstrained)
            {
                var rect = (RectTransform)transform;
                LayoutPass.Sizes(rect, axis, out float min, out float preferred, out _);
                rect.SetSizeWithCurrentAnchors((RectTransform.Axis)axis, mode == FitMode.MinSize ? min : preferred);
            }
        }
    }

    public class RectOffset
    {
        public RectOffset() { }

        public RectOffset(int left, int right, int top, int bottom)
        {
            this.left = left;
            this.right = right;
            this.top = top;
            this.bottom = bottom;
        }

        public int left { get; set; }
        public int right { get; set; }
        public int top { get; set; }
        public int bottom { get; set; }
        public int horizontal => left + right;
        public int vertical => top + bottom;
    }

    public abstract class LayoutGroup : UIBehaviour, ILayoutElement, ILayoutController
    {
        private readonly float[] _min = new float[2];
        private readonly float[] _preferred = new float[2];
        private readonly float[] _flexible = new float[2];

        public RectOffset padding { get; set; } = new RectOffset();
        public TextAnchor childAlignment { get; set; }
        public float minWidth => _min[0];
        public float preferredWidth => _preferred[0];
        public float flexibleWidth => _flexible[0];
        public float minHeight => _min[1];
        public float preferredHeight => _preferred[1];
        public float flexibleHeight => _flexible[1];
        public int layoutPriority => 0;
        public abstract void CalculateLayoutInputHorizontal();
        public abstract void CalculateLayoutInputVertical();
        public abstract void SetLayoutHorizontal();
        public abstract void SetLayoutVertical();

        protected RectTransform Area => (RectTransform)transform;

        protected List<RectTransform> Items => Area.Children.OfType<RectTransform>()
            .Where(c => c.gameObject.activeSelf && !(c.GetComponent<LayoutElement>()?.ignoreLayout ?? false)).ToList();

        protected void SetTotals(int axis, float min, float preferred, float flexible)
        {
            _min[axis] = min;
            _preferred[axis] = preferred;
            _flexible[axis] = flexible;
        }

        protected float TotalPreferred(int axis) => _preferred[axis];
        protected float TotalMin(int axis) => _min[axis];
        protected float TotalFlexible(int axis) => _flexible[axis];
        protected float Alignment(int axis) => axis == 0 ? (int)childAlignment % 3 * 0.5f : (int)childAlignment / 3 * 0.5f;
        protected float PaddingBefore(int axis) => axis == 0 ? padding.left : padding.top;
        protected float PaddingSum(int axis) => axis == 0 ? padding.horizontal : padding.vertical;

        protected float StartOffset(int axis, float required)
        {
            float surplus = Area.rect.size[axis] - (required + PaddingSum(axis));
            return PaddingBefore(axis) + (surplus * Alignment(axis));
        }

        protected static void Place(RectTransform child, int axis, float position, float? size)
        {
            child.anchorMin = With(child.anchorMin, axis, axis == 0 ? 0f : 1f);
            child.anchorMax = With(child.anchorMax, axis, axis == 0 ? 0f : 1f);
            if (size.HasValue)
            {
                child.sizeDelta = With(child.sizeDelta, axis, size.Value);
            }

            float extent = child.sizeDelta[axis];
            float anchored = axis == 0 ? position + (extent * child.pivot.x) : -position - (extent * (1f - child.pivot.y));
            child.anchoredPosition = With(child.anchoredPosition, axis, anchored);
        }

        private static Vector2 With(Vector2 vector, int axis, float value)
        {
            vector[axis] = value;
            return vector;
        }
    }

    public abstract class HorizontalOrVerticalLayoutGroup : LayoutGroup
    {
        public float spacing { get; set; }
        public bool childControlWidth { get; set; }
        public bool childControlHeight { get; set; }
        public bool childForceExpandWidth { get; set; } = true;
        public bool childForceExpandHeight { get; set; } = true;

        protected void Calculate(int axis, bool isVertical)
        {
            float padding = PaddingSum(axis);
            float min = padding, preferred = padding, flexible = 0f;
            bool along = isVertical == (axis == 1);
            List<RectTransform> items = Items;
            foreach (RectTransform child in items)
            {
                ChildSizes(child, axis, out float childMin, out float childPreferred, out float childFlexible);
                if (along)
                {
                    min += childMin + spacing;
                    preferred += childPreferred + spacing;
                    flexible += childFlexible;
                }
                else
                {
                    min = Mathf.Max(childMin + padding, min);
                    preferred = Mathf.Max(childPreferred + padding, preferred);
                    flexible = Mathf.Max(childFlexible, flexible);
                }
            }

            if (along && items.Count > 0)
            {
                min -= spacing;
                preferred -= spacing;
            }

            SetTotals(axis, min, Mathf.Max(min, preferred), flexible);
        }

        protected void Arrange(int axis, bool isVertical)
        {
            float size = Area.rect.size[axis];
            bool control = axis == 0 ? childControlWidth : childControlHeight;
            List<RectTransform> items = Items;
            if (isVertical != (axis == 1))
            {
                float inner = size - PaddingSum(axis);
                foreach (RectTransform child in items)
                {
                    ChildSizes(child, axis, out float min, out float preferred, out float flexible);
                    float required = Mathf.Clamp(inner, min, flexible > 0f ? size : preferred);
                    float start = StartOffset(axis, required);
                    Place(child, axis, control ? start : start + ((required - child.sizeDelta[axis]) * Alignment(axis)),
                        control ? required : (float?)null);
                }

                return;
            }

            float position = PaddingBefore(axis);
            float surplus = size - TotalPreferred(axis);
            float flexibleUnit = 0f;
            if (surplus > 0f)
            {
                if (TotalFlexible(axis) == 0f)
                {
                    position = StartOffset(axis, TotalPreferred(axis) - PaddingSum(axis));
                }
                else
                {
                    flexibleUnit = surplus / TotalFlexible(axis);
                }
            }

            float range = TotalPreferred(axis) - TotalMin(axis);
            float blend = range > 0f ? Mathf.Clamp01((size - TotalMin(axis)) / range) : 0f;
            foreach (RectTransform child in items)
            {
                ChildSizes(child, axis, out float min, out float preferred, out float flexible);
                float childSize = Mathf.Lerp(min, preferred, blend) + (flexible * flexibleUnit);
                Place(child, axis, control ? position : position + ((childSize - child.sizeDelta[axis]) * Alignment(axis)),
                    control ? childSize : (float?)null);
                position += childSize + spacing;
            }
        }

        private void ChildSizes(RectTransform child, int axis, out float min, out float preferred, out float flexible)
        {
            if (axis == 0 ? childControlWidth : childControlHeight)
            {
                LayoutPass.Sizes(child, axis, out min, out preferred, out flexible);
            }
            else
            {
                min = child.sizeDelta[axis];
                preferred = min;
                flexible = 0f;
            }

            if (axis == 0 ? childForceExpandWidth : childForceExpandHeight)
            {
                flexible = Mathf.Max(flexible, 1f);
            }
        }
    }

    public class HorizontalLayoutGroup : HorizontalOrVerticalLayoutGroup
    {
        public override void CalculateLayoutInputHorizontal() => Calculate(0, false);
        public override void CalculateLayoutInputVertical() => Calculate(1, false);
        public override void SetLayoutHorizontal() => Arrange(0, false);
        public override void SetLayoutVertical() => Arrange(1, false);
    }

    public class VerticalLayoutGroup : HorizontalOrVerticalLayoutGroup
    {
        public override void CalculateLayoutInputHorizontal() => Calculate(0, true);
        public override void CalculateLayoutInputVertical() => Calculate(1, true);
        public override void SetLayoutHorizontal() => Arrange(0, true);
        public override void SetLayoutVertical() => Arrange(1, true);
    }

    public static class LayoutRebuilder
    {
        public static void MarkLayoutForRebuild(RectTransform rect) { }
        public static void ForceRebuildLayoutImmediate(RectTransform rect) => LayoutPass.Run(rect);
    }

    /// <summary>Scales root canvases and performs the four layout steps of uGUI.</summary>
    internal static class LayoutPass
    {
        public static void Run()
        {
            foreach (GameObject root in World.Roots)
            {
                if (root.activeSelf && root.transform is RectTransform rect)
                {
                    FitCanvas(rect);
                    Run(rect);
                    foreach (ScrollRect scroll in root.GetComponentsInChildren<ScrollRect>())
                    {
                        scroll.Settle();
                    }
                }
            }
        }

        public static void Run(RectTransform rect)
        {
            for (int axis = 0; axis < 2; axis++)
            {
                Calculate(rect, axis);
                Arrange(rect, axis);
            }
        }

        public static void Sizes(RectTransform rect, int axis, out float min, out float preferred, out float flexible)
        {
            min = Read(rect, axis == 0 ? e => e.minWidth : (Func<ILayoutElement, float>)(e => e.minHeight));
            preferred = Mathf.Max(min, Read(rect, axis == 0 ? e => e.preferredWidth : (Func<ILayoutElement, float>)(e => e.preferredHeight)));
            flexible = Read(rect, axis == 0 ? e => e.flexibleWidth : (Func<ILayoutElement, float>)(e => e.flexibleHeight));
        }

        private static float Read(RectTransform rect, Func<ILayoutElement, float> property)
        {
            int priority = int.MinValue;
            float result = 0f;
            foreach (ILayoutElement element in rect.gameObject.GetComponents<ILayoutElement>())
            {
                float value = property(element);
                if (((Behaviour)element).isActiveAndEnabled && value >= 0f && element.layoutPriority >= priority)
                {
                    result = element.layoutPriority > priority ? value : Mathf.Max(result, value);
                    priority = element.layoutPriority;
                }
            }

            return result;
        }

        private static void FitCanvas(RectTransform rect)
        {
            Canvas canvas = rect.GetComponent<Canvas>();
            CanvasScaler scaler = rect.GetComponent<CanvasScaler>();
            if (canvas == null)
            {
                return;
            }

            float scale = scaler != null ? scaler.Scale : 1f;
            canvas.scaleFactor = scale;
            rect.pivot = new Vector2(0.5f, 0.5f);
            rect.localScale = new Vector3(scale, scale, 1f);
            rect.sizeDelta = new Vector2(Screen.width / scale, Screen.height / scale);
            rect.anchoredPosition = new Vector2(Screen.width * 0.5f, Screen.height * 0.5f);
        }

        private static void Calculate(Transform target, int axis)
        {
            if (!target.gameObject.activeSelf)
            {
                return;
            }

            foreach (Transform child in target.Children)
            {
                Calculate(child, axis);
            }

            foreach (LayoutGroup group in target.gameObject.GetComponents<LayoutGroup>())
            {
                if (axis == 0)
                {
                    group.CalculateLayoutInputHorizontal();
                }
                else
                {
                    group.CalculateLayoutInputVertical();
                }
            }
        }

        private static void Arrange(Transform target, int axis)
        {
            if (!target.gameObject.activeSelf)
            {
                return;
            }

            // Self controllers (fitters) run before groups, as in uGUI.
            foreach (ILayoutController controller in target.gameObject.GetComponents<ILayoutController>().OrderBy(c => c is LayoutGroup))
            {
                if (axis == 0)
                {
                    controller.SetLayoutHorizontal();
                }
                else
                {
                    controller.SetLayoutVertical();
                }
            }

            foreach (Transform child in target.Children)
            {
                Arrange(child, axis);
            }
        }
    }
}
