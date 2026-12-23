using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEngine;
using UnityEngine.Rendering;
using UnityEngine.Rendering.Universal;

namespace Redline.Editor.Setup
{
    /// <summary>Windows x64 player settings, input backend and render pipeline.</summary>
    internal static class ProjectConfigurator
    {
        private const string PlayerSettingsAsset = "ProjectSettings/ProjectSettings.asset";
        private const string InputHandlerProperty = "activeInputHandler";
        private const string PostProcessPath = "Packages/com.unity.render-pipelines.universal/Runtime/Data/PostProcessData.asset";
        private const int NewInputSystemOnly = 1;

        /// <returns>True when the editor has to be restarted to switch the input backend.</returns>
        public static bool Configure()
        {
            PlayerSettings.companyName = "REDLINE";
            PlayerSettings.productName = "REDLINE - DRIFT CULTURE";
            PlayerSettings.colorSpace = ColorSpace.Linear;
            PlayerSettings.runInBackground = true;
            PlayerSettings.defaultScreenWidth = 1920;
            PlayerSettings.defaultScreenHeight = 1080;
            PlayerSettings.fullScreenMode = FullScreenMode.FullScreenWindow;
            PlayerSettings.resizableWindow = false;
            PlayerSettings.SetApplicationIdentifier(NamedBuildTarget.Standalone, "com.redline.driftculture");
            if (EditorUserBuildSettings.activeBuildTarget != BuildTarget.StandaloneWindows64)
            {
                EditorUserBuildSettings.SwitchActiveBuildTarget(BuildTargetGroup.Standalone, BuildTarget.StandaloneWindows64);
            }

            EnsureRenderPipeline();
            return EnableInputSystem();
        }

        public static bool IsInputSystemEnabled()
        {
            SerializedProperty property = FindInputHandler(out SerializedObject _);
            return property != null && property.intValue == NewInputSystemOnly;
        }

        private static bool EnableInputSystem()
        {
            SerializedProperty property = FindInputHandler(out SerializedObject settings);
            if (property == null || property.intValue == NewInputSystemOnly)
            {
                return false;
            }

            property.intValue = NewInputSystemOnly;
            settings.ApplyModifiedPropertiesWithoutUndo();
            return true;
        }

        private static SerializedProperty FindInputHandler(out SerializedObject settings)
        {
            Object[] assets = AssetDatabase.LoadAllAssetsAtPath(PlayerSettingsAsset);
            settings = assets.Length > 0 ? new SerializedObject(assets[0]) : null;
            return settings?.FindProperty(InputHandlerProperty);
        }

        private static void EnsureRenderPipeline()
        {
            if (GraphicsSettings.defaultRenderPipeline is UniversalRenderPipelineAsset)
            {
                return;
            }

            string pipelinePath = RedlinePaths.Rendering + "/REDLINE_URP.asset";
            UniversalRenderPipelineAsset pipeline = AssetDatabase.LoadAssetAtPath<UniversalRenderPipelineAsset>(pipelinePath);
            if (pipeline == null)
            {
                Directory.CreateDirectory(RedlinePaths.Rendering);
                UniversalRendererData renderer = ScriptableObject.CreateInstance<UniversalRendererData>();
                renderer.postProcessData = AssetDatabase.LoadAssetAtPath<PostProcessData>(PostProcessPath);
                AssetDatabase.CreateAsset(renderer, RedlinePaths.Rendering + "/REDLINE_Renderer.asset");
                pipeline = UniversalRenderPipelineAsset.Create(renderer);
                pipeline.msaaSampleCount = 4;
                pipeline.shadowDistance = 150f;
                pipeline.shadowCascadeCount = 4;
                AssetDatabase.CreateAsset(pipeline, pipelinePath);
            }

            GraphicsSettings.defaultRenderPipeline = pipeline;
            QualitySettings.renderPipeline = pipeline;
        }

        /// <summary>Keeps scenes added by the developer and puts the main scene first.</summary>
        public static void RegisterMainScene()
        {
            var scenes = new List<EditorBuildSettingsScene>(EditorBuildSettings.scenes);
            if (scenes.Exists(s => s.path == RedlinePaths.MainScene))
            {
                return;
            }

            scenes.Insert(0, new EditorBuildSettingsScene(RedlinePaths.MainScene, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }
    }
}
