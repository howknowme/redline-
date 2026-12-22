using UnityEngine;

namespace Redline.Audio
{
    /// <summary>Generates short mechanical clicks, so the interface has sound without external assets.</summary>
    internal static class UiClickSynth
    {
        private const int SampleRate = 44100;

        public static AudioClip Create(string name, float frequency, float seconds, float gain)
        {
            int count = Mathf.CeilToInt(SampleRate * seconds);
            var samples = new float[count];
            uint noise = 2463534242u;
            for (int i = 0; i < count; i++)
            {
                float time = (float)i / SampleRate;
                float envelope = Mathf.Exp(-time * 6f / seconds) * Mathf.Clamp01(i / 40f);
                noise ^= noise << 13;
                noise ^= noise >> 17;
                noise ^= noise << 5;
                float grain = ((noise / (float)uint.MaxValue) - 0.5f) * 0.35f;
                samples[i] = (Mathf.Sin(2f * Mathf.PI * frequency * time) + grain) * envelope * gain * 0.5f;
            }

            AudioClip clip = AudioClip.Create(name, count, 1, SampleRate, false);
            clip.SetData(samples, 0);
            return clip;
        }
    }
}
