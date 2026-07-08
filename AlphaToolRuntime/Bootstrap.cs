using UnityEngine;

namespace AlphaToolRuntime
{
    public static class Bootstrap
    {
        private static bool s_initialized;

        public static void Initialize()
        {
            if (s_initialized) return;
            s_initialized = true;

            Debug.Log("[AlphaToolRuntime] Bootstrap initializing...");

            // Create AlphaTool singleton (triggers Awake -> Start lifecycle)
            AlphaTool.Get();

            // TODO: Apply Harmony patches for offline mode here

            Debug.Log("[AlphaToolRuntime] Bootstrap complete");
        }
    }
}
