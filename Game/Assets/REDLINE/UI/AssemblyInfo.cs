using System.Runtime.CompilerServices;

// Setup code assigns serialized references directly, so wiring mistakes fail at compile time.
[assembly: InternalsVisibleTo("Redline.Editor")]
[assembly: InternalsVisibleTo("Redline.Tests.PlayMode")]
