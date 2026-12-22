// Headless stand-in for UnityEngine objects and their lifecycle. Not Unity code.
using System;
using System.Collections.Generic;
using System.Linq;
using HeadlessPreview;

namespace UnityEngine
{
    [Flags]
    public enum HideFlags { None = 0, HideInHierarchy = 1, DontSave = 52, HideAndDontSave = 61 }

    public class Object
    {
        private string _name = string.Empty;

        internal bool IsDestroyed { get; set; }

        public virtual string name
        {
            get => _name;
            set => _name = value;
        }

        public HideFlags hideFlags { get; set; }

        public static bool operator ==(Object a, Object b)
        {
            bool aMissing = a is null || a.IsDestroyed;
            bool bMissing = b is null || b.IsDestroyed;
            return aMissing || bMissing ? aMissing && bMissing : ReferenceEquals(a, b);
        }

        public static bool operator !=(Object a, Object b) => !(a == b);
        public static implicit operator bool(Object value) => value != null;
        public override bool Equals(object other) => other is Object o ? this == o : other is null && this == null;
        public override int GetHashCode() => System.Runtime.CompilerServices.RuntimeHelpers.GetHashCode(this);
        public override string ToString() => name + " (" + GetType().Name + ")";

        public static void Destroy(Object target) => World.DestroyLater(target);
        public static void DestroyImmediate(Object target) => World.DestroyNow(target);

        public static T Instantiate<T>(T original) where T : Object => (T)Instantiate(original, null, false);
        public static T Instantiate<T>(T original, Transform parent) where T : Object => (T)Instantiate(original, parent, false);

        public static T Instantiate<T>(T original, Transform parent, bool worldPositionStays) where T : Object =>
            (T)Instantiate((Object)original, parent, worldPositionStays);

        private static Object Instantiate(Object original, Transform parent, bool worldPositionStays)
        {
            Object copy = Cloner.Clone(original, parent, out GameObject root);
            if (root != null)
            {
                root.name = original.name + "(Clone)";
                World.Activate(root);
            }
            else
            {
                copy.name = original.name + "(Clone)";
            }

            return copy;
        }

        public static T FindAnyObjectByType<T>(FindObjectsInactive findObjectsInactive = FindObjectsInactive.Exclude) where T : Object =>
            World.Roots.SelectMany(r => r.GetComponentsInChildren<T>(findObjectsInactive == FindObjectsInactive.Include)).FirstOrDefault();
    }

    public enum FindObjectsInactive { Exclude, Include }

    public class ScriptableObject : Object
    {
        public static T CreateInstance<T>() where T : ScriptableObject => Activator.CreateInstance<T>();
    }

    public sealed class GameObject : Object
    {
        internal readonly List<Component> Components = new List<Component>();
        private bool _activeSelf = true;

        public GameObject(string name, params Type[] components)
        {
            this.name = name;
            bool isRect = components.Contains(typeof(RectTransform));
            Attach(isRect ? new RectTransform() : new Transform());
            World.Roots.Add(this);
            foreach (Type type in components)
            {
                if (type != typeof(RectTransform) && type != typeof(Transform))
                {
                    AddComponent(type);
                }
            }
        }

        public int layer { get; set; }
        public string tag { get; set; } = "Untagged";
        public Transform transform { get; private set; }
        public GameObject gameObject => this;
        public bool activeSelf => _activeSelf;
        public bool activeInHierarchy => _activeSelf && (transform.parent == null || transform.parent.gameObject.activeInHierarchy);

        public void SetActive(bool value)
        {
            if (_activeSelf == value)
            {
                return;
            }

            bool before = activeInHierarchy;
            _activeSelf = value;
            if (before != activeInHierarchy)
            {
                World.HierarchyActivityChanged(this);
            }
        }

        internal void SetActiveSilently(bool value) => _activeSelf = value;

        public T AddComponent<T>() where T : Component => (T)AddComponent(typeof(T));

        public Component AddComponent(Type type)
        {
            if (type.IsAbstract)
            {
                throw new ArgumentException("Cannot add abstract component " + type.Name);
            }

            foreach (RequireComponent required in type.GetCustomAttributes(typeof(RequireComponent), true))
            {
                foreach (Type need in required.Types)
                {
                    if (GetComponent(need) == null)
                    {
                        AddComponent(need);
                    }
                }
            }

            if (typeof(UI.Graphic).IsAssignableFrom(type) && GetComponent(typeof(UI.Graphic)) != null)
            {
                throw new InvalidOperationException(name + " already has a Graphic, " + type.Name + " cannot be added.");
            }

            var component = (Component)Activator.CreateInstance(type);
            Attach(component);
            World.ComponentAdded(component);
            return component;
        }

