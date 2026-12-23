// Headless stand-in for the parts of TextMesh Pro used by the project. Not Unity code.
using System;
using System.Collections.Generic;
using System.Text;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.Events;
using UnityEngine.TextCore.LowLevel;
using UnityEngine.UI;

namespace UnityEngine.TextCore.LowLevel
{
#if !REAL_ENGINE
    public enum GlyphRenderMode { SDFAA = 4165 }
#endif
}

namespace TMPro
{
    public enum TextAlignmentOptions
    {
        TopLeft = 0x101, Top = 0x102, TopRight = 0x104,
        Left = 0x201, Center = 0x202, Right = 0x204,
        BottomLeft = 0x401, Bottom = 0x402, BottomRight = 0x404,
        BaselineLeft = 0x801, Baseline = 0x802, BaselineRight = 0x804,
        CaplineLeft = 0x2001, Capline = 0x2002, CaplineRight = 0x2004,
    }

    [Flags]
    public enum FontStyles { Normal = 0, Bold = 1, Italic = 2, Underline = 4, LowerCase = 8, UpperCase = 16 }

    public enum TextOverflowModes { Overflow = 0, Ellipsis = 1, Masking = 2, Truncate = 3 }

    public enum TextWrappingModes { NoWrap = 0, Normal = 1, PreserveWhitespace = 2, PreserveWhitespaceNoWrap = 3 }

    public enum AtlasPopulationMode { Static = 0, Dynamic = 1, DynamicOS = 2 }

    public class TMP_FontAsset : ScriptableObject
    {
        private readonly HashSet<char> _characters = new HashSet<char>();

        public Font sourceFontFile { get; private set; }
        public byte italicStyle = 35;
        public Material material;
        public Texture2D[] atlasTextures;

        public static TMP_FontAsset CreateFontAsset(Font font, int samplingPointSize, int atlasPadding,
            GlyphRenderMode renderMode, int atlasWidth, int atlasHeight,
            AtlasPopulationMode atlasPopulationMode = AtlasPopulationMode.Dynamic, bool enableMultiAtlasSupport = true)
        {
            TMP_FontAsset asset = CreateInstance<TMP_FontAsset>();
            asset.sourceFontFile = font;
            asset.material = new Material(Shader.Find("TextMeshPro/Distance Field"));
            asset.atlasTextures = new[] { new Texture2D(1, 1) };
            return asset;
        }

        public bool TryAddCharacters(string characters, out string missingCharacters, bool includeFontFeatures = false)
        {
            var missing = new StringBuilder();
            foreach (char c in characters)
            {
                if (font_Has(c))
                {
                    _characters.Add(c);
                }
                else
                {
                    missing.Append(c);
                }
            }

            missingCharacters = missing.ToString();
            return missing.Length == 0;
        }

        public bool HasCharacters(string text, out List<char> missingCharacters)
        {
            missingCharacters = new List<char>();
            foreach (char c in text)
            {
                if (!_characters.Contains(c))
                {
                    missingCharacters.Add(c);
                }
            }

            return missingCharacters.Count == 0;
        }

        private bool font_Has(char c)
        {
#if REAL_ENGINE
            return sourceFontFile.HasCharacter(c);
#else
            return HeadlessPreview.TextMeasure.HasGlyph(this, c);
#endif
        }
    }

    public abstract class TMP_Text : MaskableGraphic
    {
        private string _text = string.Empty;

        public virtual string text
        {
            get => _text;
            set
            {
                if (_text != value)
                {
                    _text = value ?? string.Empty;
                    SetLayoutDirty();
                }
            }
        }

        public TMP_FontAsset font { get; set; }
        public float fontSize { get; set; } = 36f;
        public FontStyles fontStyle { get; set; }
        public TextAlignmentOptions alignment { get; set; } = TextAlignmentOptions.TopLeft;
        public TextOverflowModes overflowMode { get; set; }
        public TextWrappingModes textWrappingMode { get; set; } = TextWrappingModes.Normal;
        public bool enableAutoSizing { get; set; }
        public float fontSizeMin { get; set; } = 18f;
        public float fontSizeMax { get; set; } = 72f;
        public float characterSpacing { get; set; }
        public float lineSpacing { get; set; }
        public bool richText { get; set; } = true;
        public Vector4 margin { get; set; }
        public float preferredWidth => GetPreferredValues().x;
        public float preferredHeight => GetPreferredValues().y;

