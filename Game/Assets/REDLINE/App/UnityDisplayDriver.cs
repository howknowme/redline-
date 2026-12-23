using System.Collections.Generic;
using Redline.Contracts;
using Redline.Data;
using Redline.Settings;
using UnityEngine;

namespace Redline.App
{
    public sealed class UnityDisplayDriver : IDisplayDriver
    {
        public UnityDisplayDriver()
        {
            int width = Display.main.systemWidth;
            int height = Display.main.systemHeight;
            var modes = new List<DisplayResolution>();
            foreach (DisplayResolution mode in SettingsCatalog.SupportedResolutions)
            {
                if (mode.Width <= width && mode.Height <= height)
                {
                    modes.Add(mode);
                }
            }

            // A smaller monitor still needs one working entry.
            if (modes.Count == 0)
            {
                modes.Add(new DisplayResolution(Mathf.Max(1, width), Mathf.Max(1, height)));
            }

            Resolutions = modes;
        }

        public IReadOnlyList<DisplayResolution> Resolutions { get; }

        public void Apply(int width, int height, DisplayMode mode) => Screen.SetResolution(width, height, ToUnity(mode));

        private static FullScreenMode ToUnity(DisplayMode mode)
        {
            switch (mode)
            {
                case DisplayMode.ExclusiveFullscreen:
                    return FullScreenMode.ExclusiveFullScreen;
                case DisplayMode.Borderless:
                    return FullScreenMode.FullScreenWindow;
                default:
                    return FullScreenMode.Windowed;
            }
        }
    }
}
