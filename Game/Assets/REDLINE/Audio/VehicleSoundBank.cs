using System;
using UnityEngine;

namespace Redline.Audio
{
    /// <summary>
    /// Recordings of one car. Every field may stay empty: a missing sound is simply not played. All clips except
    /// the blow-off valve must be seamless loops.
    /// </summary>
    [CreateAssetMenu(menuName = "REDLINE/Vehicle Sound Bank", fileName = "VehicleSoundBank")]
    public sealed class VehicleSoundBank : ScriptableObject
    {
        [Serializable]
        public struct EngineLayer
        {
            public AudioClip clip;
            [Tooltip("Engine speed of the recording.")]
            public float rpm;
        }

        [Header("Engine")]
        [Tooltip("Recorded under load, in ascending order of rpm.")]
        [SerializeField] internal EngineLayer[] load = Array.Empty<EngineLayer>();
        [Tooltip("Recorded with the throttle closed, in ascending order of rpm.")]
        [SerializeField] internal EngineLayer[] coast = Array.Empty<EngineLayer>();

        [Header("Turbo")]
        [SerializeField] internal AudioClip turboWhistle;
        [SerializeField] internal AudioClip blowOff;

        [Header("Surface and air")]
        [SerializeField] internal AudioClip tyreSkid;
        [SerializeField] internal AudioClip wind;
    }
}
