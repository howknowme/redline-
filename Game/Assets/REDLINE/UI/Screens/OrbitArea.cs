using System;
using UnityEngine;
using UnityEngine.EventSystems;

namespace Redline.UI
{
    /// <summary>Free part of the garage screen: dragging orbits the camera, the wheel changes the distance.</summary>
    public sealed class OrbitArea : MonoBehaviour, IDragHandler, IScrollHandler
    {
        public event Action<Vector2> Orbited;
        public event Action<float> Zoomed;

        public void OnDrag(PointerEventData eventData) =>
            Orbited?.Invoke(new Vector2(eventData.delta.x / Screen.height, eventData.delta.y / Screen.height));

        public void OnScroll(PointerEventData eventData) => Zoomed?.Invoke(eventData.scrollDelta.y);
    }
}
