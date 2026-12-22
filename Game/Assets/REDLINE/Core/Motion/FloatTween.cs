namespace Redline.Core.Motion
{
    /// <summary>Allocation-free scalar animation. Retargeting always continues from the current value.</summary>
    public struct FloatTween
    {
        private float _from;
        private float _to;
        private float _duration;
        private float _elapsed;
        private Ease _ease;

        public FloatTween(float value)
        {
            _from = value;
            _to = value;
            _duration = 0f;
            _elapsed = 0f;
            _ease = Ease.Linear;
            Value = value;
            IsRunning = false;
        }

        public float Value { get; private set; }
        public float Target => _to;
        public bool IsRunning { get; private set; }

        public void To(float target, float duration, Ease ease)
        {
            _from = Value;
            _to = target;
            _duration = duration;
            _elapsed = 0f;
            _ease = ease;
            IsRunning = duration > 0f && _from != target;
            if (!IsRunning)
            {
                Value = target;
            }
        }

        public void Snap(float value) => To(value, 0f, Ease.Linear);

        public float Tick(float deltaTime)
        {
            if (!IsRunning)
            {
                return Value;
            }

            _elapsed += deltaTime;
            if (_elapsed >= _duration)
            {
                Value = _to;
                IsRunning = false;
            }
            else
            {
                Value = MathUtil.Lerp(_from, _to, Easing.Evaluate(_ease, _elapsed / _duration));
            }

            return Value;
        }
    }
}
