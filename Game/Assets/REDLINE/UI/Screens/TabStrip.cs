using System;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Row of section buttons with one page per button.</summary>
    public sealed class TabStrip : MonoBehaviour
    {
        [SerializeField] internal RedlineButton[] tabs = Array.Empty<RedlineButton>();
        [SerializeField] internal RectTransform[] pages = Array.Empty<RectTransform>();

        public int Current { get; private set; } = -1;
        public int Count => tabs.Length;

        public event Action<int> Changed;

        public RectTransform Page(int index) => pages[index];

        public void Initialize()
        {
            for (int i = 0; i < tabs.Length; i++)
            {
                int index = i;
                tabs[i].Clicked += () => Open(index);
            }
        }

        public void Open(int index)
        {
            if (index == Current)
            {
                return;
            }

            Current = index;
            for (int i = 0; i < tabs.Length; i++)
            {
                tabs[i].IsCurrent = i == index;
                pages[i].gameObject.SetActive(i == index);
            }

            Changed?.Invoke(index);
        }

        public void Step(int direction)
        {
            int next = (Current + direction + tabs.Length) % tabs.Length;
            Open(next);
            tabs[next].Select();
        }
    }
}
