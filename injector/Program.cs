#nullable enable

using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Threading;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

namespace Injector;

class Program
{
    static bool Verbose = false;

    static void Log(string msg)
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
            DumpRefs(positional[0]);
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
            FixRuntimeDll(runtimeDllPath, managedDir!);
        }

        Console.WriteLine($"[1/3] Loading target assembly...");
        using var target = AssemblyDefinition.ReadAssembly(targetPath,
            new ReaderParameters { AssemblyResolver = resolver, ReadWrite = true });

        Console.WriteLine($"[2/3] Injecting AlphaToolLoader and patching...");
        InjectAlphaToolLoader(target);
        InjectCallSite(target);
        InjectOfflineCheck(target);
        PatchAntiCheatUrl(target);

        Console.WriteLine($"[3/3] Writing output...");
        WriteOutput(target, targetPath, outputPath);
    }

    // ── Bootstrap injection (direct IL generation, no external DLL dependency) ───

    static void InjectAlphaToolLoader(AssemblyDefinition target)
    {
        var module = target.MainModule;

        // Build the type: public static class AlphaToolLoader { ... }
        var loaderType = new TypeDefinition("", "AlphaToolLoader",
            Mono.Cecil.TypeAttributes.Public | Mono.Cecil.TypeAttributes.Abstract |
            Mono.Cecil.TypeAttributes.Sealed | Mono.Cecil.TypeAttributes.BeforeFieldInit,
            module.TypeSystem.Object);
        module.Types.Add(loaderType);

        // Field: private static bool s_loaded
        var loadedField = new FieldDefinition("s_loaded",
            Mono.Cecil.FieldAttributes.Private | Mono.Cecil.FieldAttributes.Static,
            module.TypeSystem.Boolean);
        loaderType.Fields.Add(loadedField);

        // Field: internal static bool s_offlineRequested (checked by QueueStartupJobs)
        var offlineFlag = new FieldDefinition("s_offlineRequested",
            Mono.Cecil.FieldAttributes.Public | Mono.Cecil.FieldAttributes.Static,
            module.TypeSystem.Boolean);
        loaderType.Fields.Add(offlineFlag);

        // Method: public static void Init()
        var initMethod = new MethodDefinition("Init",
            Mono.Cecil.MethodAttributes.Public | Mono.Cecil.MethodAttributes.Static |
            Mono.Cecil.MethodAttributes.HideBySig,
            module.TypeSystem.Void);
        loaderType.Methods.Add(initMethod);

        var il = initMethod.Body.GetILProcessor();

        // --- Import helpers ---
        var debugLogMethod = ResolveMethod(module, "UnityEngine.Debug", "Log",
            new[] { "System.Object" });
        var readAllBytes = ResolveMethod(module, "System.IO.File", "ReadAllBytes",
            new[] { "System.String" });
        // Assembly.Load(byte[], byte[]): game's mscorlib doesn't have Load(byte[])
        var asmLoad = _resolveAssemblyLoad(module); // returns Load(byte[], byte[])
        var asmGetType = ResolveMethod(module, "System.Reflection.Assembly", "GetType",
            new[] { "System.String" });
        var goCtor = ResolveMethod(module, "UnityEngine.GameObject", ".ctor",
            new[] { "System.String" });
        var addComponentMethod = ResolveMethod(module, "UnityEngine.GameObject",
            "AddComponent", new[] { "System.Type" });
        var appDataType = module.ImportReference(
            ResolveType(module, "UnityEngine.Application"));
        var dataPathProp = module.ImportReference(
            ResolveType(module, "UnityEngine.Application")!
                .Properties.First(p => p.Name == "dataPath").GetMethod);
        var pathCombine = ResolveMethod(module, "System.IO.Path", "Combine",
            new[] { "System.String", "System.String" });
        var stringConcat = ResolveMethod(module, "System.String", "Concat",
            new[] { "System.String", "System.String" });

        // --- Local variables ---
        var exVar = new VariableDefinition(module.ImportReference(
            ResolveType(module, "System.Exception")));
        initMethod.Body.Variables.Add(exVar);
        var pathVar = new VariableDefinition(module.TypeSystem.String);
        initMethod.Body.Variables.Add(pathVar);
        var byteType = ResolveType(module, "System.Byte");
        var bytesVar = new VariableDefinition(
            new ArrayType(module.ImportReference(byteType!)));
        initMethod.Body.Variables.Add(bytesVar);
        var asmVar = new VariableDefinition(module.ImportReference(
            ResolveType(module, "System.Reflection.Assembly")));
        initMethod.Body.Variables.Add(asmVar);
        var typeVar = new VariableDefinition(module.ImportReference(
            ResolveType(module, "System.Type")));
        initMethod.Body.Variables.Add(typeVar);
        var goVar = new VariableDefinition(module.ImportReference(
            ResolveType(module, "UnityEngine.GameObject")));
        initMethod.Body.Variables.Add(goVar);

        // --- IL: guard + try-catch wrapper ---
        // if (s_loaded) return;
        il.Emit(OpCodes.Ldsfld, loadedField);
        var retInst = il.Create(OpCodes.Ret);
        il.Emit(OpCodes.Brtrue, retInst);

        // if (!Environment.CommandLine.Contains("-offline")) return;
        var getCmdArgs = ResolveMethod(module, "System.Environment", "GetCommandLineArgs",
            System.Array.Empty<string>());
        var arrayIndexOf = _resolveArrayIndexOfObject(module);
        il.Emit(OpCodes.Call, getCmdArgs);   // string[] on stack
        il.Emit(OpCodes.Ldstr, "-offline");  // string on stack
        il.Emit(OpCodes.Call, arrayIndexOf); // int on stack
        il.Emit(OpCodes.Ldc_I4_0);
        il.Emit(OpCodes.Blt, retInst);       // if index < 0, return (not offline)

        // s_loaded = true; s_offlineRequested = true;
        il.Emit(OpCodes.Ldc_I4_1);
        il.Emit(OpCodes.Stsfld, loadedField);
        il.Emit(OpCodes.Ldc_I4_1);
        il.Emit(OpCodes.Stsfld, offlineFlag);

        // try {
        var tryStart = il.Create(OpCodes.Nop);
        il.Append(tryStart);

        // string dir = Path.GetDirectoryName(Application.dataPath);
        il.Emit(OpCodes.Call, dataPathProp);
        // Actually, Application.dataPath already gives the full path to Hearthstone_Data
        // Path.Combine that with "../AlphaToolRuntime.dll" won't work well.
        // Just use: Application.dataPath + "/../AlphaToolRuntime.dll"
        // Actually, let's use a simpler approach:
        // path = Application.dataPath (which is "D:/game/Hearthstone/Hearthstone_Data")
        // then path + "/.." → gets us to game root, then + "/AlphaToolRuntime.dll"
        // Better: just hardcode relative to dataPath
        // string dllPath = Application.dataPath + "/AlphaToolRuntime.dll"
        // Wait, dataPath = <game>/Hearthstone_Data, so we need <game>/AlphaToolRuntime.dll
        // Use: Path.Combine(Path.GetDirectoryName(Application.dataPath), "AlphaToolRuntime.dll")

        // var dir = Path.GetDirectoryName(Application.dataPath)
        il.Emit(OpCodes.Call, dataPathProp);
        var dirNameMethod = ResolveMethod(module, "System.IO.Path", "GetDirectoryName",
            new[] { "System.String" });
        il.Emit(OpCodes.Call, dirNameMethod);

        // Path.Combine(dir, "AlphaToolRuntime.dll")
        il.Emit(OpCodes.Ldstr, "AlphaToolRuntime.dll");
        il.Emit(OpCodes.Call, pathCombine);
        il.Emit(OpCodes.Stloc, pathVar);

        // byte[] bytes = File.ReadAllBytes(dllPath);
        il.Emit(OpCodes.Ldloc, pathVar);
        il.Emit(OpCodes.Call, readAllBytes);
        il.Emit(OpCodes.Stloc, bytesVar);

        // Assembly asm = Assembly.Load(bytes, null);
        il.Emit(OpCodes.Ldloc, bytesVar);
        il.Emit(OpCodes.Ldnull);
        il.Emit(OpCodes.Call, asmLoad);
        il.Emit(OpCodes.Stloc, asmVar);

        // Type type = asm.GetType("AlphaTool");
        il.Emit(OpCodes.Ldloc, asmVar);
        il.Emit(OpCodes.Ldstr, "AlphaTool");
        il.Emit(OpCodes.Call, asmGetType);
        il.Emit(OpCodes.Stloc, typeVar);

        // GameObject go = new GameObject("AlphaToolObj");
        il.Emit(OpCodes.Ldstr, "AlphaToolObj");
        il.Emit(OpCodes.Newobj, goCtor);
        il.Emit(OpCodes.Stloc, goVar);

        // go.AddComponent(type);  —— AddComponent(Type) is NOT virtual, call works
        il.Emit(OpCodes.Ldloc, goVar);
        il.Emit(OpCodes.Ldloc, typeVar);
        il.Emit(OpCodes.Call, addComponentMethod);
        il.Emit(OpCodes.Pop);

        // Unity will now call AlphaTool.Awake() → Start() → reads change_card.json

        il.Emit(OpCodes.Leave, retInst);

        // } catch (Exception) { Debug.Log("[AlphaTool] Load failed"); }
        var catchStart = il.Create(OpCodes.Pop); // discard exception
        il.Append(catchStart);
        il.Emit(OpCodes.Ldstr, "[AlphaTool] Load failed");
        il.Emit(OpCodes.Call, debugLogMethod);
        il.Emit(OpCodes.Leave, retInst);

        // Wire up exception handler
        var handler = new ExceptionHandler(ExceptionHandlerType.Catch)
        {
            TryStart = tryStart,
            TryEnd = catchStart,
            HandlerStart = catchStart,
            HandlerEnd = retInst,
            CatchType = module.ImportReference(ResolveType(module, "System.Exception")),
        };
        initMethod.Body.ExceptionHandlers.Add(handler);

        // return
        il.Append(retInst);

        initMethod.Body.SimplifyMacros();
        initMethod.Body.OptimizeMacros();

        Console.WriteLine($"  [add] AlphaToolLoader (1 type, {loaderType.Methods.Count} methods, {loaderType.Fields.Count} fields)");
    }

    // ── Call site injection ─────────────────────────────────────────────────────

    static void InjectCallSite(AssemblyDefinition target)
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

    // ── Type/Method resolution ──────────────────────────────────────────────────

    /// <summary>Find a type through the target module's assembly references.</summary>
    static TypeDefinition? ResolveType(ModuleDefinition module, string typeFullName)
    {
        foreach (var t in module.Types)
            if (t.FullName == typeFullName) return t;

        foreach (var asmRef in module.AssemblyReferences)
        {
            try
            {
                var asm = module.AssemblyResolver.Resolve(asmRef);
                foreach (var t in asm.MainModule.Types)
                    if (t.FullName == typeFullName) return t;
            }
            catch { }
        }
        return null;
    }

    /// <summary>
    /// Find a method through the target module's assembly references.
    /// </summary>
    static MethodReference ResolveMethod(ModuleDefinition module, string typeFullName,
        string methodName, string[] paramTypeFullNames)
    {
        // Search all reachable assemblies for the type
        TypeDefinition? foundType = null;

        // Check the module itself
        foreach (var t in module.Types)
            if (t.FullName == typeFullName) { foundType = t; break; }

        // Check referenced assemblies
        if (foundType == null)
        {
            foreach (var asmRef in module.AssemblyReferences)
            {
                try
                {
                    var asm = module.AssemblyResolver.Resolve(asmRef);
                    foreach (var t in asm.MainModule.Types)
                    {
                        if (t.FullName == typeFullName) { foundType = t; break; }
                    }
                    if (foundType != null) break;
                }
                catch { }
            }
        }

        if (foundType == null)
            throw new Exception($"Type not found: {typeFullName}");

        // Import the type first to get proper assembly scope
        var importedType = module.ImportReference(foundType);

        // Find the method with matching signature
        foreach (var m in foundType.Methods)
        {
            if (m.Name != methodName) continue;
            if (m.Parameters.Count != paramTypeFullNames.Length) continue;
            bool match = true;
            for (int i = 0; i < paramTypeFullNames.Length; i++)
            {
                var pFullName = m.Parameters[i].ParameterType.FullName;
                var expected = paramTypeFullNames[i];
                // Array types: compare element type
                if (pFullName.EndsWith("[]") && expected.EndsWith("[]"))
                {
                    if (pFullName.TrimEnd('[', ']') != expected.TrimEnd('[', ']'))
                        { match = false; break; }
                }
                else if (pFullName != expected)
                    { match = false; break; }
            }
            if (match) return _buildMethodRef(module, m, importedType);
        }

        // Fallback: match by name + param count
        // For overloaded methods, try to pick the right one by parameter type
        var candidates = foundType.Methods
            .Where(m => m.Name == methodName && m.Parameters.Count == paramTypeFullNames.Length)
            .ToList();

        if (candidates.Count == 1)
        {
            Log($"  [fallback-match] {typeFullName}.{methodName}");
            return _buildMethodRef(module, candidates[0], importedType);
        }
        else if (candidates.Count > 1)
        {
            foreach (var m in candidates)
            {
                bool allMatch = true;
                for (int i = 0; i < paramTypeFullNames.Length; i++)
                {
                    var pName = m.Parameters[i].ParameterType.FullName;
                    if (!_paramTypesMatch(pName, paramTypeFullNames[i]))
                        { allMatch = false; break; }
                }
                if (allMatch)
                    return _buildMethodRef(module, m, importedType);
            }
            Log($"  [fallback-ambiguous] {typeFullName}.{methodName} — picked first of {candidates.Count}");
            return _buildMethodRef(module, candidates[0], importedType);
        }

        throw new Exception($"Method not found: {typeFullName}.{methodName}");
    }

    /// <summary>Find Array.IndexOf(Array, object).</summary>
    static MethodReference _resolveArrayIndexOfObject(ModuleDefinition module)
    {
        var arrayType = ResolveType(module, "System.Array");
        if (arrayType == null) throw new Exception("System.Array not found");
        var importedType = module.ImportReference(arrayType);
        foreach (var m in arrayType.Methods)
        {
            if (m.Name != "IndexOf") continue;
            if (m.Parameters.Count != 2) continue;
            var p0 = m.Parameters[0].ParameterType;
            var p1 = m.Parameters[1].ParameterType;
            if (p0.FullName == "System.Array" && p1.FullName == "System.Object")
                return _buildMethodRef(module, m, importedType);
        }
        throw new Exception("Array.IndexOf(Array, object) not found");
    }

    /// <summary>Find Assembly.Load(byte[], byte[]) — game mscorlib doesn't have Load(byte[]).</summary>
    static MethodReference _resolveAssemblyLoad(ModuleDefinition module)
    {
        var asmType = ResolveType(module, "System.Reflection.Assembly");
        if (asmType == null) throw new Exception("System.Reflection.Assembly not found");
        var importedType = module.ImportReference(asmType);

        // Find Load(Byte[], Byte[]) — the raw bytes overload
        foreach (var m in asmType.Methods)
        {
            if (m.Name != "Load") continue;
            if (m.Parameters.Count != 2) continue;
            var p0 = m.Parameters[0].ParameterType;
            var p1 = m.Parameters[1].ParameterType;
            if (p0.IsArray && p0.GetElementType()?.FullName == "System.Byte"
                && p1.IsArray && p1.GetElementType()?.FullName == "System.Byte")
                return _buildMethodRef(module, m, importedType);
        }
        throw new Exception("Assembly.Load(byte[], byte[]) not found");
    }

    /// <summary>Build MethodReference with properly scoped DeclaringType.</summary>
    static MethodReference _buildMethodRef(ModuleDefinition module, MethodDefinition m,
        TypeReference declaringType)
    {
        var mr = new MethodReference(m.Name,
            module.ImportReference(m.ReturnType), declaringType)
        {
            HasThis = m.HasThis,
            ExplicitThis = m.ExplicitThis,
            CallingConvention = m.CallingConvention,
        };
        foreach (var gp in m.GenericParameters)
            mr.GenericParameters.Add(new GenericParameter(gp.Name, mr));
        foreach (var p in m.Parameters)
            mr.Parameters.Add(new ParameterDefinition(
                module.ImportReference(p.ParameterType)));
        // Re-import to let Cecil finalize token allocation
        return module.ImportReference(mr);
    }

    static bool _paramTypesMatch(string actual, string expected)
    {
        if (actual == expected) return true;
        // Handle array types: "System.Byte[]" vs "System.Byte[]"
        var aIsArray = actual.EndsWith("[]");
        var eIsArray = expected.EndsWith("[]");
        if (aIsArray && eIsArray)
            return actual.TrimEnd('[', ']') == expected.TrimEnd('[', ']');
        return false;
    }

    // ── Offline mode check ──────────────────────────────────────────────────────

    /// <summary>
    /// In QueueStartupJobs, insert the offline check before
    /// "StartInitialBattleNetConnection" — the last QueueJob which is the login job.
    /// All service-init jobs above it (SceneMgr, W8Touch, BaseUI, etc.) keep running.
    /// </summary>
    static void InjectOfflineCheck(AssemblyDefinition target)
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

    // ── AntiCheat URL patch ─────────────────────────────────────────────────────

    static void PatchAntiCheatUrl(AssemblyDefinition target)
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

    static void DumpRefs(string dllPath)
    {
        string? dir = Path.GetDirectoryName(dllPath);
        using var resolver = new DefaultAssemblyResolver();
        if (dir != null) resolver.AddSearchDirectory(dir);

        using var asm = AssemblyDefinition.ReadAssembly(dllPath,
            new ReaderParameters { AssemblyResolver = resolver });

        Console.WriteLine("=== Assembly references ===");
        foreach (var r in asm.MainModule.AssemblyReferences.OrderBy(r => r.Name))
            Console.WriteLine($"  {r.Name} (v{r.Version})");

        int nsCount = _countNetstandardTypes(asm.MainModule);
        Console.WriteLine($"\n=== Netstandard-scoped TypeReferences: {nsCount} ===");

        // Also check all custom attributes for netstandard types
        int caCount = 0;
        foreach (var t in asm.MainModule.Types)
            caCount += _countNetstandardCA(t);
        Console.WriteLine($"Netstandard CustomAttribute types: {caCount}");
    }

    static int _countNetstandardTypes(ModuleDefinition module)
    {
        int count = 0;
        foreach (var t in module.Types)
            count += _countNetstandardInType(t);
        return count;
    }

    static int _countNetstandardInType(TypeDefinition td)
    {
        int c = 0;
        if (_isNetstandardScope(td.BaseType)) c++;
        foreach (var iface in td.Interfaces)
            if (_isNetstandardScope(iface.InterfaceType)) c++;
        foreach (var f in td.Fields)
            if (_isNetstandardScope(f.FieldType)) c++;
        foreach (var m in td.Methods)
        {
            if (_isNetstandardScope(m.ReturnType)) c++;
            foreach (var p in m.Parameters)
                if (_isNetstandardScope(p.ParameterType)) c++;
            if (m.HasBody)
            {
                foreach (var v in m.Body.Variables)
                    if (_isNetstandardScope(v.VariableType)) c++;
                foreach (var inst in m.Body.Instructions)
                    if (inst.Operand is TypeReference tr && _isNetstandardScope(tr)) c++;
            }
        }
        foreach (var n in td.NestedTypes)
            c += _countNetstandardInType(n);
        return c;
    }

    static int _countNetstandardCA(TypeDefinition td)
    {
        int c = 0;
        foreach (var ca in td.CustomAttributes)
            if (_isNetstandardScope(ca.AttributeType)) c++;
        foreach (var f in td.Fields)
            foreach (var ca in f.CustomAttributes)
                if (_isNetstandardScope(ca.AttributeType)) c++;
        foreach (var m in td.Methods)
            foreach (var ca in m.CustomAttributes)
                if (_isNetstandardScope(ca.AttributeType)) c++;
        foreach (var n in td.NestedTypes)
            c += _countNetstandardCA(n);
        return c;
    }

    // ── Write output ────────────────────────────────────────────────────────────

    /// <summary>
    /// Process AlphaToolRuntime.dll to remove netstandard dependency.
    /// The DLL was compiled against netstandard2.0, but the game's Mono runtime
    /// doesn't have netstandard.dll. We need to redirect all type references to
    /// the game's mscorlib/System equivalents.
    /// </summary>
    static void FixRuntimeDll(string dllPath, string managedDir)
    {
        using var resolver = new DefaultAssemblyResolver();
        resolver.AddSearchDirectory(managedDir);

        using var asm = AssemblyDefinition.ReadAssembly(dllPath,
            new ReaderParameters { AssemblyResolver = resolver, ReadWrite = true });

        int fixes = 0;

        // Remove netstandard assembly reference
        var netstandardRef = asm.MainModule.AssemblyReferences
            .FirstOrDefault(r => r.Name == "netstandard");
        if (netstandardRef != null)
        {
            asm.MainModule.AssemblyReferences.Remove(netstandardRef);
            Console.WriteLine($"  [fix-runtime] Removed netstandard assembly reference");
            fixes++;
        }

        // Fix all TypeReferences pointing to netstandard
        var module = asm.MainModule;
        foreach (var type in module.Types)
        {
            fixes += _fixTypeTreeRefs(type, module);
        }

        if (fixes > 0)
        {
            // Write back
            string tmp = dllPath + ".fixed";
            asm.Write(tmp);
            asm.Dispose();
            File.Delete(dllPath);
            File.Move(tmp, dllPath);
            Console.WriteLine($"  [fix-runtime] Fixed {fixes} netstandard type refs in AlphaToolRuntime.dll");
        }
    }

    static int _fixTypeTreeRefs(TypeDefinition type, ModuleDefinition module)
    {
        int count = 0;
        if (type.BaseType != null && _isNetstandardScope(type.BaseType))
        {
            type.BaseType = _remapType(type.BaseType, module);
            count++;
        }
        foreach (var iface in type.Interfaces)
        {
            if (_isNetstandardScope(iface.InterfaceType))
            {
                iface.InterfaceType = _remapType(iface.InterfaceType, module);
                count++;
            }
        }
        foreach (var field in type.Fields)
            if (_isNetstandardScope(field.FieldType))
            {
                field.FieldType = _remapType(field.FieldType, module);
                count++;
            }
        foreach (var method in type.Methods)
            count += _fixMethodRefs(method, module);
        foreach (var nested in type.NestedTypes)
            count += _fixTypeTreeRefs(nested, module);
        return count;
    }

    static int _fixMethodRefs(MethodDefinition method, ModuleDefinition module)
    {
        int count = 0;
        // Return type
        if (_isNetstandardScope(method.ReturnType))
        {
            method.ReturnType = _remapType(method.ReturnType, module);
            count++;
        }
        // Parameters
        foreach (var p in method.Parameters)
            if (_isNetstandardScope(p.ParameterType))
            {
                p.ParameterType = _remapType(p.ParameterType, module);
                count++;
            }
        // Variables
        if (method.HasBody)
        {
            foreach (var v in method.Body.Variables)
                if (_isNetstandardScope(v.VariableType))
                {
                    v.VariableType = _remapType(v.VariableType, module);
                    count++;
                }
            // Exception handlers
            foreach (var eh in method.Body.ExceptionHandlers)
                if (eh.CatchType != null && _isNetstandardScope(eh.CatchType))
                {
                    eh.CatchType = _remapType(eh.CatchType, module);
                    count++;
                }
            // IL operands
            foreach (var inst in method.Body.Instructions)
            {
                if (inst.Operand is TypeReference tr && _isNetstandardScope(tr))
                {
                    inst.Operand = _remapType(tr, module);
                    count++;
                }
            }
        }
        return count;
    }

    static bool _isNetstandardScope(TypeReference tr)
    {
        if (tr == null) return false;
        return tr.Scope != null
            && tr.Scope is AssemblyNameReference anr
            && anr.Name == "netstandard";
    }

    static TypeReference _remapType(TypeReference tr, ModuleDefinition module)
    {
        // Handle generic instances: List<T>, Dictionary<K,V> etc.
        // Need to remap the open generic type AND re-apply generic arguments
        if (tr is GenericInstanceType git)
        {
            var openType = _findAndImportType(git.ElementType.FullName, module);
            if (openType == null) return tr; // fallback: can't fix

            var fixedGit = new GenericInstanceType(openType);
            foreach (var arg in git.GenericArguments)
                fixedGit.GenericArguments.Add(_remapType(arg, module));
            return fixedGit;
        }

        // Handle by-reference types (ref parameters): GameObject& → GameObject
        if (tr.IsByReference)
        {
            var elemType = _remapType(tr.GetElementType(), module);
            return new ByReferenceType(elemType);
        }

        // Handle array types
        if (tr.IsArray)
        {
            var elemType = _findAndImportType(tr.GetElementType().FullName, module);
            if (elemType == null) return tr;
            return new ArrayType(elemType, ((ArrayType)tr).Rank);
        }

        // Simple type: find by full name
        var result = _findAndImportType(tr.FullName, module);
        return result ?? module.ImportReference(tr);
    }

    static TypeReference? _findAndImportType(string fullName, ModuleDefinition module)
    {
        foreach (var asmRef in module.AssemblyReferences)
        {
            try
            {
                var asm = module.AssemblyResolver.Resolve(asmRef);
                foreach (var t in asm.MainModule.Types)
                    if (t.FullName == fullName)
                        return module.ImportReference(t);
            }
            catch { }
        }
        foreach (var t in module.Types)
            if (t.FullName == fullName)
                return t;
        return null;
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
