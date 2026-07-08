#nullable enable

using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

namespace Injector;

/// <summary>
/// Game-specific patches injected into Assembly-CSharp.dll.
/// Call site, offline mode, and AntiCheat URL.
/// </summary>
internal static class Patches
{
    /// <summary>
    /// Insert AlphaToolLoader.Init() call at the beginning of
    /// HearthstoneApplication.Awake() (or Start() as fallback).
    /// </summary>
    internal static void InjectCallSite(AssemblyDefinition target)
    {
        string[] typeNames = { "Hearthstone.HearthstoneApplication", "HearthstoneApplication" };

        TypeDefinition? appType = null;
        foreach (var tn in typeNames)
        {
            appType = target.MainModule.Types.FirstOrDefault(
                t => t.FullName == tn || t.Name == tn);
            if (appType != null) break;
        }

        if (appType == null)
        {
            Console.Error.WriteLine("  [warn] HearthstoneApplication not found");
            return;
        }

        var loaderType = target.MainModule.Types.First(t => t.Name == "AlphaToolLoader");
        var initMethod = loaderType.Methods.First(m => m.Name == "Init");

        // ── Awake: insert Init() at beginning ──────────────────────────────
        var awake = appType.Methods.FirstOrDefault(
            m => m.Name == "Awake" && !m.IsStatic && m.HasBody);
        if (awake != null)
        {
            var il = awake.Body.GetILProcessor();
            var first = awake.Body.Instructions[0];
            il.InsertBefore(first, il.Create(OpCodes.Call, initMethod));
            Console.WriteLine($"  [call-site] Awake() + AlphaToolLoader.Init()");
        }
        else
        {
            // Fallback to Start if no Awake
            var start = appType.Methods.FirstOrDefault(
                m => m.Name == "Start" && !m.IsStatic && m.HasBody);
            if (start != null)
            {
                var il = start.Body.GetILProcessor();
                var first = start.Body.Instructions[0];
                il.InsertBefore(first, il.Create(OpCodes.Call, initMethod));
                Console.WriteLine($"  [call-site] Start() + AlphaToolLoader.Init()");
            }
            else
            {
                Console.Error.WriteLine("  [warn] No Awake or Start in HearthstoneApplication");
            }
        }
    }

    /// <summary>
    /// In QueueStartupJobs, insert the offline check before
    /// "StartInitialBattleNetConnection" — the last QueueJob which is the login job.
    /// All service-init jobs above it (SceneMgr, W8Touch, BaseUI, etc.) keep running.
    /// </summary>
    internal static void InjectOfflineCheck(AssemblyDefinition target)
    {
        string[] typeNames = { "Hearthstone.HearthstoneApplication", "HearthstoneApplication" };

        TypeDefinition? appType = null;
        foreach (var tn in typeNames)
        {
            appType = target.MainModule.Types.FirstOrDefault(
                t => t.FullName == tn || t.Name == tn);
            if (appType != null) break;
        }

        if (appType == null)
        {
            Console.Error.WriteLine("  [warn] HearthstoneApplication not found — offline check skipped");
            return;
        }

        var qsj = appType.Methods.FirstOrDefault(
            m => m.Name == "QueueStartupJobs" && m.HasBody);
        if (qsj == null)
        {
            Console.Error.WriteLine("  [warn] QueueStartupJobs not found — offline check skipped");
            return;
        }

        // Find the ldstr "HearthstoneApplication.StartInitialBattleNetConnection"
        // which is the first argument to the login QueueJob call
        const string battleNetJobName = "HearthstoneApplication.StartInitialBattleNetConnection";
        Instruction? battleNetLdstr = null;
        foreach (var inst in qsj.Body.Instructions)
        {
            if (inst.OpCode == OpCodes.Ldstr && inst.Operand is string s
                && s == battleNetJobName)
            {
                battleNetLdstr = inst;
                break;
            }
        }

        if (battleNetLdstr == null)
        {
            Console.Error.WriteLine($"  [warn] '{battleNetJobName}' ldstr not found in QueueStartupJobs");
            return;
        }

        var loaderType = target.MainModule.Types.First(t => t.Name == "AlphaToolLoader");
        var offlineFlag = loaderType.Fields.First(f => f.Name == "s_offlineRequested");

        var il = qsj.Body.GetILProcessor();

        // Insert before the BattleNet connection QueueJob:
        //   if (AlphaToolLoader.s_offlineRequested) return;
        il.InsertBefore(battleNetLdstr, il.Create(OpCodes.Ldsfld, offlineFlag));
        il.InsertBefore(battleNetLdstr, il.Create(OpCodes.Brfalse, battleNetLdstr));
        il.InsertBefore(battleNetLdstr, il.Create(OpCodes.Ret));

        // Fixup branch sizes after modifying the method body
        qsj.Body.SimplifyMacros();
        qsj.Body.OptimizeMacros();

        Console.WriteLine($"  [offline] QueueStartupJobs — skip BattleNet if offline");
    }

    /// <summary>
    /// Replace the AntiCheat server hostname in string literals.
    /// </summary>
    internal static void PatchAntiCheatUrl(AssemblyDefinition target)
    {
        const string oldHost = "acsdk-hs.gameyw.netease.com";
        const string newHost = "acsdk.fbigame.com";

        var acType = target.MainModule.Types
            .FirstOrDefault(t => t.Name == "AntiCheatManager"
                || t.FullName.Contains("AntiCheatManager"));
        if (acType == null)
            throw new Exception("AntiCheatManager type not found — version may have renamed it");

        int patched = 0;
        foreach (var method in acType.Methods)
        {
            if (!method.HasBody) continue;
            foreach (var inst in method.Body.Instructions)
            {
                if (inst.OpCode == OpCodes.Ldstr && inst.Operand is string s)
                {
                    if (s.Contains(oldHost))
                    {
                        inst.Operand = s.Replace(oldHost, newHost);
                        patched++;
                    }
                    else if (s.Contains(newHost))
                        patched = -1;
                }
            }
        }

        if (patched > 0)
            Console.WriteLine($"  [patch] AntiCheat URL ({patched} occurrences)");
        else if (patched == -1)
            Console.WriteLine($"  [skip] AntiCheat URL already patched");
        else
            throw new Exception($"AntiCheat URL '{oldHost}' not found — version may have changed it");
    }
}
