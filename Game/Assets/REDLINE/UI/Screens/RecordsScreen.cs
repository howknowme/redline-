using System;
using System.Collections.Generic;
using Redline.Core;
using Redline.Data;
using Redline.Progress;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

namespace Redline.UI
{
    /// <summary>Track records, latest runs, profile totals and achievements. Shows stored data only.</summary>
    public sealed class RecordsScreen : UiScreen
    {
        private const int RecordsPage = 0;
        private const int HistoryPage = 1;
        private const int TotalsPage = 2;
        private const int AchievementsPage = 3;

        [SerializeField] internal TabStrip sections;
        [SerializeField] internal ScrollRect scroll;
        [Tooltip("Column names of the first two sections.")]
        [SerializeField] internal GameObject columns;
        [SerializeField] internal TMP_Text emptyText;
        [SerializeField] internal RedlineButton backButton;

        private readonly FocusGrid _focus = new FocusGrid();
        private readonly List<ValueRow>[] _rows = { new List<ValueRow>(), new List<ValueRow>(), new List<ValueRow>(), new List<ValueRow>() };

        private ProgressService Progress => Context.Progress;
        private SpeedUnit Unit => Context.Settings.Active.Interface.SpeedUnit;

        protected override void OnInitialize()
        {
            sections.Initialize();
            sections.Changed += OnSectionChanged;
            backButton.Clicked += () => Context.Commands.GoTo(GameState.MainMenu);
            Context.Localization.LanguageChanged += Refresh;
            sections.Open(0);
        }

        private void OnDestroy()
        {
            if (Context != null)
            {
                Context.Localization.LanguageChanged -= Refresh;
            }
        }

        public override void HandleTab(int direction) => sections.Step(direction);

        public override bool HandleCancel()
        {
            Context.Commands.GoTo(GameState.MainMenu);
            return true;
        }

        protected override void OnShown() => Refresh();

        private void OnSectionChanged(int index)
        {
            scroll.content.anchoredPosition = Vector2.zero;
            scroll.velocity = Vector2.zero;
            Refresh();
        }

        /// <summary>Totals change only between visits, so the rows are filled when the screen opens.</summary>
        private void Refresh()
        {
            if (!IsShown)
            {
                return;
            }

            int count;
            switch (sections.Current)
            {
                case RecordsPage:
                    count = FillRecords();
                    break;
                case HistoryPage:
                    count = FillHistory();
                    break;
                case TotalsPage:
                    count = FillTotals();
                    break;
                default:
                    count = FillAchievements();
                    break;
            }

            bool isTable = sections.Current == RecordsPage || sections.Current == HistoryPage;
            columns.SetActive(isTable && count > 0);
            emptyText.gameObject.SetActive(count == 0);
            _focus.Clear();
            _focus.Add(sections.tabs);
            _focus.AddPage(sections.Page(sections.Current));
            _focus.Add(backButton);
            _focus.Link();
        }

        private int FillRecords()
        {
            var records = new List<TrackRecord>(Progress.Records);
            records.Sort((a, b) => b.BestScore.CompareTo(a.BestScore));
            for (int i = 0; i < records.Count; i++)
            {
                TrackRecord record = records[i];
                ValueRow row = Row(RecordsPage, i);
                row.SetLabel(TrackName(record.TrackId, record.TrackNameKey));
                row.SetColumns(Context.Formatter.Integer(record.BestDrift), Context.Formatter.Multiplier(record.MaxCombo));
                row.SetValue(Context.Formatter.Integer(record.BestScore));
            }

            return HideRest(RecordsPage, records.Count);
        }

        private int FillHistory()
        {
            IReadOnlyList<RunEntry> history = Progress.History;
            for (int i = 0; i < history.Count; i++)
            {
                RunEntry entry = history[i];
                ValueRow row = Row(HistoryPage, i);
                row.SetLabel(Context.Formatter.Date(entry.FinishedAtUtc.ToLocalTime()) + "  "
                    + TrackName(entry.TrackId, entry.TrackNameKey));
                row.SetColumns(Context.Formatter.Integer(entry.BestDrift), Context.Formatter.Multiplier(entry.MaxCombo));
                row.SetValue(Context.Formatter.Integer(entry.Score));
            }

            return HideRest(HistoryPage, history.Count);
        }

