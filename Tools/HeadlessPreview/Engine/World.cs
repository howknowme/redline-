// Runs MonoBehaviour messages and copies serialized state the way the engine does. Not Unity code.
using System;
using System.Collections;
using System.Collections.Generic;
using System.Linq;
using System.Reflection;
using System.Runtime.CompilerServices;
using UnityEngine;
using Object = UnityEngine.Object;

namespace HeadlessPreview
{
    /// <summary>Position, rotation around Z and scale of a transform relative to the screen.</summary>
    internal readonly struct Pose
    {
        private readonly float _a, _b, _c, _d;

        private Pose(float a, float b, float c, float d, Vector2 origin)
        {
            _a = a;
            _b = b;
            _c = c;
            _d = d;
            Origin = origin;
        }

        public Vector2 Origin { get; }
        public (float A, float B, float C, float D) Matrix => (_a, _b, _c, _d);

        public static Pose Of(Transform transform)
        {
            if (transform == null)
            {
                return new Pose(1f, 0f, 0f, 1f, Vector2.zero);
            }

            Pose parent = Of(transform.parent);
            float angle = transform.localRotation.Degrees * Mathf.Deg2Rad;
            float cos = Mathf.Cos(angle), sin = Mathf.Sin(angle);
            float a = cos * transform.localScale.x, b = -sin * transform.localScale.y;
            float c = sin * transform.localScale.x, d = cos * transform.localScale.y;
            return new Pose((parent._a * a) + (parent._b * c), (parent._a * b) + (parent._b * d),
                (parent._c * a) + (parent._d * c), (parent._c * b) + (parent._d * d), parent.Apply(transform.LocalPosition));
        }

        public Vector2 Apply(Vector2 p) => new Vector2((_a * p.x) + (_b * p.y), (_c * p.x) + (_d * p.y)) + Origin;

        public Vector2 Inverse(Vector2 p)
        {
            Vector2 q = p - Origin;
            float det = (_a * _d) - (_b * _c);
            return new Vector2(((_d * q.x) - (_b * q.y)) / det, ((_a * q.y) - (_c * q.x)) / det);
        }
    }

    internal static class World
    {
        private static readonly List<Object> Doomed = new List<Object>();
        private static readonly Dictionary<(Type, string), Action<object>> Messages = new Dictionary<(Type, string), Action<object>>();

        public static List<GameObject> Roots { get; private set; } = new List<GameObject>();
        public static bool IsPlaying { get; private set; }

        /// <summary>Loads a scene copy into play mode.</summary>
        public static void Play(IEnumerable<GameObject> scene)
        {
            Load(scene);
            IsPlaying = true;
            foreach (MonoBehaviour behaviour in Behaviours().ToArray())
            {
                Wake(behaviour);
            }
        }

        public static void Stop()
        {
            foreach (GameObject root in Roots.ToArray())
            {
                DestroyNow(root);
            }

            IsPlaying = false;
            Roots = new List<GameObject>();
            Doomed.Clear();
        }

        /// <summary>Replaces the open scene. Only serialized state survives, as with a scene file.</summary>
        public static void Load(IEnumerable<GameObject> scene)
        {
            Roots = new List<GameObject>();
            Cloner.CloneScene(scene);
        }

        public static void Frame(float deltaTime, bool layout)
        {
            Time.Advance(deltaTime);
            MonoBehaviour[] order = Behaviours().ToArray();
            foreach (MonoBehaviour behaviour in order)
            {
                if (Alive(behaviour) && !behaviour.IsStarted)
                {
                    behaviour.IsStarted = true;
                    Send(behaviour, "Start");
                }
            }

            SendAll(order, "Update");
            SendAll(order, "LateUpdate");
            foreach (Object target in Doomed.ToArray())
            {
                DestroyNow(target);
            }

            Doomed.Clear();
            if (layout)
            {
                UnityEngine.UI.LayoutPass.Run();
            }
        }

        public static void ComponentAdded(Component component)
        {
            if (component is MonoBehaviour behaviour && Runs(behaviour) && Alive(behaviour))
            {
                Wake(behaviour);
            }
        }

        public static void Activate(GameObject root)
        {
            foreach (MonoBehaviour behaviour in root.GetComponentsInChildren<MonoBehaviour>())
            {
                if (Runs(behaviour))
                {
                    Wake(behaviour);
                }
            }
        }

