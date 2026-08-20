#nullable enable

using System;
using System.Collections.Generic;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

namespace Injector;

/// <summary>
/// Game-specific patches injected into Assembly-CSharp.dll.
/// Call site, offline mode, AntiCheat URL, and speed toggle.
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

    /// <summary>
    /// Inject F2 speed toggle into BaseUI.HandleKeyboardInput.
    /// Adds a static speedIndex field and F2 key-up handler that cycles
    /// through speed multipliers: 1x → 2x → 4x → 8x → 1x.
    /// </summary>
    internal static void InjectSpeedToggle(AssemblyDefinition target)
    {
        var module = target.MainModule;

        var baseUIType = module.Types.FirstOrDefault(t => t.Name == "BaseUI");
        if (baseUIType == null)
        {
            Console.Error.WriteLine("  [warn] BaseUI not found — speed toggle skipped");
            return;
        }

        // Idempotency
        if (baseUIType.Fields.Any(f => f.Name == "speedIndex"))
        {
            Console.WriteLine("  [speed-toggle] Already injected");
            return;
        }

        var speedIndexField = new FieldDefinition("speedIndex",
            Mono.Cecil.FieldAttributes.Private | Mono.Cecil.FieldAttributes.Static,
            module.TypeSystem.Int32);
        baseUIType.Fields.Add(speedIndexField);

        var hki = baseUIType.Methods.FirstOrDefault(
            m => m.Name == "HandleKeyboardInput" && !m.IsStatic && m.HasBody);
        if (hki == null)
        {
            Console.Error.WriteLine("  [warn] BaseUI.HandleKeyboardInput not found — speed toggle skipped");
            return;
        }

        // ── Resolve all methods ──────────────────────────────────────────

        var getKeyUp = CecilHelper.ResolveMethod(module, "InputCollection", "GetKeyUp",
            new[] { "UnityEngine.KeyCode" });

        var tsmType = FindTypeAnyNamespace(module, "TimeScaleMgr");
        if (tsmType == null)
        {
            Console.Error.WriteLine("  [warn] TimeScaleMgr not found — speed toggle skipped");
            return;
        }
        var tsmImported = module.ImportReference(tsmType);
        var tsmGet = ResolveStatic(module, tsmType, tsmImported, "Get");
        var tsmPop = ResolveInstance(module, tsmType, tsmImported, "PopTemporarySpeedIncrease");
        var tsmPush = ResolveInstance(module, tsmType, tsmImported, "PushTemporarySpeedIncrease",
            "System.Single");

        var uiStatusType = CecilHelper.ResolveType(module, "UIStatus")
            ?? FindTypeAnyNamespace(module, "UIStatus");
        if (uiStatusType == null)
        {
            Console.Error.WriteLine("  [warn] UIStatus not found — speed toggle skipped");
            return;
        }
        var uiStatusImported = module.ImportReference(uiStatusType);
        var uiStatusGet = ResolveStatic(module, uiStatusType, uiStatusImported, "Get");
        var uiStatusAddInfo = ResolveInstance(module, uiStatusType, uiStatusImported, "AddInfo",
            "System.String", "System.Single");

        var stringFormat = CecilHelper.ResolveMethod(module, "System.String", "Format",
            new[] { "System.String", "System.Object" });

        var timeType = CecilHelper.ResolveType(module, "UnityEngine.Time")
            ?? throw new Exception("UnityEngine.Time type not found");
        var timeImported = module.ImportReference(timeType);
        var timeScaleProp = timeType.Properties.First(p => p.Name == "timeScale");
        if (timeScaleProp == null)
            throw new Exception("UnityEngine.Time.timeScale property not found");
        var timeGetTimeScale = module.ImportReference(timeScaleProp.GetMethod);

        // ── Local variables ──────────────────────────────────────────────

        var floatArrType = module.TypeSystem.Single.MakeArrayType();
        var speedLevelsVar = new VariableDefinition(floatArrType);
        hki.Body.Variables.Add(speedLevelsVar);
        var nextIndexVar = new VariableDefinition(module.TypeSystem.Int32);
        hki.Body.Variables.Add(nextIndexVar);

        // ── Emit IL ──────────────────────────────────────────────────────

        var il = hki.Body.GetILProcessor();
        var insertBefore = hki.Body.Instructions[0];

        var end = Instruction.Create(OpCodes.Nop);

        // if (!InputCollection.GetKeyUp(KeyCode.F2)) goto end;
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4, 282));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, getKeyUp));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Brfalse, end));

        // float[] speedLevels = { 1f, 2f, 4f, 8f };
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4, 4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Newarr, module.TypeSystem.Single));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Dup));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4_0));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_R4, 1.0f));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stelem_R4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Dup));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4_1));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_R4, 2.0f));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stelem_R4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Dup));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4_2));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_R4, 4.0f));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stelem_R4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Dup));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4_3));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_R4, 8.0f));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stelem_R4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stloc, speedLevelsVar));

        // int nextIndex = (speedIndex + 1) % speedLevels.Length;
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldsfld, speedIndexField));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_I4_1));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Add));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, speedLevelsVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldlen));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Rem));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stloc, nextIndexVar));

        // TimeScaleMgr.Get().PopTemporarySpeedIncrease();
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, tsmGet));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, tsmPop));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Pop)); // Pop() returns float, discard it

        // if (nextIndex == 0) goto skip_push;
        var skipPush = Instruction.Create(OpCodes.Nop);
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, nextIndexVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Brfalse, skipPush));

        // TimeScaleMgr.Get().PushTemporarySpeedIncrease(speedLevels[nextIndex]);
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, tsmGet));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, speedLevelsVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, nextIndexVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldelem_R4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, tsmPush));

        // skip_push:
        il.InsertBefore(insertBefore, skipPush);

        // UIStatus.Get().AddInfo(string.Format("当前游戏速度 x{0}", (int)speedLevels[nextIndex]), 5f * Time.timeScale);
        // Push this first, then args — call instance method needs stack: [this, arg1, arg2]
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, uiStatusGet));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldstr, "当前游戏速度 x{0}"));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, speedLevelsVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, nextIndexVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldelem_R4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Conv_I4));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Box, module.TypeSystem.Int32));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, stringFormat));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldc_R4, 5.0f));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, timeGetTimeScale));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Mul));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Call, uiStatusAddInfo));

        // speedIndex = nextIndex;
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Ldloc, nextIndexVar));
        il.InsertBefore(insertBefore, Instruction.Create(OpCodes.Stsfld, speedIndexField));

        // end:
        il.InsertBefore(insertBefore, end);

        hki.Body.MaxStackSize = Math.Max(hki.Body.MaxStackSize, 8);
        hki.Body.SimplifyMacros();
        hki.Body.OptimizeMacros();

        Console.WriteLine("  [speed-toggle] BaseUI.HandleKeyboardInput + F2 speed toggle");
    }

    // ── Private helpers for method resolution ────────────────────────────

    /// <summary>Find a type by short name across target + all referenced assemblies.</summary>
    private static TypeDefinition? FindTypeAnyNamespace(ModuleDefinition module, string shortName)
    {
        foreach (var t in module.Types)
            if (t.Name == shortName) return t;
        foreach (var asmRef in module.AssemblyReferences)
        {
            try
            {
                var asm = module.AssemblyResolver.Resolve(asmRef);
                foreach (var t in asm.MainModule.Types)
                    if (t.Name == shortName) return t;
            }
            catch { }
        }
        return null;
    }

    /// <summary>Resolve a static method with 0 params.</summary>
    private static MethodReference ResolveStatic(ModuleDefinition module,
        TypeDefinition type, TypeReference importedType, string name)
    {
        var m = FindMethodDef(type, name, isStatic: true, Array.Empty<string>());
        return BuildMethodRef(module, m, importedType);
    }

    /// <summary>Resolve an instance method with given param type names.</summary>
    private static MethodReference ResolveInstance(ModuleDefinition module,
        TypeDefinition type, TypeReference importedType, string name,
        params string[] paramTypeNames)
    {
        var m = FindMethodDef(type, name, isStatic: false, paramTypeNames);
        return BuildMethodRef(module, m, importedType);
    }

    private static MethodDefinition FindMethodDef(TypeDefinition type, string name,
        bool isStatic, string[] paramTypeNames)
    {
        foreach (var m in type.Methods)
        {
            if (m.Name != name || m.IsStatic != isStatic) continue;
            if (m.Parameters.Count != paramTypeNames.Length) continue;
            bool match = true;
            for (int i = 0; i < paramTypeNames.Length; i++)
            {
                if (m.Parameters[i].ParameterType.FullName != paramTypeNames[i])
                    { match = false; break; }
            }
            if (match) return m;
        }
        var sig = $"{type.FullName}.{name}({string.Join(", ", paramTypeNames)})";
        throw new Exception($"Method not found: {sig} (static={isStatic})");
    }

    private static MethodReference BuildMethodRef(ModuleDefinition module,
        MethodDefinition m, TypeReference declaringType)
    {
        // Methods in the target module can be referenced directly;
        // constructing a MethodReference + ImportReference creates a MemberRef
        // token that Mono's verifier rejects for same-assembly instance methods.
        if (m.Module == module)
            return m;

        var mr = new MethodReference(m.Name,
            module.ImportReference(m.ReturnType), declaringType)
        {
            HasThis = m.HasThis,
            ExplicitThis = m.ExplicitThis,
            CallingConvention = m.CallingConvention,
        };
        foreach (var p in m.Parameters)
            mr.Parameters.Add(new ParameterDefinition(module.ImportReference(p.ParameterType)));
        return module.ImportReference(mr);
    }
}