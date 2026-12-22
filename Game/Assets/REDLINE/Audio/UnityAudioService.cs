using System;
using Redline.Contracts;
using Redline.Data;
using UnityEngine;
using UnityEngine.Audio;

namespace Redline.Audio
{
    /// <summary>
    /// Volume routing and interface sounds. The mixer is optional: until it exists, only the master volume
    /// and interface sounds are active, and the other buses are disabled in the settings.
    /// </summary>
    public sealed class UnityAudioService : IAudioService
    {
        private const float SilenceDecibels = -80f;

        private readonly AudioSource _uiSource;
        private readonly AudioMixer _mixer;
        private readonly AudioClip[] _uiClips;
        private float _uiVolume = 1f;

        /// <param name="mixer">Mixer with exposed parameters EngineVolume, TyresVolume, EnvironmentVolume, MusicVolume.</param>
        public UnityAudioService(AudioSource uiSource, AudioMixer mixer)
        {
            _uiSource = uiSource != null ? uiSource : throw new ArgumentNullException(nameof(uiSource));
            _mixer = mixer;
            _uiSource.playOnAwake = false;
            _uiSource.spatialBlend = 0f;
            _uiSource.ignoreListenerPause = true;
            _uiClips = new[]
            {
                UiClickSynth.Create("UiNavigate", 1900f, 0.03f, 0.25f),
                UiClickSynth.Create("UiConfirm", 900f, 0.07f, 0.6f),
                UiClickSynth.Create("UiBack", 520f, 0.06f, 0.5f),
                UiClickSynth.Create("UiError", 220f, 0.14f, 0.6f),
            };
        }

        public void ApplyVolumes(Data.AudioSettings settings)
        {
            AudioListener.volume = settings.Master;
            _uiVolume = settings.Interface;
            if (_mixer == null)
            {
                return;
            }

            _mixer.SetFloat("EngineVolume", ToDecibels(settings.Engine));
            _mixer.SetFloat("TyresVolume", ToDecibels(settings.Tyres));
            _mixer.SetFloat("EnvironmentVolume", ToDecibels(settings.Environment));
            _mixer.SetFloat("MusicVolume", ToDecibels(settings.Music));
        }

        public void PlayUi(UiSound sound)
        {
            if (_uiVolume > 0f)
            {
                _uiSource.PlayOneShot(_uiClips[(int)sound], _uiVolume);
            }
        }

        private static float ToDecibels(float volume) =>
            volume <= 0.0001f ? SilenceDecibels : Mathf.Max(SilenceDecibels, 20f * Mathf.Log10(volume));
    }
}
