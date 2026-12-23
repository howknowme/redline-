using System;
using System.Globalization;
using System.Text;
using Redline.Contracts;
using Redline.Data;

namespace Redline.Localization
{
    /// <summary>Language-aware numbers and units. Used on value change, not every frame.</summary>
    public sealed class DisplayFormatter
    {
        public const char NoBreakSpace = '\u00A0';
        public const char Minus = '\u2212';
        private const float KmhToMph = 0.621371f;

        private readonly ILocalizationService _localization;

        public DisplayFormatter(ILocalizationService localization) =>
            _localization = localization ?? throw new ArgumentNullException(nameof(localization));

        private bool IsEnglish => _localization.Language == "en";
        private char DecimalSeparator => IsEnglish ? '.' : ',';

        /// <summary>8 420 in every language, the same as the running counters.</summary>
        public string Integer(long value)
        {
            string digits = Math.Abs((decimal)value).ToString("0", CultureInfo.InvariantCulture);
            var builder = new StringBuilder(digits.Length + 6);
            if (value < 0)
            {
                builder.Append(Minus);
            }

            for (int i = 0; i < digits.Length; i++)
            {
                if (i > 0 && (digits.Length - i) % 3 == 0)
                {
                    builder.Append(NoBreakSpace);
                }

                builder.Append(digits[i]);
            }

            return builder.ToString();
        }

        public string Decimal(float value, int fractionDigits)
        {
            string text = Math.Abs(value).ToString("F" + fractionDigits, CultureInfo.InvariantCulture);
            bool isZero = text.Trim('0', '.').Length == 0;
            return (value < 0f && !isZero ? Minus.ToString() : string.Empty) + text.Replace('.', DecimalSeparator);
        }

        /// <summary>Accepts both separators and both minus signs, because players type either.</summary>
        public static bool TryParse(string? text, out float value)
        {
            string normalized = (text ?? string.Empty).Trim().Replace(',', '.').Replace(Minus, '-');
            return float.TryParse(normalized, NumberStyles.Float, CultureInfo.InvariantCulture, out value)
                && !float.IsNaN(value) && !float.IsInfinity(value);
        }

        public string Percent(float value01) =>
            Math.Round(value01 * 100f).ToString("0", CultureInfo.InvariantCulture) + "%";

        public string Multiplier(int value) => "×" + value.ToString(CultureInfo.InvariantCulture);

        /// <summary>m:ss.t</summary>
        public string Duration(double seconds)
        {
            bool valid = seconds > 0d && seconds < 1e9;
            long tenths = valid ? (long)Math.Floor(seconds * 10d) : 0;
            long minutes = tenths / 600;
            return minutes.ToString(CultureInfo.InvariantCulture) + ":"
                + ((tenths / 10) % 60).ToString("00", CultureInfo.InvariantCulture)
                + DecimalSeparator + (tenths % 10).ToString(CultureInfo.InvariantCulture);
        }

        /// <summary>h:mm:ss for totals.</summary>
        public string LongDuration(double seconds)
        {
            long total = seconds > 0d && seconds < 1e12 ? (long)seconds : 0;
            return (total / 3600).ToString(CultureInfo.InvariantCulture) + ":"
                + ((total / 60) % 60).ToString("00", CultureInfo.InvariantCulture) + ":"
                + (total % 60).ToString("00", CultureInfo.InvariantCulture);
        }

        /// <summary>The English form is ISO: the order of day and month cannot be misread.</summary>
        public string Date(DateTime local) =>
            local.ToString(IsEnglish ? "yyyy'-'MM'-'dd" : "dd'.'MM'.'yyyy", CultureInfo.InvariantCulture);

        public string Distance(float meters, SpeedUnit unit)
        {
            bool miles = unit == SpeedUnit.MilesPerHour;
            float value = meters / 1000f * (miles ? KmhToMph : 1f);
            return Decimal(value, 2) + NoBreakSpace + _localization.Get(miles ? "unit.miles" : "unit.kilometers");
        }

        public static float Speed(float kmh, SpeedUnit unit) => unit == SpeedUnit.MilesPerHour ? kmh * KmhToMph : kmh;

        public string SpeedText(float kmh, SpeedUnit unit) => Decimal(Speed(kmh, unit), 0) + NoBreakSpace + SpeedUnitName(unit);

        public string SpeedUnitName(SpeedUnit unit) =>
            _localization.Get(unit == SpeedUnit.MilesPerHour ? "unit.mph" : "unit.kmh");
    }
}
