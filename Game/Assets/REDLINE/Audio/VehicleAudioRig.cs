using System;
using System.Collections.Generic;
using Redline.Audio.Model;
using Redline.Data;
using UnityEngine;

namespace Redline.Audio
{
    /// <summary>Plays a <see cref="VehicleSoundBank"/> with the volumes of <see cref="VehicleAudioModel"/>.</summary>
    public sealed class VehicleAudioRig : IDisposable
    {
        private const float MasterFadeRate = 8f;

        private readonly AudioBuses _buses;
        private readonly GameObject _root;
        private readonly VehicleAudioModel _model = new VehicleAudioModel();
        private readonly EngineVoices _load;
        private readonly EngineVoices _coast;
        private readonly AudioSource _turbo;
        private readonly AudioSource _tyre;
        private readonly AudioSource _wind;
        private readonly AudioSource _blowOff;
        private readonly AudioClip _blowOffClip;
        private Core.Motion.SmoothedValue _master;
        private bool _silent = true;

        /// <param name="bank">Optional. Without it nothing is created and nothing is played.</param>
        public VehicleAudioRig(VehicleSoundBank bank, AudioBuses buses, Transform parent)
        {
            _buses = buses ?? throw new ArgumentNullException(nameof(buses));
            if (bank == null)
            {
                return;
            }

            _root = new GameObject("Vehicle Audio");
            _root.transform.SetParent(parent, false);
            _load = new EngineVoices(bank.load, AddLoop);
            _coast = new EngineVoices(bank.coast, AddLoop);
            _turbo = AddLoop(bank.turboWhistle, AudioBus.Engine);
            _tyre = AddLoop(bank.tyreSkid, AudioBus.Tyres);
            _wind = AddLoop(bank.wind, AudioBus.Environment);
            _blowOffClip = bank.blowOff;
            _blowOff = _blowOffClip != null ? AddSource(AudioBus.Engine) : null;
        }

        public bool HasEngine => (_load != null && _load.Count > 0) || (_coast != null && _coast.Count > 0);
        public bool HasTyres => _tyre != null;
        public bool HasEnvironment => _wind != null;

        /// <param name="audible">False in menus and pause: all layers fade out together.</param>
        public void Tick(in VehicleAudioInput input, bool audible, float unscaledDeltaTime)
        {
            if (_root == null || (!audible && _silent))
            {
                return;
            }

            if (audible && _silent)
            {
                _model.Reset();
                _master.Reset();
                _master.Tick(0f, MasterFadeRate, 0f);
            }

            float master = _master.Tick(audible ? 1f : 0f, MasterFadeRate, unscaledDeltaTime);
            _silent = !audible && master < 0.001f;
            master = _silent ? 0f : master;
            if (audible)
            {
                _model.Tick(input, unscaledDeltaTime);
            }

            float engine = master * _buses.Gain(AudioBus.Engine);
            // With one set of recordings it plays all the time instead of dropping out with the throttle.
            _load.Render(_model.Rpm, engine * (_coast.Count > 0 ? _model.LoadGain : 1f));
            _coast.Render(_model.Rpm, engine * (_load.Count > 0 ? _model.CoastGain : 1f));
            Render(_turbo, engine * _model.Boost, _model.TurboPitch);
            Render(_tyre, master * _buses.Gain(AudioBus.Tyres) * _model.TyreGain, _model.TyrePitch);
            Render(_wind, master * _buses.Gain(AudioBus.Environment) * _model.WindGain, _model.WindPitch);
            if (audible && _model.BlowOff && _blowOff != null)
            {
                _blowOff.PlayOneShot(_blowOffClip, engine);
            }
        }

        public void Dispose()
        {
            if (_root != null)
            {
                UnityEngine.Object.Destroy(_root);
            }
        }

        private static void Render(AudioSource source, float volume, float pitch)
        {
            if (source != null)
            {
                source.volume = volume;
                source.pitch = pitch;
            }
        }

        private AudioSource AddLoop(AudioClip clip, AudioBus bus)
        {
            if (clip == null)
            {
                return null;
            }

            AudioSource source = AddSource(bus);
            source.clip = clip;
            source.loop = true;
            source.volume = 0f;
            source.Play();
            return source;
        }

        private AudioSource AddSource(AudioBus bus)
        {
            AudioSource source = _root.AddComponent<AudioSource>();
            source.playOnAwake = false;
            source.spatialBlend = 0f;
            source.outputAudioMixerGroup = _buses.Group(bus);
            return source;
        }

        /// <summary>Recordings of one kind at different engine speeds.</summary>
        private sealed class EngineVoices
        {
            private readonly List<AudioSource> _sources = new List<AudioSource>();
            private readonly List<float> _rpm = new List<float>();
            private readonly float[] _gains;

            public EngineVoices(VehicleSoundBank.EngineLayer[] layers, Func<AudioClip, AudioBus, AudioSource> add)
            {
                var sorted = (VehicleSoundBank.EngineLayer[])layers.Clone();
                Array.Sort(sorted, (a, b) => a.rpm.CompareTo(b.rpm));
                foreach (VehicleSoundBank.EngineLayer layer in sorted)
                {
                    // Two recordings of the same speed cannot be blended by speed.
                    if (layer.clip != null && layer.rpm > 0f && (_rpm.Count == 0 || layer.rpm > _rpm[_rpm.Count - 1]))
                    {
                        _sources.Add(add(layer.clip, AudioBus.Engine));
                        _rpm.Add(layer.rpm);
                    }
                }

                _gains = new float[_sources.Count];
            }

            public int Count => _sources.Count;

            public void Render(float rpm, float volume)
            {
                LayerBlend.Crossfade(_rpm, rpm, _gains);
                for (int i = 0; i < _sources.Count; i++)
                {
                    VehicleAudioRig.Render(_sources[i], volume * _gains[i], LayerBlend.Pitch(rpm, _rpm[i]));
                }
            }
        }
    }
}
