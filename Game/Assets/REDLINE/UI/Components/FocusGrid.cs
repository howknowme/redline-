using System.Collections.Generic;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>
    /// Links controls row by row for keyboard and gamepad. Automatic navigation does not fit screens with
    /// lists and dialogs: it also jumps to rows hidden by the list mask and to controls below a dialog.
    /// </summary>
    internal sealed class FocusGrid
    {
        private readonly List<Selectable[]> _rows = new List<Selectable[]>();
        private readonly List<Selectable> _buffer = new List<Selectable>();

        public void Clear() => _rows.Clear();

        /// <summary>Adds one horizontal row. Hidden and disabled controls are skipped.</summary>
        public void Add(params Selectable[] row)
        {
            _buffer.Clear();
            foreach (Selectable item in row)
            {
                if (item != null && item.gameObject.activeInHierarchy && item.IsInteractable())
                {
                    _buffer.Add(item);
                }
            }

            if (_buffer.Count > 0)
            {
                _rows.Add(_buffer.ToArray());
            }
        }

        /// <summary>Adds every available row of a list page.</summary>
        public void AddPage(RectTransform page)
        {
            foreach (OptionRow row in page.GetComponentsInChildren<OptionRow>())
            {
                Add(row.Focusables);
            }
        }

        public void Link()
        {
            for (int row = 0; row < _rows.Count; row++)
            {
                Selectable[] items = _rows[row];
                for (int i = 0; i < items.Length; i++)
                {
                    float share = (i + 0.5f) / items.Length;
                    items[i].navigation = new Navigation
                    {
                        mode = Navigation.Mode.Explicit,
                        selectOnLeft = i > 0 ? items[i - 1] : null,
                        selectOnRight = i < items.Length - 1 ? items[i + 1] : null,
                        selectOnUp = row > 0 ? Nearest(_rows[row - 1], share) : null,
                        selectOnDown = row < _rows.Count - 1 ? Nearest(_rows[row + 1], share) : null,
                    };
                }
            }
        }

        /// <summary>Uses the order in the row, because positions are not ready before the first layout.</summary>
        private static Selectable Nearest(Selectable[] items, float share) =>
            items[Mathf.Clamp((int)(share * items.Length), 0, items.Length - 1)];
    }
}
