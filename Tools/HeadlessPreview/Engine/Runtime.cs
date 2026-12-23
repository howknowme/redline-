// Headless stand-in for engine services. Not Unity code.
using System;
using System.Collections.Generic;
using System.IO;
using HeadlessPreview;

namespace UnityEngine.Events
{
    public delegate void UnityAction();
    public delegate void UnityAction<T>(T value);

    public abstract class UnityEventBase { }

    public class UnityEvent : UnityEventBase
    {
        private UnityAction _calls;
        public void AddListener(UnityAction call) => _calls += call;
        public void RemoveListener(UnityAction call) => _calls -= call;
        public void Invoke() => _calls?.Invoke();
    }

    public class UnityEvent<T> : UnityEventBase
    {
        private UnityAction<T> _calls;
        public void AddListener(UnityAction<T> call) => _calls += call;
        public void RemoveListener(UnityAction<T> call) => _calls -= call;
        public void Invoke(T value) => _calls?.Invoke(value);
    }
}

namespace UnityEngine.Audio
{
    public class AudioMixer : Object
    {
        public bool SetFloat(string name, float value) => true;
        public bool GetFloat(string name, out float value)
        {
            value = 0f;
            return true;
        }

        public AudioMixerGroup[] FindMatchingGroups(string subPath) => new[] { new AudioMixerGroup { name = subPath } };
    }

    public class AudioMixerGroup : Object { }
}

namespace UnityEngine.Rendering
{
    public class RenderPipelineAsset : ScriptableObject { }

    public static class GraphicsSettings
    {
        public static RenderPipelineAsset defaultRenderPipeline { get; set; }
    }
}

namespace UnityEngine.SceneManagement
{
    public struct Scene
    {
        internal string Path;
        public string path => Path;
        public GameObject[] GetRootGameObjects() => World.Roots.ToArray();
    }

    public static class SceneManager
    {
        internal static string ActivePath = string.Empty;
        public static Scene GetActiveScene() => new Scene { Path = ActivePath };
    }
}

namespace UnityEngine
{
    public enum FullScreenMode { ExclusiveFullScreen, FullScreenWindow, MaximizedWindow, Windowed }

    public enum CursorLockMode { None, Locked, Confined }

    public enum CameraClearFlags { Skybox = 1, SolidColor = 2, Depth = 3, Nothing = 4 }

    public enum ColorSpace { Gamma, Linear }

    public static class Application
    {
        public static string persistentDataPath { get; set; } = string.Empty;
        public static int targetFrameRate { get; set; } = -1;
        public static bool isPlaying => World.IsPlaying;
        public static void Quit() { }
    }

    public static class Time
    {
        public static float timeScale { get; set; } = 1f;
        public static float deltaTime { get; private set; }
        public static float unscaledDeltaTime { get; private set; }
        public static float unscaledTime { get; private set; }
        public static int frameCount { get; private set; }

        internal static void Advance(float step)
        {
            unscaledDeltaTime = step;
            deltaTime = step * timeScale;
            unscaledTime += step;
            frameCount++;
        }
    }

    public static class Debug
    {
        public static List<string> Errors { get; } = new List<string>();
        public static List<string> Lines { get; } = new List<string>();
        public static void Log(object message) => Lines.Add("  " + message);
        public static void LogWarning(object message) => Lines.Add("! " + message);
        public static void LogError(object message) => Errors.Add(message.ToString());
        public static void LogException(Exception exception) => Errors.Add(exception.ToString());
    }

    public static class Screen
    {
        public static int width { get; set; } = 1920;
        public static int height { get; set; } = 1080;
        public static FullScreenMode fullScreenMode { get; private set; }

        public static void SetResolution(int width, int height, FullScreenMode mode)
        {
            Screen.width = width;
            Screen.height = height;
            fullScreenMode = mode;
        }
    }

    public sealed class Display
    {
        public static Display main { get; } = new Display();
        public int systemWidth { get; set; } = 3840;
        public int systemHeight { get; set; } = 2160;
    }

    public static class Cursor
    {
        public static bool visible { get; set; } = true;
        public static CursorLockMode lockState { get; set; }
    }

    public static class QualitySettings
    {
        public static Rendering.RenderPipelineAsset renderPipeline { get; set; }
        public static int vSyncCount { get; set; }
        public static int globalTextureMipmapLimit { get; set; }
    }

    public class Shader : Object
    {
        public static Shader Find(string name) => new Shader { name = name };
    }

    public class Material : Object
    {
        public Material(Shader shader) { }
    }

    public class Texture2D : Object
    {
        public Texture2D(int width, int height) { }
    }

    public class Font : Object
    {
        internal string File;
    }

    public class TextAsset : Object
    {
        public TextAsset(string text) => this.text = text;
        public string text { get; }
    }

    public class Camera : Behaviour
    {
        public CameraClearFlags clearFlags { get; set; } = CameraClearFlags.Skybox;
        public Color backgroundColor { get; set; }
    }

    public class AudioListener : Behaviour
    {
        public static float volume { get; set; } = 1f;
    }

    public class AudioClip : Object
    {
        private float[] _data;

        public static AudioClip Create(string name, int lengthSamples, int channels, int frequency, bool stream) =>
            new AudioClip { name = name, _data = new float[lengthSamples * channels] };

        public bool SetData(float[] data, int offsetSamples)
        {
            data.CopyTo(_data, offsetSamples);
            return true;
        }
    }

    public class AudioSource : Behaviour
    {
        internal static readonly List<string> Played = new List<string>();
        public bool playOnAwake { get; set; } = true;
        public AudioClip clip { get; set; }
        public bool loop { get; set; }
        public float volume { get; set; } = 1f;
        public float pitch { get; set; } = 1f;
        public bool isPlaying { get; private set; }
        public Audio.AudioMixerGroup outputAudioMixerGroup { get; set; }
        public void Play() => isPlaying = true;
        public void Stop() => isPlaying = false;
        public float spatialBlend { get; set; }
        public bool ignoreListenerPause { get; set; }
        public void PlayOneShot(AudioClip clip, float volumeScale = 1f) => Played.Add(clip.name);
    }
}
