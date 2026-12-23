using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>
    /// Slider over whole step indices. Keyboard and gamepad always change the value on the horizontal axis
    /// and use a coarser step on long scales.
    /// </summary>
    public sealed class StepSlider : Slider
    {
        private int _keyStep = 1;

        public void Configure(int stepCount)
        {
            wholeNumbers = true;
            minValue = 0f;
            maxValue = Mathf.Max(1, stepCount);
            _keyStep = Mathf.Max(1, stepCount / 40);
        }

        public override void OnMove(AxisEventData eventData)
        {
            if (!IsActive() || !IsInteractable())
            {
                base.OnMove(eventData);
                return;
            }

            switch (eventData.moveDir)
            {
                case MoveDirection.Left:
                    value -= _keyStep;
                    break;
                case MoveDirection.Right:
                    value += _keyStep;
                    break;
                default:
                    base.OnMove(eventData);
                    break;
            }
        }
    }
}
