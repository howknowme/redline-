using System.Collections.Generic;
using System.IO;
using System.Text;
using Redline.Localization;
using Redline.UI;
using TMPro;
using UnityEditor;
using UnityEngine;
using UnityEngine.TextCore.LowLevel;

namespace Redline.Editor.Setup
{
    /// <summary>Creates TextMeshPro fonts and fills them with every character used by the localization tables.</summary>
    internal static class FontAssetBuilder
    {
        private const int SamplingSize = 90;
        private const int Padding = 9;
        private const int AtlasSize = 2048;

        public static TMP_FontAsset GetOrCreate(string fontFile, string assetName)
        {
            string path = RedlinePaths.Fonts + "/" + assetName + ".asset";
            TMP_FontAsset existing = AssetDatabase.LoadAssetAtPath<TMP_FontAsset>(path);
            if (existing != null)
            {
                return existing;
            }

            Font source = AssetDatabase.LoadAssetAtPath<Font>(RedlinePaths.Fonts + "/" + fontFile);
            if (source == null)
            {
                throw new FileNotFoundException("Font file is missing.", RedlinePaths.Fonts + "/" + fontFile);
            }

            TMP_FontAsset asset = TMP_FontAsset.CreateFontAsset(source, SamplingSize, Padding, GlyphRenderMode.SDFAA,
                AtlasSize, AtlasSize, AtlasPopulationMode.Dynamic, true);
            asset.name = assetName;
            asset.italicStyle = UiTokens.Type.Slant;
            AssetDatabase.CreateAsset(asset, path);
            asset.material.name = assetName + " Material";
            asset.atlasTextures[0].name = assetName + " Atlas";
            AssetDatabase.AddObjectToAsset(asset.material, asset);
            AssetDatabase.AddObjectToAsset(asset.atlasTextures[0], asset);

            if (!asset.TryAddCharacters(RequiredCharacters(), out string missing))
            {
                Debug.LogWarning("[REDLINE] " + assetName + " has no glyphs for: " + missing);
            }

            EditorUtility.SetDirty(asset);
            return asset;
        }

        /// <summary>ASCII, number formatting signs and all characters of both language tables.</summary>
        public static string RequiredCharacters()
        {
            var characters = new SortedSet<char>();
            for (char c = ' '; c <= '~'; c++)
            {
                characters.Add(c);
            }

            foreach (char c in new[] { DisplayFormatter.NoBreakSpace, DisplayFormatter.Minus, '×', '°', '—', '…', '·' })
            {
                characters.Add(c);
            }

            foreach (string file in Directory.GetFiles(RedlinePaths.Tables, "*.json"))
            {
                string language = Path.GetFileNameWithoutExtension(file);
                foreach (string text in LocalizationTable.Parse(language, File.ReadAllText(file)).Entries.Values)
                {
                    foreach (char c in text)
                    {
                        characters.Add(c);
                    }
                }
            }

            var builder = new StringBuilder(characters.Count);
            foreach (char c in characters)
            {
                builder.Append(c);
            }

            return builder.ToString();
        }
    }
}
