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
        private PreviewReplay _replay;
        private PreviewLoader _loader;

        private void Start()
        {
            watermark.Bind(root.Localization);
            _vehicle = new PreviewVehicle();
            _replay = new PreviewReplay(_vehicle);
            _loader = new PreviewLoader(Connect);
            root.Systems.RegisterLoader(_loader);
        }

        private void Connect()
        {
            root.Systems.RegisterTrack(new PreviewTrack());
            root.Systems.RegisterVehicle(_vehicle, _vehicle, _vehicle);
            root.Systems.RegisterReplay(_replay, _replay);
        }

        private void Update()
        {
            _loader.Advance(Time.unscaledDeltaTime);
            _vehicle.Advance(Time.deltaTime);
            _replay.Advance(Time.deltaTime);
        }
    }
}
