using System;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Invisible button of a whole row. The look comes from <see cref="FocusHighlight"/>.</summary>
    public sealed class RowButton : Selectable, IPointerClickHandler, ISubmitHandler
    {
        public event Action Clicked;

        public void OnPointerClick(PointerEventData eventData)
        {
            if (eventData.button == PointerEventData.InputButton.Left)
            {
                Click();
            }
        }

        public void OnSubmit(BaseEventData eventData) => Click();

        private void Click()
        {
            if (IsActive() && IsInteractable())
            {
                Clicked?.Invoke();
            }
        }
    }
}