        internal void Attach(Component component)
        {
            component.Owner = this;
            Components.Add(component);
            if (component is Transform t)
            {
                transform = t;
            }
        }

        public Component GetComponent(Type type) => Components.FirstOrDefault(c => !c.IsDestroyed && type.IsInstanceOfType(c));
        public T GetComponent<T>() => Components.Where(c => !c.IsDestroyed).OfType<T>().FirstOrDefault();
        public T[] GetComponents<T>() => Components.Where(c => !c.IsDestroyed).OfType<T>().ToArray();

        public T[] GetComponentsInChildren<T>(bool includeInactive = false)
        {
            var result = new List<T>();
            Collect(this, includeInactive, result, true);
            return result.ToArray();
        }

        public T GetComponentInChildren<T>(bool includeInactive = false) => GetComponentsInChildren<T>(includeInactive).FirstOrDefault();

        private static void Collect<T>(GameObject target, bool includeInactive, List<T> result, bool isRoot)
        {
            if (!includeInactive && !(isRoot ? target.activeInHierarchy : target.activeSelf))
            {
                return;
            }

            result.AddRange(target.GetComponents<T>());
            foreach (Transform child in target.transform.Children)
            {
                Collect(child.gameObject, includeInactive, result, false);
            }
        }
    }

    public class Component : Object
    {
        internal GameObject Owner { get; set; }

        public GameObject gameObject => IsDestroyed ? throw new InvalidOperationException("Component is destroyed: " + GetType().Name) : Owner;
        public Transform transform => gameObject.transform;

        public override string name
        {
            get => Owner != null ? Owner.name : base.name;
            set
            {
                if (Owner != null)
                {
                    Owner.name = value;
                }
            }
        }

        public T GetComponent<T>() => gameObject.GetComponent<T>();
        public T[] GetComponentsInChildren<T>(bool includeInactive = false) => gameObject.GetComponentsInChildren<T>(includeInactive);
        public T GetComponentInChildren<T>(bool includeInactive = false) => gameObject.GetComponentInChildren<T>(includeInactive);

        public T GetComponentInParent<T>(bool includeInactive = false)
        {
            for (Transform t = transform; t != null; t = t.parent)
            {
                T found = t.gameObject.GetComponent<T>();
                if (found != null)
                {
                    return found;
                }
            }

            return default;
        }
    }

    public class Behaviour : Component
    {
        private bool _enabled = true;

        public bool enabled
        {
            get => _enabled;
            set
            {
                if (_enabled != value)
                {
                    _enabled = value;
                    World.EnabledChanged(this);
                }
            }
        }

        public bool isActiveAndEnabled => _enabled && gameObject.activeInHierarchy;
    }

    public class MonoBehaviour : Behaviour
    {
        internal bool IsAwake { get; set; }
        internal bool IsEnabledCalled { get; set; }
        internal bool IsStarted { get; set; }
    }

    public class Transform : Component
    {
        internal readonly List<Transform> Children = new List<Transform>();
        private Transform _parent;

        public Transform parent
        {
            get => _parent;
            set => SetParent(value, true);
        }

        public int childCount => Children.Count;
        public Vector3 localScale { get; set; } = Vector3.one;
        public Quaternion localRotation { get; set; }
        internal virtual Vector2 LocalPosition { get; set; }
        public Transform GetChild(int index) => Children[index];
        public int GetSiblingIndex() => _parent != null ? _parent.Children.IndexOf(this) : World.Roots.IndexOf(gameObject);
        public void SetAsLastSibling() => SetSiblingIndex(int.MaxValue);
        public void SetAsFirstSibling() => SetSiblingIndex(0);

        public void SetSiblingIndex(int index)
        {
            _parent.Children.Remove(this);
            _parent.Children.Insert(Mathf.Clamp(index, 0, _parent.Children.Count), this);
        }

        public void SetParent(Transform value, bool worldPositionStays = true)
        {
            if (_parent != null)
            {
                _parent.Children.Remove(this);
            }
            else
            {
                World.Roots.Remove(gameObject);
            }

            _parent = value;
            if (value != null)
            {
                value.Children.Add(this);
            }
            else
            {
                World.Roots.Add(gameObject);
            }
        }

        public Transform Find(string path)
        {
            Transform current = this;
            foreach (string part in path.Split('/'))
            {
                current = current.Children.FirstOrDefault(c => c.name == part);
                if (current == null)
                {
                    return null;
                }
            }

            return current;
        }

        public bool IsChildOf(Transform other)
        {
            for (Transform t = this; t != null; t = t.parent)
            {
                if (t == other)
                {
                    return true;
                }
            }

            return false;
        }

        public Vector3 TransformPoint(Vector3 point)
        {
            Vector2 result = Pose.Of(this).Apply(point);
            return result;
        }

