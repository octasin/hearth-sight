#nullable enable

using System;
using System.Collections.Generic;
using System.IO;
using System.Threading;
using Mono.Cecil;

namespace Injector;

class Program
{
    internal static bool Verbose = false;

    internal static void Log(string msg)
    {
        if (Verbose) Console.WriteLine($"  [log] {msg}");
    }

    static int Main(string[] args)
    {
        var positional = new List<string>();
        bool dumpRefs = false;
        foreach (var a in args)
        {
            if (a == "--verbose" || a == "-v")
                Verbose = true;
            else if (a == "--dump-refs")
                dumpRefs = true;
            else
                positional.Add(a);
        }

        if (dumpRefs && positional.Count >= 1)
        {
            RuntimeFixer.DumpRefs(positional[0]);
            return 0;
        }

        if (positional.Count < 1)
        {
            Console.Error.WriteLine("Usage: injector <target.dll> [output.dll] [--verbose]");
            Console.Error.WriteLine("  target.dll  — game's Assembly-CSharp.dll");
            Console.Error.WriteLine("  output.dll  — where to write patched result (default: in-place)");
            Console.Error.WriteLine("  --dump-refs <dll> — check assembly references and netstandard types");
            return 1;
        }

        string targetPath = positional[0];
        string outputPath = positional.Count >= 2 ? positional[1] : targetPath;

        try
        {
            Patch(targetPath, outputPath);
            Console.WriteLine("SUCCESS: Patched assembly written to " + outputPath);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"FAILED: {ex}");
            return 1;
        }
    }

    static void Patch(string targetPath, string outputPath)
    {
        string? managedDir = Path.GetDirectoryName(targetPath);

        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(managedDir!);

        // Process AlphaToolRuntime.dll: scrub netstandard refs so game Mono can load it
        // targetPath = <game>/Hearthstone_Data/Managed/Assembly-CSharp.dll
        // AlphaToolRuntime.dll is at <game>/AlphaToolRuntime.dll
        string gameRoot = Path.GetDirectoryName(
            Path.GetDirectoryName(
                Path.GetDirectoryName(targetPath)!))!; // Managed/ → Hearthstone_Data/ → game root
        string runtimeDllPath = Path.Combine(gameRoot, "AlphaToolRuntime.dll");

        if (File.Exists(runtimeDllPath))
        {
            Console.WriteLine($"[0/3] Fixing AlphaToolRuntime.dll references...");
            RuntimeFixer.FixRuntimeDll(runtimeDllPath, managedDir!);
        }

        Console.WriteLine($"[1/3] Loading target assembly...");
        using var target = AssemblyDefinition.ReadAssembly(targetPath,
            new ReaderParameters { AssemblyResolver = resolver, ReadWrite = true });

        Console.WriteLine($"[2/3] Injecting AlphaToolLoader and patching...");
        Bootstrap.InjectAlphaToolLoader(target);
        Patches.InjectCallSite(target);
        Patches.InjectOfflineCheck(target);
        Patches.PatchAntiCheatUrl(target);

        Console.WriteLine($"[3/3] Writing output...");
        WriteOutput(target, targetPath, outputPath);
    }

    static void WriteOutput(AssemblyDefinition target, string targetPath, string outputPath)
    {
        if (string.Equals(outputPath, targetPath, StringComparison.OrdinalIgnoreCase))
        {
            string tmp = outputPath + ".tmp";
            target.Write(tmp, new WriterParameters { WriteSymbols = false });
            target.Dispose();

            const int maxAttempts = 5;
            for (int attempt = 0; attempt < maxAttempts; attempt++)
            {
                try
                {
                    File.Delete(outputPath);
                    File.Move(tmp, outputPath);
                    break;
                }
                catch (IOException) when (attempt < maxAttempts - 1)
                {
                    int delay = 100 * (1 << attempt);
                    Log($"File locked, retrying in {delay}ms (attempt {attempt + 1}/{maxAttempts})...");
                    GC.Collect();
                    GC.WaitForPendingFinalizers();
                    Thread.Sleep(delay);
                }
            }
        }
        else
        {
            target.Write(outputPath, new WriterParameters { WriteSymbols = false });
        }
    }
}
