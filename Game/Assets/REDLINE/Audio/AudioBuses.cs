using System;
using Redline.Data;
using UnityEngine;
using UnityEngine.Audio;

namespace Redline.Audio
{
    /// <summary>
    /// Volume of each bus. With a mixer the values go to its exposed parameters and sources play through its groups.
    /// Without one every source multiplies its own volume by <see cref="Gain"/>.
    /// </summary>
    public sealed class AudioBuses
    {
        /// <summary>Buses routed through the mixer. The group and the exposed "[Name]Volume" parameter share the name.</summary>
        public static readonly AudioBus[] MixerBuses =
        {
            AudioBus.Engine, AudioBus.Tyres, AudioBus.Environment, AudioBus.Music, AudioBus.Interface,
        };

        private const float SilenceDecibels = -80f;

        private readonly AudioMixer _mixer;
        private readonly float[] _volumes = new float[Enum.GetValues(typeof(AudioBus)).Length];

        /// <param name="mixer">Optional.</param>
        public AudioBuses(AudioMixer mixer) => _mixer = mixer;

        public static string Parameter(AudioBus bus) => bus + "Volume";

        /// <summary>Volume a source has to apply itself.</summary>
        public float Gain(AudioBus bus) => _mixer != null ? 1f : _volumes[(int)bus];

        /// <summary>True when the player turned the bus off.</summary>
        public bool IsMuted(AudioBus bus) => _volumes[(int)bus] <= 0f;

        /// <summary>Mixer group of the bus, or null without a mixer.</summary>
        public AudioMixerGroup Group(AudioBus bus)
        {
            AudioMixerGroup[] groups = _mixer != null ? _mixer.FindMatchingGroups(bus.ToString()) : null;
            return groups != null && groups.Length > 0 ? groups[0] : null;
        }

        public void Apply(Data.AudioSettings settings)
        {
            AudioListener.volume = settings.Master;
            _volumes[(int)AudioBus.Master] = settings.Master;
            _volumes[(int)AudioBus.Engine] = settings.Engine;
            _volumes[(int)AudioBus.Tyres] = settings.Tyres;
            _volumes[(int)AudioBus.Environment] = settings.Environment;
            _volumes[(int)AudioBus.Music] = settings.Music;
            _volumes[(int)AudioBus.Interface] = settings.Interface;
            if (_mixer == null)
            {
                return;
            }

            foreach (AudioBus bus in MixerBuses)
            {
                _mixer.SetFloat(Parameter(bus), ToDecibels(_volumes[(int)bus]));
            }
        }

        private static float ToDecibels(float volume) =>
            volume <= 0.0001f ? SilenceDecibels : Mathf.Max(SilenceDecibels, 20f * Mathf.Log10(volume));
    }
}
