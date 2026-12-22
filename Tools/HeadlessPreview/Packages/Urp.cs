// Headless stand-in for the parts of the Universal Render Pipeline used by the project. Not Unity code.
namespace UnityEngine.Rendering.Universal
{
    public abstract class ScriptableRendererData : ScriptableObject { }

    public class PostProcessData : ScriptableObject { }

    public class UniversalRendererData : ScriptableRendererData
    {
        public PostProcessData postProcessData;
    }

    public class UniversalRenderPipelineAsset : RenderPipelineAsset
    {
        public int msaaSampleCount { get; set; }
        public float shadowDistance { get; set; }
        public int shadowCascadeCount { get; set; }
        public float renderScale { get; set; } = 1f;
        public bool supportsHDR { get; set; }
        public int mainLightShadowmapResolution { get; set; }

        public static UniversalRenderPipelineAsset Create(ScriptableRendererData rendererData = null) =>
            CreateInstance<UniversalRenderPipelineAsset>();
#if REAL_ENGINE
        public override RenderPipeline CreatePipeline() => null;
#endif
    }
}
