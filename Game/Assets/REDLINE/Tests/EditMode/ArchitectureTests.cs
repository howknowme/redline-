using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.RegularExpressions;
using NUnit.Framework;

namespace Redline.Tests.EditMode
{
    /// <summary>Finds broken module borders without opening Unity.</summary>
    public sealed class ArchitectureTests
    {
        private static readonly Dictionary<string, string> PackageOfNamespace = new Dictionary<string, string>
        {
            { "UnityEngine.UI", "UnityEngine.UI" },
            { "UnityEngine.EventSystems", "UnityEngine.UI" },
            { "UnityEngine.InputSystem", "Unity.InputSystem" },
            { "UnityEngine.Rendering.Universal", "Unity.RenderPipelines.Universal.Runtime" },
            { "TMPro", "Unity.TextMeshPro" },
        };

        [Test]
        public void EveryUsedModuleIsReferenced()
        {
            List<Module> modules = LoadModules();
            var names = new HashSet<string>(modules.Select(m => m.Name));
            var problems = new List<string>();
            foreach (Module module in modules)
            {
                foreach (string file in module.Files(modules))
                {
                    foreach (Match match in Regex.Matches(File.ReadAllText(file), @"^\s*using (?:static )?([A-Za-z.]+);", RegexOptions.Multiline))
                    {
                        string required = Owner(match.Groups[1].Value, names);
                        if (required.Length > 0 && required != module.Name && !module.References.Contains(required))
                        {
                            problems.Add(Path.GetFileName(file) + ": " + module.Name + " does not reference " + required);
                        }
                    }
                }
            }

            Assert.That(problems, Is.Empty);
        }

        [Test]
        public void LogicModulesDoNotTouchTheEngine()
        {
            List<Module> modules = LoadModules();
            string[] offenders = modules.Where(m => m.IsPure).SelectMany(m => m.Files(modules))
                .Where(f => Regex.IsMatch(File.ReadAllText(f), @"\bUnity(Engine|Editor)\."))
                .Select(Path.GetFileName).ToArray();
            Assert.That(modules.Count(m => m.IsPure), Is.GreaterThanOrEqualTo(9));
            Assert.That(offenders, Is.Empty);
        }

        [Test]
        public void GameModulesDoNotKnowPreviewDataAndEditorCode()
        {
            string[] offenders = LoadModules()
                .Where(m => m.Name != "Redline.Editor" && !m.Name.StartsWith("Redline.Tests") && m.Name != "Redline.PreviewData")
                .Where(m => m.References.Contains("Redline.PreviewData") || m.References.Contains("Redline.Editor"))
                .Select(m => m.Name).ToArray();
            Assert.That(offenders, Is.Empty);
        }

        private static string Owner(string usedNamespace, HashSet<string> projectModules)
        {
            for (string part = usedNamespace; part.Length > 0; part = Parent(part))
            {
                if (projectModules.Contains(part))
                {
                    return part;
                }

                if (PackageOfNamespace.TryGetValue(part, out string package))
                {
                    return package;
                }
            }

            return string.Empty;
        }

        private static string Parent(string value) =>
            value.LastIndexOf('.') > 0 ? value.Substring(0, value.LastIndexOf('.')) : string.Empty;

        private static List<Module> LoadModules() => Directory
            .GetFiles(ProjectFiles.Root(), "*.asmdef", SearchOption.AllDirectories)
            .Select(f => new Module(f)).ToList();

        private sealed class Module
        {
            private readonly string _folder;

            public Module(string file)
            {
                string text = File.ReadAllText(file);
                _folder = Path.GetDirectoryName(file) + Path.DirectorySeparatorChar;
                Name = Regex.Match(text, "\"name\":\\s*\"([^\"]+)\"").Groups[1].Value;
                IsPure = Regex.IsMatch(text, "\"noEngineReferences\":\\s*true");
                string list = Regex.Match(text, "\"references\":\\s*\\[([^\\]]*)\\]").Groups[1].Value;
                References = new HashSet<string>(Regex.Matches(list, "\"([^\"]+)\"").Cast<Match>().Select(m => m.Groups[1].Value));
            }

            public string Name { get; }
            public bool IsPure { get; }
            public HashSet<string> References { get; }

            /// <summary>Own files without those of nested modules.</summary>
            public IEnumerable<string> Files(List<Module> all) => Directory
                .GetFiles(_folder, "*.cs", SearchOption.AllDirectories)
                .Where(f => !all.Any(m => m != this && m._folder.Length > _folder.Length && f.StartsWith(m._folder)));
        }
    }
}
