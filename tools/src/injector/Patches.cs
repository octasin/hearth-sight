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
    /// <summary>Find HearthstoneApplication type, trying both full and short names.</summary>
    private static TypeDefinition FindHearthstoneApplication(AssemblyDefinition target)
    {
        string[] candidates = { GameConstants.HearthstoneApplicationFull, GameConstants.HearthstoneApplication };
        foreach (var tn in candidates)
        {
            var t = target.MainModule.Types.FirstOrDefault(
                tt => tt.FullName == tn || tt.Name == tn);
            if (t != null) return t;
        }
        throw new Exception("HearthstoneApplication type not found — version may have renamed it");
    }

    /// <summary>
    /// Insert AlphaToolLoader.Init() call at the beginning of
    /// HearthstoneApplication.Awake() (or Start() as fallback).
    /// </summary>
    internal static void InjectCallSite(AssemblyDefinition target)
    {
        var appType = FindHearthstoneApplication(target);

        var loaderType = target.MainModule.Types.First(t => t.Name == GameConstants.AlphaToolLoader);
        var initMethod = loaderType.Methods.First(m => m.Name == GameConstants.Init);

        // ── Awake: insert Init() at beginning ──────────────────────────────
        var awake = appType.Methods.FirstOrDefault(
            m => m.Name == GameConstants.Awake && !m.IsStatic && m.HasBody);
        if (awake != null && awake.Body.Instructions.Count > 0)
        {
            // Idempotency: skip if Init() call already present
            var first = awake.Body.Instructions[0];
            if (first.OpCode == OpCodes.Call && first.Operand is MethodReference mr
                && mr.Name == GameConstants.Init && mr.DeclaringType.Name == GameConstants.AlphaToolLoader)
            {
                Console.WriteLine($"  [call-site] Already injected");
                return;
            }

            var il = awake.Body.GetILProcessor();
            il.InsertBefore(first, il.Create(OpCodes.Call, initMethod));
            Console.WriteLine($"  [call-site] Awake() + AlphaToolLoader.Init()");
        }
        else
        {
            // Fallback to Start if no Awake
            var start = appType.Methods.FirstOrDefault(
                m => m.Name == GameConstants.Start && !m.IsStatic && m.HasBody);
            if (start != null && start.Body.Instructions.Count > 0)
            {
                var il = start.Body.GetILProcessor();
                var first = start.Body.Instructions[0];
                il.InsertBefore(first, il.Create(OpCodes.Call, initMethod));
                Console.WriteLine($"  [call-site] Start() + AlphaToolLoader.Init()");
            }
            else
            {
                throw new Exception("HearthstoneApplication has neither Awake() nor Start() with a method body — cannot inject call site");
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
        var appType = FindHearthstoneApplication(target);

        var qsj = appType.Methods.FirstOrDefault(
            m => m.Name == GameConstants.QueueStartupJobs && m.HasBody);
        if (qsj == null)
        {
            Console.Error.WriteLine("  [warn] QueueStartupJobs not found — offline check skipped");
            return;
        }

        // Find the ldstr marking the BattleNet login job
        Instruction? battleNetLdstr = null;
        foreach (var inst in qsj.Body.Instructions)
        {
            if (inst.OpCode == OpCodes.Ldstr && inst.Operand is string s
                && s == GameConstants.BattleNetJobName)
            {
                battleNetLdstr = inst;
                break;
            }
        }

        if (battleNetLdstr == null)
        {
            Console.Error.WriteLine($"  [warn] '{GameConstants.BattleNetJobName}' ldstr not found in QueueStartupJobs");
            return;
        }

        // Idempotency: check if guard already exists
        // Match both long (Brfalse) and short (Brfalse_S) forms that Cecil may optimize to
        var prev = battleNetLdstr.Previous;
        if (prev != null && prev.OpCode == OpCodes.Ret
            && prev.Previous != null
            && (prev.Previous.OpCode == OpCodes.Brfalse || prev.Previous.OpCode == OpCodes.Brfalse_S)
            && prev.Previous.Previous != null && prev.Previous.Previous.OpCode == OpCodes.Ldsfld
            && prev.Previous.Previous.Operand is FieldReference fr
            && fr.Name == GameConstants.OfflineFlag)
        {
            Console.WriteLine($"  [offline] Already injected");
            return;
        }

        var loaderType = target.MainModule.Types.First(t => t.Name == GameConstants.AlphaToolLoader);
        var offlineFlag = loaderType.Fields.First(f => f.Name == GameConstants.OfflineFlag);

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
        var acType = target.MainModule.Types
            .FirstOrDefault(t => t.Name == GameConstants.AntiCheatManager
                || t.FullName.Contains(GameConstants.AntiCheatManager));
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
                    if (s.Contains(GameConstants.OldAntiCheatHost))
                    {
                        inst.Operand = s.Replace(GameConstants.OldAntiCheatHost, GameConstants.NewAntiCheatHost);
                        patched++;
                    }
                    else if (s.Contains(GameConstants.NewAntiCheatHost))
                        patched = -1;
                }
            }
        }

        if (patched > 0)
            Console.WriteLine($"  [patch] AntiCheat URL ({patched} occurrences)");
        else if (patched == -1)
            Console.WriteLine($"  [skip] AntiCheat URL already patched");
        else
            throw new Exception($"AntiCheat URL '{GameConstants.OldAntiCheatHost}' not found — version may have changed it");
    }
}