        public Vector3 InverseTransformPoint(Vector3 point)
        {
            Vector2 result = Pose.Of(this).Inverse(point);
            return result;
        }
    }

    public class RectTransform : Transform
    {
        public Vector2 anchorMin { get; set; } = new Vector2(0.5f, 0.5f);
        public Vector2 anchorMax { get; set; } = new Vector2(0.5f, 0.5f);
        public Vector2 pivot { get; set; } = new Vector2(0.5f, 0.5f);
        public Vector2 anchoredPosition { get; set; }
        public Vector2 sizeDelta { get; set; } = new Vector2(100f, 100f);

        public enum Axis { Horizontal = 0, Vertical = 1 }

        public Vector2 offsetMin
        {
            get => anchoredPosition - Vector2.Scale(sizeDelta, pivot);
            set
            {
                Vector2 offset = value - (anchoredPosition - Vector2.Scale(sizeDelta, pivot));
                sizeDelta -= offset;
                anchoredPosition += Vector2.Scale(offset, Vector2.one - pivot);
            }
        }

        public Vector2 offsetMax
        {
            get => anchoredPosition + Vector2.Scale(sizeDelta, Vector2.one - pivot);
            set
            {
                Vector2 offset = value - (anchoredPosition + Vector2.Scale(sizeDelta, Vector2.one - pivot));
                sizeDelta += offset;
                anchoredPosition += Vector2.Scale(offset, pivot);
            }
        }

        public Rect rect
        {
            get
            {
                Vector2 size = Size;
                return new Rect(-pivot.x * size.x, -pivot.y * size.y, size.x, size.y);
            }
        }

        private Vector2 Size => Vector2.Scale(ParentSize, anchorMax - anchorMin) + sizeDelta;
        private Vector2 ParentSize => parent is RectTransform p ? p.Size : Vector2.zero;

        internal override Vector2 LocalPosition
        {
            get
            {
                if (!(parent is RectTransform p))
                {
                    return anchoredPosition;
                }

                Rect area = p.rect;
                Vector2 anchor = anchorMin + Vector2.Scale(anchorMax - anchorMin, pivot);
                return area.min + Vector2.Scale(area.size, anchor) + anchoredPosition;
            }
            set => anchoredPosition += value - LocalPosition;
        }

        public void SetSizeWithCurrentAnchors(Axis axis, float size)
        {
            int i = (int)axis;
            Vector2 delta = sizeDelta;
            delta[i] = size - (ParentSize[i] * (anchorMax[i] - anchorMin[i]));
            sizeDelta = delta;
        }

        /// <summary>Order: bottom left, top left, top right, bottom right.</summary>
        public void GetWorldCorners(Vector3[] corners)
        {
            Rect area = rect;
            corners[0] = TransformPoint(new Vector2(area.xMin, area.yMin));
            corners[1] = TransformPoint(new Vector2(area.xMin, area.yMax));
            corners[2] = TransformPoint(new Vector2(area.xMax, area.yMax));
            corners[3] = TransformPoint(new Vector2(area.xMax, area.yMin));
        }
    }

    [AttributeUsage(AttributeTargets.Field)]
    public sealed class SerializeField : Attribute { }

    public abstract class PropertyAttribute : Attribute { }

    public sealed class HeaderAttribute : PropertyAttribute
    {
        public HeaderAttribute(string header) { }
    }

    public sealed class TooltipAttribute : PropertyAttribute
    {
        public TooltipAttribute(string tooltip) { }
    }

    public sealed class MinAttribute : PropertyAttribute
    {
        public MinAttribute(float min) { }
    }

    public sealed class RangeAttribute : PropertyAttribute
    {
        public RangeAttribute(float min, float max) { }
    }

    [AttributeUsage(AttributeTargets.Class, AllowMultiple = true)]
    public sealed class RequireComponent : Attribute
    {
        internal readonly Type[] Types;

        public RequireComponent(Type a) => Types = new[] { a };
        public RequireComponent(Type a, Type b) => Types = new[] { a, b };
        public RequireComponent(Type a, Type b, Type c) => Types = new[] { a, b, c };
    }

    public sealed class DisallowMultipleComponent : Attribute { }

    [AttributeUsage(AttributeTargets.Class)]
    public sealed class ExecuteAlways : Attribute { }

    [AttributeUsage(AttributeTargets.Class)]
    public sealed class DefaultExecutionOrder : Attribute
    {
        public DefaultExecutionOrder(int order) => this.order = order;
        public int order { get; }
    }

    public sealed class CreateAssetMenuAttribute : Attribute
    {
        public string menuName { get; set; }
        public string fileName { get; set; }
    }
}
