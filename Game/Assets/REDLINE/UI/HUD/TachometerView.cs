using Redline.Core;
using Redline.Core.Motion;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Analog rev counter. The scale is rebuilt only when the engine limits change.</summary>
    public sealed class TachometerView : MonoBehaviour
    {
        public const float StartAngle = 200f;
        public const float EndAngle = -20f;
        private const float RpmPerMark = 1000f;

        [SerializeField] internal ArcGraphic scale;
        [SerializeField] internal ArcGraphic redZone;
        [SerializeField] internal RectTransform needle;
        [SerializeField] internal TMP_Text[] marks = new TMP_Text[0];
        [SerializeField] internal float markRadius = 116f;

        private float _maxRpm = -1f;
        private float _redlineRpm = -1f;
        private SmoothedValue _shown;

        public void ResetMotion() => _shown.Reset();

        public void Render(float rpm, float redlineRpm, float maxRpm, float deltaTime)
        {
            maxRpm = MathUtil.Finite(maxRpm);
            if (maxRpm < RpmPerMark)
            {
                return;
            }

            // The scale always ends on a whole mark.
            maxRpm = Mathf.Min(Mathf.Ceil(maxRpm / RpmPerMark), marks.Length - 1) * RpmPerMark;
            redlineRpm = Mathf.Clamp(MathUtil.Finite(redlineRpm, maxRpm), 0f, maxRpm);
            if (!Mathf.Approximately(maxRpm, _maxRpm) || !Mathf.Approximately(redlineRpm, _redlineRpm))
            {
                BuildScale(maxRpm, redlineRpm);
            }

            float target = Mathf.Clamp(MathUtil.Finite(rpm), 0f, maxRpm);
            float shown = _shown.Tick(target, UiTokens.Timing.NeedleRate, deltaTime);
            needle.localRotation = Quaternion.Euler(0f, 0f, AngleFor(shown, maxRpm));
        }

        public static float AngleFor(float rpm, float maxRpm) =>
            Mathf.Lerp(StartAngle, EndAngle, maxRpm > 0f ? rpm / maxRpm : 0f);

        private void BuildScale(float maxRpm, float redlineRpm)
        {
            _maxRpm = maxRpm;
            _redlineRpm = redlineRpm;
            int count = Mathf.RoundToInt(maxRpm / RpmPerMark);
            scale.SetArc(StartAngle, EndAngle, 4f);
            scale.SetTicks(count, 1, 16f);
            redZone.gameObject.SetActive(redlineRpm < maxRpm);
            redZone.SetArc(AngleFor(redlineRpm, maxRpm), EndAngle, 12f);
            for (int i = 0; i < marks.Length; i++)
            {
                bool used = i <= count;
                marks[i].gameObject.SetActive(used);
                if (used)
                {
                    marks[i].rectTransform.anchoredPosition =
                        ArcGraphic.Direction(AngleFor(i * RpmPerMark, maxRpm)) * markRadius;
                    marks[i].SetText("{0}", i);
                    marks[i].color = i * RpmPerMark >= redlineRpm ? UiTokens.Palette.RacingRed : UiTokens.Palette.WarmWhite;
                }
            }
        }
    }
}
