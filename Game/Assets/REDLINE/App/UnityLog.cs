using System;
using Redline.Contracts;
using UnityEngine;

namespace Redline.App
{
    public sealed class UnityLog : ILog
    {
        private const string Prefix = "[REDLINE] ";

        public void Info(string message) => Debug.Log(Prefix + message);

        public void Warning(string message) => Debug.LogWarning(Prefix + message);

        public void Error(string message, Exception exception = null) =>
            Debug.LogError(exception == null ? Prefix + message : Prefix + message + "\n" + exception);
    }
}