        public float alpha
        {
            get => color.a;
            set => color = new Color(color.r, color.g, color.b, value);
        }

        public void SetText(string sourceText) => text = sourceText;
        public void SetText(string sourceText, float arg0) =>
            text = sourceText.Replace("{0}", arg0.ToString(System.Globalization.CultureInfo.InvariantCulture));
        public void SetText(StringBuilder sourceText) => text = sourceText.ToString();
        public void SetText(char[] sourceText) => text = new string(sourceText);
        public void SetText(char[] sourceText, int start, int length) => text = new string(sourceText, start, length);
        public void SetCharArray(char[] sourceText) => text = new string(sourceText);
        public void SetCharArray(char[] sourceText, int start, int length) => text = new string(sourceText, start, length);

        public Vector2 GetPreferredValues()
        {
#if REAL_ENGINE
            return Vector2.zero;
#else
            return HeadlessPreview.TextMeasure.Preferred(this);
#endif
        }
    }

    public class TextMeshProUGUI : TMP_Text, ILayoutElement
    {
        public void CalculateLayoutInputHorizontal() { }
        public void CalculateLayoutInputVertical() { }
        public float minWidth => 0f;
        float ILayoutElement.preferredWidth => preferredWidth;
        public float flexibleWidth => -1f;
        public float minHeight => 0f;
        float ILayoutElement.preferredHeight => preferredHeight;
        public float flexibleHeight => -1f;
        public int layoutPriority => 0;
    }

    public class TMP_Dropdown : Selectable, ISubmitHandler, ICancelHandler
    {
        [Serializable]
        public class OptionData
        {
            public OptionData() { }
            public OptionData(string text) => this.text = text;
            public string text { get; set; }
        }

        [Serializable]
        public class DropdownEvent : UnityEvent<int> { }

        private int _value;
        private List<OptionData> _options = new List<OptionData>();

        public RectTransform template { get; set; }
        public TMP_Text captionText { get; set; }
        public TMP_Text itemText { get; set; }
        public Image itemImage { get; set; }
        public Image captionImage { get; set; }
        public DropdownEvent onValueChanged { get; set; } = new DropdownEvent();
        public float alphaFadeSpeed { get; set; } = 0.15f;
        public bool IsExpanded => _list != null;

        [NonSerialized] private GameObject _list;

        public List<OptionData> options
        {
            get => _options;
            set
            {
                _options = value;
                RefreshShownValue();
            }
        }

        public int value
        {
            get => _value;
            set
            {
                if (_value != value)
                {
                    SetValueWithoutNotify(value);
                    onValueChanged.Invoke(_value);
                }
            }
        }

        public void SetValueWithoutNotify(int input)
        {
            _value = Mathf.Clamp(input, 0, Mathf.Max(0, _options.Count - 1));
            RefreshShownValue();
        }

        public void RefreshShownValue()
        {
            if (captionText != null)
            {
                captionText.text = _options.Count > 0 ? _options[Mathf.Min(_value, _options.Count - 1)].text : string.Empty;
            }
        }

        public void ClearOptions()
        {
            _options.Clear();
            _value = 0;
            RefreshShownValue();
        }

        public void AddOptions(List<string> texts)
        {
            foreach (string text in texts)
            {
                _options.Add(new OptionData(text));
            }

            RefreshShownValue();
        }

        public void OnSubmit(BaseEventData eventData) => Show();
        public void OnCancel(BaseEventData eventData) => Hide();

        public void Hide()
        {
            if (_list != null)
            {
                DestroyImmediate(_list);
                _list = null;
                Select();
            }
        }

