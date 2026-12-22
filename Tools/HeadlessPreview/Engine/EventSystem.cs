// Headless stand-in for UnityEngine.EventSystems. Not Unity code.
using System;

namespace UnityEngine.EventSystems
{
    public enum MoveDirection { Left, Up, Right, Down, None }

    public interface IEventSystemHandler { }

    public interface IPointerClickHandler : IEventSystemHandler { void OnPointerClick(PointerEventData eventData); }

    public interface IPointerEnterHandler : IEventSystemHandler { void OnPointerEnter(PointerEventData eventData); }

    public interface IPointerExitHandler : IEventSystemHandler { void OnPointerExit(PointerEventData eventData); }

    public interface ISubmitHandler : IEventSystemHandler { void OnSubmit(BaseEventData eventData); }
    public interface ICancelHandler : IEventSystemHandler { void OnCancel(BaseEventData eventData); }

    public interface ISelectHandler : IEventSystemHandler { void OnSelect(BaseEventData eventData); }

    public interface IDeselectHandler : IEventSystemHandler { void OnDeselect(BaseEventData eventData); }

    public interface IMoveHandler : IEventSystemHandler { void OnMove(AxisEventData eventData); }

    public interface IDragHandler : IEventSystemHandler { void OnDrag(PointerEventData eventData); }

    public interface IScrollHandler : IEventSystemHandler { void OnScroll(PointerEventData eventData); }

    public class BaseEventData
    {
        private readonly EventSystem _system;

        public BaseEventData(EventSystem eventSystem) => _system = eventSystem;

        public GameObject selectedObject
        {
            get => _system.currentSelectedGameObject;
            set => _system.SetSelectedGameObject(value, this);
        }
    }

    public class AxisEventData : BaseEventData
    {
        public AxisEventData(EventSystem eventSystem) : base(eventSystem) { }
        public MoveDirection moveDir { get; set; }
        public Vector2 moveVector { get; set; }
    }

    public class PointerEventData : BaseEventData
    {
        public enum InputButton { Left, Right, Middle }

        public PointerEventData(EventSystem eventSystem) : base(eventSystem) { }
        public InputButton button { get; set; }
        public Vector2 delta { get; set; }
        public Vector2 scrollDelta { get; set; }
        public Vector2 position { get; set; }
        public bool dragging { get; set; }
    }

    [ExecuteAlways]
    public abstract class UIBehaviour : MonoBehaviour
    {
        protected virtual void Awake() { }
        protected virtual void OnEnable() { }
        protected virtual void Start() { }
        protected virtual void OnDisable() { }
        protected virtual void OnDestroy() { }
        protected virtual void OnCanvasGroupChanged() { }
        internal void RaiseCanvasGroupChanged() => OnCanvasGroupChanged();
        public virtual bool IsActive() => isActiveAndEnabled;
    }

    public abstract class BaseInputModule : MonoBehaviour
    {
        public abstract void Process();
    }

    public class StandaloneInputModule : BaseInputModule
    {
        public override void Process() { }
    }

    [DefaultExecutionOrder(-1000)]
    public class EventSystem : UIBehaviour
    {
        [NonSerialized] private bool _selecting;

        public static EventSystem current { get; set; }
        [field: NonSerialized] public GameObject currentSelectedGameObject { get; private set; }

        protected override void OnEnable() => current = this;
        protected override void OnDisable() => current = current == this ? null : current;

        public void SetSelectedGameObject(GameObject selected) => SetSelectedGameObject(selected, new BaseEventData(this));

        public void SetSelectedGameObject(GameObject selected, BaseEventData pointer)
        {
            if (_selecting)
            {
                Debug.LogError("Attempting to select " + selected + " while already selecting an object.");
                return;
            }

            if (selected == currentSelectedGameObject)
            {
                return;
            }

            _selecting = true;
            try
            {
                Send<IDeselectHandler>(currentSelectedGameObject, h => h.OnDeselect(pointer));
                currentSelectedGameObject = selected;
                Send<ISelectHandler>(currentSelectedGameObject, h => h.OnSelect(pointer));
            }
            finally
            {
                _selecting = false;
            }
        }

        internal static int Send<T>(GameObject target, Action<T> call)
        {
            int count = 0;
            if (target != null && target.activeInHierarchy)
            {
                foreach (T handler in target.GetComponents<T>())
                {
                    if (!(handler is Behaviour b) || b.isActiveAndEnabled)
                    {
                        call(handler);
                        count++;
                    }
                }
            }

            return count;
        }
    }
}