        private int FillTotals()
        {
            PlayerProfile profile = Progress.Profile;
            int index = 0;
            Add("records.total.runs", Context.Formatter.Integer(profile.CompletedRuns));
            Add("records.total.score", Context.Formatter.Integer(profile.LifetimeScore));
            Add("records.total.distance", Context.Formatter.Distance((float)profile.TotalDistanceMeters, Unit));
            Add("records.total.drive_time", Context.Formatter.LongDuration(profile.TotalDriveSeconds));
            Add("records.total.drift_time", Context.Formatter.LongDuration(profile.TotalDriftSeconds));
            Add("records.total.best_score", Context.Formatter.Integer(profile.BestScore));
            Add("records.total.best_drift", Context.Formatter.Integer(profile.BestDrift));
            Add("records.total.max_combo", Context.Formatter.Multiplier(profile.MaxCombo));
            Add("records.total.longest_drift", Context.Formatter.Duration(profile.LongestDriftSeconds));
            Add("records.total.max_angle", Context.Formatter.Decimal(profile.MaxDriftAngle, 0) + Context.Localization.Get("unit.degree"));
            Add("records.total.max_speed", Context.Formatter.SpeedText(profile.MaxSpeedKmh, Unit));
            return HideRest(TotalsPage, index);

            void Add(string key, string value) => Row(TotalsPage, index++, key).SetValue(value);
        }

        private int FillAchievements()
        {
            IReadOnlyList<AchievementDefinition> items = AchievementCatalog.Items;
            for (int i = 0; i < items.Count; i++)
            {
                AchievementDefinition item = items[i];
                ValueRow row = Row(AchievementsPage, i, item.TitleKey);
                AchievementUnlock unlock = Progress.Profile.Achievements.Find(a => a.Id == item.Id);
                double value = item.Value(Progress.Profile);
                row.SetMeter(unlock != null ? 1f : (float)(value / item.Target));
                row.SetValue(unlock != null ? Context.Formatter.Date(unlock.UnlockedAtUtc.ToLocalTime())
                    : Format(item.Unit, value) + " / " + Format(item.Unit, item.Target));
            }

            return items.Count;
        }

        private string Format(ProgressUnit unit, double value)
        {
            switch (unit)
            {
                case ProgressUnit.Multiplier:
                    return Context.Formatter.Multiplier((int)value);
                case ProgressUnit.Seconds:
                    return Context.Formatter.LongDuration(value);
                case ProgressUnit.Meters:
                    return Context.Formatter.Distance((float)value, Unit);
                case ProgressUnit.Degrees:
                    return Context.Formatter.Decimal((float)value, 0) + Context.Localization.Get("unit.degree");
                default:
                    return Context.Formatter.Integer((long)value);
            }
        }

        /// <summary>A track removed from the game keeps its records and is shown by its id.</summary>
        private string TrackName(string id, string key) => string.IsNullOrEmpty(key) ? id : Context.Localization.Get(key);

        private ValueRow Row(int page, int index, string labelKey = "")
        {
            List<ValueRow> rows = _rows[page];
            if (index == rows.Count)
            {
                ValueRow created = Instantiate(Context.Theme.valueRow, sections.Page(page));
                created.name = "Row" + (index + 1);
                created.Bind(Context.Localization, labelKey);
                rows.Add(created);
            }

            rows[index].gameObject.SetActive(true);
            return rows[index];
        }

        private int HideRest(int page, int used)
        {
            for (int i = used; i < _rows[page].Count; i++)
            {
                _rows[page][i].gameObject.SetActive(false);
            }

            return used;
        }
    }
}
