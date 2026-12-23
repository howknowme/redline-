using TMPro;

namespace Redline.UI
{
    /// <summary>
    /// Formats integers for TextMeshPro without strings. Digits get a fixed advance through the mspace tag,
    /// so running counters do not shake.
    /// </summary>
    public sealed class NumberBuffer
    {
        private const string OpenDigits = "<mspace=" + UiTokens.Type.DigitAdvance + ">";
        private const string CloseDigits = "</mspace>";
        private const string GroupGap = "<space=0.16em>";

        private readonly char[] _chars = new char[256];
        private int _length;

        /// <summary>Text of the last formatted number, for tests and diagnostics.</summary>
        public override string ToString() => new string(_chars, 0, _length);

        /// <summary>Digits padded with zeros: 94 becomes 094.</summary>
        public void Padded(int value, int minDigits)
        {
            _length = 0;
            long number = Sign(value);
            int digits = CountDigits(number);
            Append(OpenDigits);
            for (int i = digits; i < minDigits; i++)
            {
                _chars[_length++] = '0';
            }

            AppendDigits(number, digits);
            Append(CloseDigits);
        }

        /// <summary>Groups of three: 8 420.</summary>
        public void Grouped(long value, string prefix = "")
        {
            _length = 0;
            Append(prefix);
            long number = Sign(value);
            int digits = CountDigits(number);
            long divisor = 1;
            for (int i = 1; i <= (digits - 1) / 3; i++)
            {
                divisor *= 1000;
            }

            bool first = true;
            while (divisor > 0)
            {
                long group = number / divisor % 1000;
                if (!first)
                {
                    Append(GroupGap);
                }

                Append(OpenDigits);
                AppendDigits(group, first ? CountDigits(group) : 3);
                Append(CloseDigits);
                first = false;
                divisor /= 1000;
            }
        }

        public void ApplyTo(TMP_Text text) => text.SetCharArray(_chars, 0, _length);

        private long Sign(long value)
        {
            if (value >= 0)
            {
                return value;
            }

            _chars[_length++] = '\u2212';
            return value == long.MinValue ? long.MaxValue : -value;
        }

        private void AppendDigits(long number, int digits)
        {
            for (int i = digits - 1; i >= 0; i--)
            {
                _chars[_length + i] = (char)('0' + (number % 10));
                number /= 10;
            }

            _length += digits;
        }

        private void Append(string text)
        {
            for (int i = 0; i < text.Length; i++)
            {
                _chars[_length++] = text[i];
            }
        }

        private static int CountDigits(long number)
        {
            int digits = 1;
            while (number >= 10)
            {
                number /= 10;
                digits++;
            }

            return digits;
        }
    }
}
