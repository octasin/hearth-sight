#nullable enable

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using Mono.Cecil;

namespace Injector;

class Program
{
    internal static bool Verbose = false;
    internal static bool DryRun = false;

    internal static void Log(string msg)
    {
        if (Verbose) Console.WriteLine($"  [log] {msg}");
    }

    internal static void Warn(string msg)
    {
        Console.Error.WriteLine($"  [warn] {msg}");
    }

    static int Main(string[] args)
    {
        var positional = new List<string>();
        bool dumpRefs = false;
        bool verify = false;
        foreach (var a in args)
        {
            if (a == "--verbose" || a == "-v")
                Verbose = true;
            else if (a == "--dump-refs")
                dumpRefs = true;
            else if (a == "--dry-run" || a == "--check")
                DryRun = true;
            else if (a == "--verify")
                verify = true;
            else
                positional.Add(a);
        }

        if (dumpRefs && positional.Count >= 1)
        {
            RuntimeFixer.DumpRefs(positional[0]);
            return 0;
        }

        if (verify && positional.Count >= 1)
        {
            return VerifyDll(positional[0]) ? 0 : 1;
        }

        if (positional.Count < 1)
        {
            Console.Error.WriteLine("Usage: injector <target.dll> [output.dll] [--verbose] [--dry-run] [--verify]");
            Console.Error.WriteLine("  target.dll  — game's Assembly-CSharp.dll");
            Console.Error.WriteLine("  output.dll  — where to write patched result (default: in-place)");
            Console.Error.WriteLine("  --dry-run    — validate all injection targets without writing");
            Console.Error.WriteLine("  --verify     — check if DLL was already injected");
            Console.Error.WriteLine("  --dump-refs <dll> — check assembly references and netstandard types");
            return 1;
        }

        string targetPath = positional[0];
        string outputPath = positional.Count >= 2 ? positional[1] : targetPath;

        if (!File.Exists(targetPath))
        {
            Console.Error.WriteLine($"FAILED: target DLL not found: {targetPath}");
            return 1;
        }

        try
        {
            Patch(targetPath, outputPath);
            if (DryRun)
                Console.WriteLine("CHECK PASSED: All injection targets found.");
            else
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
        if (managedDir == null)
            throw new ArgumentException($"Cannot determine managed directory from path: {targetPath}");

        // Derive game root: <game>/Hearthstone_Data/Managed/Assembly-CSharp.dll
        string? dataDir = Path.GetDirectoryName(managedDir);
        if (dataDir == null)
            throw new ArgumentException(
                $"Path too short — expected .../Hearthstone_Data/Managed/Assembly-CSharp.dll: {targetPath}");
        string? gameRoot = Path.GetDirectoryName(dataDir);
        if (gameRoot == null)
            throw new ArgumentException(
                $"Path too short — expected .../Hearthstone_Data/Managed/Assembly-CSharp.dll: {targetPath}");

        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(managedDir);

        // AlphaToolRuntime.dll sits at <gameRoot>/AlphaToolRuntime.dll
        string runtimeDllPath = Path.Combine(gameRoot, GameConstants.RuntimeDllName);

        if (File.Exists(runtimeDllPath))
        {
            Console.WriteLine($"[0/3] Fixing AlphaToolRuntime.dll references...");
            if (!DryRun)
                RuntimeFixer.FixRuntimeDll(runtimeDllPath, managedDir);
            else
                Console.WriteLine($"  [dry-run] Would fix {runtimeDllPath}");
        }

        Console.WriteLine($"[1/3] Loading target assembly...");
        var target = AssemblyDefinition.ReadAssembly(targetPath,
            new ReaderParameters { AssemblyResolver = resolver, ReadWrite = !DryRun });

        Console.WriteLine($"[2/3] Injecting AlphaToolLoader and patching...");
        try
        {
            Bootstrap.InjectAlphaToolLoader(target);
            Patches.InjectCallSite(target);
            Patches.InjectOfflineCheck(target);
            Patches.PatchAntiCheatUrl(target);

            if (DryRun)
            {
                Console.WriteLine($"[3/3] DRY-RUN: skipping write.");
                return;
            }

            Console.WriteLine($"[3/3] Writing output...");
            WriteOutput(target, targetPath, outputPath);
        }
        finally
        {
            target.Dispose();
        }
    }

    /// <summary>
    /// Atomically replace outputPath with the patched assembly.
    /// Uses File.Replace (NTFS atomic metadata transaction) so the target
    /// is never in a "file absent" state.  Creates outputPath.bak as backup.
    /// </summary>
    static void WriteOutput(AssemblyDefinition target, string targetPath, string outputPath)
    {
        if (string.Equals(outputPath, targetPath, StringComparison.OrdinalIgnoreCase))
        {
            string tmp = outputPath + ".tmp";
            string bak = outputPath + ".bak";
            target.Write(tmp, new WriterParameters { WriteSymbols = false });
            // Release Cecil file handles before the rename
            target.Dispose();

            const int maxAttempts = 5;
            for (int attempt = 0; attempt < maxAttempts; attempt++)
            {
                try
                {
                    File.Replace(tmp, outputPath, bak);
                    Log($"Backup saved to {bak}");
                    return;
                }
                catch (IOException) when (attempt < maxAttempts - 1)
                {
                    int delay = 100 * (1 << attempt);
                    Log($"File locked, retrying in {delay}ms (attempt {attempt + 1}/{maxAttempts})...");
                    GC.Collect();
                    GC.WaitForPendingFinalizers();
                    Thread.Sleep(delay);
                }
                catch (NotSupportedException)
                {
                    // FAT32/exFAT/network share — File.Replace not available, fall back to copy
                    Log($"File.Replace not supported on this volume, falling back to copy");
                    File.Copy(tmp, outputPath, overwrite: true);
                    File.Delete(tmp);
                    return;
                }
            }
        }
        else
        {
            target.Write(outputPath, new WriterParameters { WriteSymbols = false });
            target.Dispose();
        }
    }

    /// <summary>
    /// Verify a DLL has been injected: AlphaToolLoader type exists, Init() is called from Awake().
    /// Returns true if all checks pass.
    /// </summary>
    static bool VerifyDll(string dllPath)
    {
        if (!File.Exists(dllPath))
        {
            Console.Error.WriteLine($"FAILED: DLL not found: {dllPath}");
            return false;
        }

        string? dir = Path.GetDirectoryName(dllPath);
        using var resolver = new DefaultAssemblyResolver();
        if (dir != null) resolver.AddSearchDirectory(dir);

        AssemblyDefinition asm;
        try
        {
            asm = AssemblyDefinition.ReadAssembly(dllPath,
                new ReaderParameters { AssemblyResolver = resolver });
        }
        catch (BadImageFormatException)
        {
            Console.Error.WriteLine($"FAILED: Not a valid .NET assembly: {dllPath}");
            return false;
        }

        bool allOk = true;

        // Check 1: AlphaToolLoader type exists
        var loaderType = asm.MainModule.Types.FirstOrDefault(
            t => t.Name == GameConstants.AlphaToolLoader);
        if (loaderType == null)
        {
            Console.Error.WriteLine("  FAILED: AlphaToolLoader type not found");
            allOk = false;
        }
        else
        {
            var initMethod = loaderType.Methods.FirstOrDefault(
                m => m.Name == GameConstants.Init);
            if (initMethod == null)
            {
                Console.Error.WriteLine("  FAILED: AlphaToolLoader.Init() not found");
                allOk = false;
            }
            else
                Console.WriteLine($"  [ok] AlphaToolLoader.Init() present");

            bool hasLoaded = loaderType.Fields.Any(f => f.Name == GameConstants.LoadedFlag);
            bool hasOffline = loaderType.Fields.Any(f => f.Name == GameConstants.OfflineFlag);
            Console.WriteLine($"  [ok] Fields: s_loaded={(hasLoaded ? "yes" : "NO")}, s_offlineRequested={(hasOffline ? "yes" : "NO")}");
        }

        // Check 2: HearthstoneApplication.Awake() calls Init()
        var appType = asm.MainModule.Types.FirstOrDefault(
            t => t.Name == GameConstants.HearthstoneApplication
                || t.FullName == GameConstants.HearthstoneApplicationFull);
        if (appType != null)
        {
            var awake = appType.Methods.FirstOrDefault(
                m => m.Name == GameConstants.Awake && !m.IsStatic && m.HasBody);
            if (awake != null)
            {
                bool hasCall = false;
                int checkCount = Math.Min(3, awake.Body.Instructions.Count);
                for (int i = 0; i < checkCount; i++)
                {
                    if (awake.Body.Instructions[i].OpCode == Mono.Cecil.Cil.OpCodes.Call
                        && awake.Body.Instructions[i].Operand is MethodReference mr
                        && mr.Name == GameConstants.Init
                        && mr.DeclaringType.Name == GameConstants.AlphaToolLoader)
                    {
                        hasCall = true;
                        break;
                    }
                }
                Console.WriteLine($"  [ok] Awake() calls Init(): {(hasCall ? "yes" : "NO")}");
                if (!hasCall) allOk = false;
            }
            else
                Console.WriteLine("  [warn] Awake() not found in HearthstoneApplication");
        }
        else
            Console.WriteLine("  [warn] HearthstoneApplication type not found");

        if (allOk)
            Console.WriteLine("VERIFY PASSED: Injection confirmed.");
        else
            Console.Error.WriteLine("VERIFY FAILED: Some checks did not pass.");

        return allOk;
    }
}
