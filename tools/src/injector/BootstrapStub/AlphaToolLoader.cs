// C# 参考存根 —— 与 Bootstrap.cs 生成的 IL 等价。
// 此文件不编译，仅供阅读理解注入结构。修改注入逻辑时请同步更新此存根。

using System;
using System.IO;
using System.Reflection;
using UnityEngine;

public static class AlphaToolLoader
{
    private static bool s_loaded;
    internal static bool s_offlineRequested;

    public static void Init()
    {
        // Guard: already loaded
        if (s_loaded) return;

        // Guard: only activate with -offline command-line switch
        if (Array.IndexOf(Environment.GetCommandLineArgs(), "-offline") < 0) return;

        s_loaded = true;
        s_offlineRequested = true;

        try
        {
            var dir = Path.GetDirectoryName(Application.dataPath);
            var dllPath = Path.Combine(dir, "AlphaToolRuntime.dll");
            var bytes = File.ReadAllBytes(dllPath);
            var asm = Assembly.Load(bytes, null);
            var type = asm.GetType("AlphaTool");
            var go = new GameObject("AlphaToolObj");
            go.AddComponent(type);
            // Unity calls AlphaTool.Awake() → Start() lifecycle
        }
        catch (Exception ex)
        {
            Debug.Log("[AlphaTool] Load failed");
            Debug.Log(ex);
        }
    }
}
