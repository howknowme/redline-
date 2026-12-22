using Redline.App;
using Redline.UI;
using UnityEngine;

namespace Redline.PreviewData
{
    /// <summary>
    /// Connects scripted data to the interface. Exists only in the preview scene: the assembly is compiled
    /// for the editor (or with REDLINE_PREVIEW) and is absent from release builds.
    /// </summary>
    public sealed class PreviewInstaller : MonoBehaviour
    {
        [SerializeField] internal AppRoot root;
        [SerializeField] internal LocalizedText watermark;

        private PreviewVehicle _vehicle;

        private void Start()
        {
            watermark.Bind(root.Localization);
            _vehicle = new PreviewVehicle();
            root.Systems.RegisterTrack(new PreviewTrack());
            root.Systems.RegisterVehicle(_vehicle, _vehicle, _vehicle);
        }

        private void Update() => _vehicle.Advance(Time.deltaTime);
    }
}
