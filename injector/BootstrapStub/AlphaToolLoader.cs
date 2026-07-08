using UnityEngine;

public static class AlphaToolLoader
{
    private static bool s_loaded;

    public static void Init()
    {
        if (s_loaded) return;
        s_loaded = true;

        Debug.Log("[AlphaTool] Bootstrap loaded successfully");
    }
}
