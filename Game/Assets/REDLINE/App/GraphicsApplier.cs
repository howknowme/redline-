using System;
using Redline.Data;
using UnityEngine;
using UnityEngine.Rendering.Universal;

namespace Redline.App
{
    /// <summary>Applies quality settings to a runtime copy of the URP asset, so the project asset stays unchanged.</summary>
    public sealed class GraphicsApplier : IDisposable
    {
        private static readonly float[] ShadowDistances = { 0f, 40f, 80f, 150f };
        private static readonly int[] ShadowCascades = { 1, 1, 2, 4 };
        private static readonly int[] MsaaSamples = { 1, 2, 4, 8 };

        private readonly UnityEngine.Rendering.RenderPipelineAsset _original;
        private readonly UniversalRenderPipelineAsset _runtime;

        public GraphicsApplier()
        {
            _original = QualitySettings.renderPipeline;
            var source = (_original != null ? _original : UnityEngine.Rendering.GraphicsSettings.defaultRenderPipeline)
                as UniversalRenderPipelineAsset;
            if (source != null)
            {
                _runtime = UnityEngine.Object.Instantiate(source);
                _runtime.name = source.name + " (Runtime)";
                QualitySettings.renderPipeline = _runtime;
            }
        }

        public void Apply(GraphicsSettings settings)
        {
            QualitySettings.vSyncCount = settings.VSync ? 1 : 0;
            Application.targetFrameRate = settings.FpsLimit > 0 ? settings.FpsLimit : -1;
            QualitySettings.globalTextureMipmapLimit = (int)QualityTier.High - (int)settings.Textures;
            if (_runtime == null)
            {
                return;
            }

            int shadows = (int)settings.Shadows;
            _runtime.shadowDistance = ShadowDistances[shadows];
            _runtime.shadowCascadeCount = ShadowCascades[shadows];
            _runtime.msaaSampleCount = MsaaSamples[(int)settings.AntiAliasing];
        }

        public void Dispose()
        {
            if (_runtime != null)
            {
                QualitySettings.renderPipeline = _original;
                UnityEngine.Object.Destroy(_runtime);
            }
        }
    }
}