        public static void HierarchyActivityChanged(GameObject target)
        {
            foreach (MonoBehaviour behaviour in target.GetComponentsInChildren<MonoBehaviour>(true))
            {
                if (Runs(behaviour))
                {
                    EnabledChanged(behaviour);
                }
            }
        }

        public static void EnabledChanged(Behaviour target)
        {
            if (!(target is MonoBehaviour behaviour) || !Runs(behaviour))
            {
                return;
            }

            if (behaviour.gameObject.activeInHierarchy)
            {
                Wake(behaviour);
            }

            if (!behaviour.isActiveAndEnabled && behaviour.IsEnabledCalled)
            {
                behaviour.IsEnabledCalled = false;
                Send(behaviour, "OnDisable");
            }
        }

        public static void DestroyLater(Object target)
        {
            if (!IsPlaying)
            {
                throw new InvalidOperationException("Destroy may not be called from edit mode.");
            }

            Doomed.Add(target);
        }

        public static void DestroyNow(Object target)
        {
            if (target == null)
            {
                return;
            }

            if (target is GameObject owner)
            {
                foreach (Transform child in owner.transform.Children.ToArray())
                {
                    DestroyNow(child.gameObject);
                }

                foreach (Component component in owner.Components.ToArray())
                {
                    if (!(component is Transform))
                    {
                        DestroyNow(component);
                    }
                }

                owner.transform.SetParent(null);
                Roots.Remove(owner);
                owner.transform.IsDestroyed = true;
            }
            else if (target is MonoBehaviour behaviour)
            {
                if (behaviour.IsEnabledCalled)
                {
                    behaviour.IsEnabledCalled = false;
                    Send(behaviour, "OnDisable");
                }

                if (behaviour.IsAwake)
                {
                    Send(behaviour, "OnDestroy");
                }
            }

            target.IsDestroyed = true;
        }

        private static bool Runs(MonoBehaviour behaviour) =>
            IsPlaying || behaviour.GetType().IsDefined(typeof(ExecuteAlways), true);

        private static bool Alive(MonoBehaviour behaviour) => !behaviour.IsDestroyed && behaviour.isActiveAndEnabled;

        private static IEnumerable<MonoBehaviour> Behaviours() => Roots.ToArray()
            .SelectMany(r => r.GetComponentsInChildren<MonoBehaviour>()).OrderBy(Order);

        private static int Order(MonoBehaviour behaviour) =>
            behaviour.GetType().GetCustomAttribute<DefaultExecutionOrder>()?.order ?? 0;

        private static void Wake(MonoBehaviour behaviour)
        {
            if (!behaviour.gameObject.activeInHierarchy)
            {
                return;
            }

            if (!behaviour.IsAwake)
            {
                behaviour.IsAwake = true;
                Send(behaviour, "Awake");
            }

            if (behaviour.enabled && !behaviour.IsEnabledCalled)
            {
                behaviour.IsEnabledCalled = true;
                Send(behaviour, "OnEnable");
            }
        }

        private static void SendAll(MonoBehaviour[] order, string message)
        {
            foreach (MonoBehaviour behaviour in order)
            {
                if (Handler(behaviour, message) != null && Alive(behaviour))
                {
                    Send(behaviour, message);
                }
            }
        }

        /// <summary>The most derived declaration wins, private methods included.</summary>
        private static void Send(MonoBehaviour behaviour, string message) => Handler(behaviour, message)?.Invoke(behaviour);

        private static Action<object> Handler(MonoBehaviour behaviour, string message)
        {
            var key = (behaviour.GetType(), message);
            if (!Messages.TryGetValue(key, out Action<object> call))
            {
                MethodInfo method = null;
                for (Type type = key.Item1; type != null && method == null; type = type.BaseType)
                {
                    method = type.GetMethod(message, BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic
                        | BindingFlags.DeclaredOnly, null, Type.EmptyTypes, null);
                }

                call = method == null ? null : target => method.Invoke(target, BindingFlags.DoNotWrapExceptions, null, null, null);
                Messages[key] = call;
            }

            return call;
        }
    }