        /// <summary>Copies the template the way TextMeshPro does: one item per option, own sorting, flip near the edge.</summary>
        public void Show()
        {
            if (_list != null)
            {
                return;
            }

            _list = Instantiate(template.gameObject, template.parent);
            _list.name = "Dropdown List";
            Canvas popup = _list.AddComponent<Canvas>();
            popup.overrideSorting = true;
            popup.sortingOrder = 30000;
            _list.SetActive(true);

            Toggle sample = _list.GetComponentInChildren<Toggle>(true);
            var sampleRect = (RectTransform)sample.transform;
            var content = (RectTransform)sampleRect.parent;
            float height = sampleRect.rect.height;
            string itemPath = itemText.name;
            var toggles = new List<Toggle>();
            for (int i = 0; i < _options.Count; i++)
            {
                int index = i;
                GameObject item = Instantiate(sample.gameObject, content);
                item.name = "Item " + i;
                var rect = (RectTransform)item.transform;
                rect.anchorMin = new Vector2(rect.anchorMin.x, 0f);
                rect.anchorMax = new Vector2(rect.anchorMax.x, 0f);
                rect.anchoredPosition = new Vector2(0f, (height * (_options.Count - 1 - i)) + (height * rect.pivot.y));
                foreach (TMP_Text text in item.GetComponentsInChildren<TMP_Text>(true))
                {
                    text.text = text.name == itemPath ? _options[i].text : text.text;
                }

                Toggle toggle = item.GetComponent<Toggle>();
                toggle.SetIsOnWithoutNotify(i == _value);
                toggle.graphic.Tint = new Color(1f, 1f, 1f, i == _value ? 1f : 0f);
                toggle.onValueChanged.AddListener(_ =>
                {
                    value = index;
                    Hide();
                });
                toggles.Add(toggle);
            }

            sample.gameObject.SetActive(false);
            content.sizeDelta = new Vector2(content.sizeDelta.x, height * _options.Count);
            var list = (RectTransform)_list.transform;
            float extra = list.rect.height - content.rect.height;
            if (extra > 0f)
            {
                list.sizeDelta = new Vector2(list.sizeDelta.x, list.sizeDelta.y - extra);
            }

            for (int i = 0; i < toggles.Count; i++)
            {
                toggles[i].navigation = new Navigation
                {
                    mode = Navigation.Mode.Explicit,
                    selectOnUp = i > 0 ? toggles[i - 1] : null,
                    selectOnDown = i + 1 < toggles.Count ? toggles[i + 1] : null,
                };
            }

            var corners = new Vector3[4];
            list.GetWorldCorners(corners);
            if (corners[0].y < 0f)
            {
                list.anchorMin = new Vector2(list.anchorMin.x, 1f - list.anchorMin.y);
                list.anchorMax = new Vector2(list.anchorMax.x, 1f - list.anchorMax.y);
                list.pivot = new Vector2(list.pivot.x, 1f - list.pivot.y);
                list.anchoredPosition = new Vector2(list.anchoredPosition.x, -list.anchoredPosition.y);
            }

            toggles[Mathf.Clamp(_value, 0, toggles.Count - 1)].Select();
        }
    }

    public class TMP_InputField : Selectable
    {
        [Serializable]
        public class SubmitEvent : UnityEvent<string> { }

        [Serializable]
        public class OnChangeEvent : UnityEvent<string> { }

        public enum ContentType { Standard, Autocorrected, IntegerNumber, DecimalNumber, Alphanumeric, Name, EmailAddress, Password, Pin, Custom }

        private string _text = string.Empty;

        public RectTransform textViewport { get; set; }
        public TMP_Text textComponent { get; set; }
        public Graphic placeholder { get; set; }
        public SubmitEvent onEndEdit { get; set; } = new SubmitEvent();
        public SubmitEvent onSubmit { get; set; } = new SubmitEvent();
        public OnChangeEvent onValueChanged { get; set; } = new OnChangeEvent();
        public int characterLimit { get; set; }
        public ContentType contentType { get; set; }
        public Color selectionColor { get; set; }
        public Color caretColor { get; set; }
        public bool customCaretColor { get; set; }
        public int caretWidth { get; set; }
        public bool onFocusSelectAll { get; set; }
        public bool isFocused { get; private set; }
        public bool restoreOriginalTextOnEscape { get; set; }
        public TMP_FontAsset fontAsset { get; set; }
        public float pointSize { get; set; }

        public string text
        {
            get => _text;
            set
            {
                SetTextWithoutNotify(value);
                onValueChanged.Invoke(_text);
            }
        }

        public void SetTextWithoutNotify(string input)
        {
            _text = input ?? string.Empty;
            if (textComponent != null)
            {
                textComponent.text = _text;
            }
        }

        public void ActivateInputField() => isFocused = true;
        public void DeactivateInputField(bool clearSelection = false) => isFocused = false;
    }

#if UNITY_EDITOR
    public static class TMP_PackageResourceImporter
    {
        public static void ImportResources(bool importEssentials, bool importExamples, bool interactive) { }
    }
#endif
}
