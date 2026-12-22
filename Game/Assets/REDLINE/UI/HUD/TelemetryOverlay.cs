using System.Text;
using Redline.Contracts;
using Redline.Data;
using TMPro;
using UnityEngine;

namespace Redline.UI
{
    /// <summary>Developer readout on F3. Refreshes five times per second.</summary>
    [RequireComponent(typeof(Canvas))]
    public sealed class TelemetryOverlay : MonoBehaviour
    {
        private const float Interval = 0.2f;

        [SerializeField] internal TMP_Text output;

        private readonly StringBuilder _builder = new StringBuilder(256);
        private UiContext _context;
        private Canvas _canvas;
        private float _elapsed;
        private int _frames;

        public bool IsOpen => _canvas != null && _canvas.enabled;

        public void Initialize(UiContext context)
        {
            _context = context;
            _canvas = GetComponent<Canvas>();
            _canvas.enabled = false;
        }

        public void Toggle()
        {
            _canvas.enabled = !_canvas.enabled;
            _elapsed = Interval;
            _frames = 0;
        }

        private void Update()
        {
            if (!IsOpen)
            {
                return;
            }

            _elapsed += Time.unscaledDeltaTime;
            _frames++;
            if (_elapsed < Interval)
            {
                return;
            }

            int fps = Mathf.RoundToInt(_frames / _elapsed);
            _elapsed = 0f;
            _frames = 0;
            Render(fps);
        }

        private void Render(int fps)
        {
            _builder.Clear();
            _builder.Append("FPS ").Append(fps).Append("  STATE ").Append(_context.States.Current).Append('\n');
            IVehicleTelemetry vehicle = _context.Systems.Vehicle;
            if (vehicle.IsAvailable)
            {
                _builder.Append("SPEED ").Append(vehicle.SpeedKmh.ToString("0.0")).Append(" km/h  RPM ")
                    .Append(vehicle.Rpm.ToString("0")).Append("  GEAR ").Append(vehicle.Gear).Append('\n');
            }
            else
            {
                _builder.Append("VEHICLE not connected\n");
            }

            IDriftTelemetry drift = _context.Systems.Drift;
            if (drift.IsAvailable)
            {
                DriftSample sample = drift.Sample;
                ScoreSnapshot score = _context.Scoring.Current;
                _builder.Append("ANGLE ").Append(sample.DriftAngle.ToString("0.0")).Append("  TIME ")
                    .Append(sample.DriftDuration.ToString("0.00")).Append("  PROGRESS ")
                    .Append(sample.CheckpointProgress.ToString("0.000")).Append('\n')
                    .Append("COMBO ").Append(score.ComboTime01.ToString("0.00")).Append("  FARM LIMIT ")
                    .Append(score.IsFarmLimited ? "ON" : "OFF");
            }

            output.SetText(_builder);
        }
    }
}