    /// <summary>
    /// Copies objects through their serialized fields only. A value that the project forgot to serialize is
    /// lost here just as it is lost in a scene file.
    /// </summary>
    internal static class Cloner
    {
        public static Object Clone(Object original, Transform parent, out GameObject root)
        {
            root = null;
            var map = new Dictionary<Object, Object>(ReferenceEqualityComparer.Instance);
            if (original is GameObject || original is Component)
            {
                GameObject source = original is GameObject g ? g : ((Component)original).Owner;
                root = Copy(source, parent, map);
                Fill(map);
                return map[original];
            }

            var copy = (Object)RuntimeHelpers.GetUninitializedObject(original.GetType());
            CopyFields(original, copy, map);
            return copy;
        }

        public static void CloneScene(IEnumerable<GameObject> roots)
        {
            var map = new Dictionary<Object, Object>(ReferenceEqualityComparer.Instance);
            foreach (GameObject root in roots)
            {
                Copy(root, null, map);
            }

            Fill(map);
        }

        private static GameObject Copy(GameObject source, Transform parent, Dictionary<Object, Object> map)
        {
            var copy = new GameObject(source.name, source.transform.GetType()) { layer = source.layer, tag = source.tag };
            copy.SetActiveSilently(source.activeSelf);
            copy.transform.SetParent(parent, false);
            map[source] = copy;
            map[source.transform] = copy.transform;
            foreach (Component component in source.Components)
            {
                if (!(component is Transform) && !component.IsDestroyed)
                {
                    var twin = (Component)Activator.CreateInstance(component.GetType());
                    copy.Attach(twin);
                    map[component] = twin;
                }
            }

            foreach (Transform child in source.transform.Children)
            {
                Copy(child.gameObject, copy.transform, map);
            }

            return copy;
        }

        private static void Fill(Dictionary<Object, Object> map)
        {
            foreach (KeyValuePair<Object, Object> pair in map)
            {
                if (pair.Key is Component)
                {
                    CopyFields(pair.Key, pair.Value, map);
                }
            }
        }

        private static void CopyFields(object source, object target, Dictionary<Object, Object> map)
        {
            for (Type type = source.GetType(); type != null && type != typeof(object); type = type.BaseType)
            {
                if (type == typeof(Transform) || type == typeof(Component) || type == typeof(MonoBehaviour) || type == typeof(Object))
                {
                    if (type == typeof(Transform))
                    {
                        ((Transform)target).localScale = ((Transform)source).localScale;
                        ((Transform)target).localRotation = ((Transform)source).localRotation;
                    }

                    continue;
                }

                bool isProject = type.Namespace != null && type.Namespace.StartsWith("Redline", StringComparison.Ordinal);
                foreach (FieldInfo field in type.GetFields(BindingFlags.Instance | BindingFlags.Public | BindingFlags.NonPublic | BindingFlags.DeclaredOnly))
                {
                    if (IsSerialized(field, isProject))
                    {
                        field.SetValue(target, Convert(field.GetValue(source), map));
                    }
                }
            }
        }

        private static bool IsSerialized(FieldInfo field, bool isProject)
        {
            if (typeof(Delegate).IsAssignableFrom(field.FieldType) || field.IsDefined(typeof(NonSerializedAttribute)))
            {
                return false;
            }

            return !isProject || ((field.IsPublic || field.IsDefined(typeof(SerializeField))) && !field.IsInitOnly);
        }

        private static object Convert(object value, Dictionary<Object, Object> map)
        {
            switch (value)
            {
                case Object item:
                    return map.TryGetValue(item, out Object mapped) ? mapped : item;
                case Array array:
                    var copy = Array.CreateInstance(array.GetType().GetElementType(), array.Length);
                    for (int i = 0; i < array.Length; i++)
                    {
                        copy.SetValue(Convert(array.GetValue(i), map), i);
                    }

                    return copy;
                case IList list when value.GetType().IsGenericType:
                    var items = (IList)Activator.CreateInstance(value.GetType());
                    foreach (object item in list)
                    {
                        items.Add(Convert(item, map));
                    }

                    return items;
                case UnityEngine.Events.UnityEventBase listeners:
                    return Activator.CreateInstance(listeners.GetType());
                default:
                    return value;
            }
        }
    }
}
