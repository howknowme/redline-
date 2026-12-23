using System;
using Redline.Contracts;
using Redline.Data;
using UnityEngine;

namespace Redline.Audio
{
    /// <summary>Interface sounds and the volume settings of all buses.</summary>
    public sealed class UnityAudioService : IAudioService
    {
        private readonly AudioSource _uiSource;
        private readonly AudioBuses _buses;
        private readonly AudioClip[] _uiClips;

        public UnityAudioService(AudioSource uiSource, AudioBuses buses)
        {
            _uiSource = uiSource != null ? uiSource : throw new ArgumentNullException(nameof(uiSource));
            _buses = buses ?? throw new ArgumentNullException(nameof(buses));
            _uiSource.playOnAwake = false;
            _uiSource.spatialBlend = 0f;
            _uiSource.ignoreListenerPause = true;
            _uiSource.outputAudioMixerGroup = buses.Group(AudioBus.Interface);
            _uiClips = new[]
            {
                UiClickSynth.Create("UiNavigate", 1900f, 0.03f, 0.25f),
                UiClickSynth.Create("UiConfirm", 900f, 0.07f, 0.6f),
                UiClickSynth.Create("UiBack", 520f, 0.06f, 0.5f),
                UiClickSynth.Create("UiError", 220f, 0.14f, 0.6f),
            };
        }

        public void ApplyVolumes(Data.AudioSettings settings) => _buses.Apply(settings);

        public void PlayUi(UiSound sound)
        {
            if (!_buses.IsMuted(AudioBus.Interface))
            {
                _uiSource.PlayOneShot(_uiClips[(int)sound], _buses.Gain(AudioBus.Interface));
            }
        }
    }
}
