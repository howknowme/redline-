using System;
using Redline.Data;
using Redline.Garage;
using Redline.Input.Model;
using Redline.Progress;
using Redline.Scoring;

namespace Redline.App
{
    /// <summary>Combines the range checks of all modules for freshly loaded data. Settings are checked by SettingsService.</summary>
    internal static class SaveSanitizer
    {
        public static void Repair(SaveDocument document)
        {
            if (document == null)
            {
                throw new ArgumentNullException(nameof(document));
            }

            GarageService.Sanitize(document.Garage);
            RecordBook.Sanitize(document.Records);
            ProgressService.Sanitize(document);
            DeviceProfiles.Sanitize(document.Devices);
        }
    }
}
