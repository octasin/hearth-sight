#nullable enable

using System;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;
using Mono.Cecil.Rocks;

namespace Injector;

/// <summary>
/// Generates the AlphaToolLoader bootstrap type via direct IL emission.
/// This type is injected into the target assembly so the game can load
/// AlphaToolRuntime.dll at startup (when launched with -offline).
/// </summary>
internal static class Bootstrap
{
    internal static void InjectAlphaToolLoader(AssemblyDefinition target)
    {
        var module = target.MainModule;

        // Idempotency: skip if already injected
        if (module.Types.Any(t => t.Name == GameConstants.AlphaToolLoader))
        {
            Console.WriteLine($"  [skip] AlphaToolLoader already exists");
            return;
        }

        // Build the type: public static class AlphaToolLoader { ... }
        var loaderType = new TypeDefinition("", GameConstants.AlphaToolLoader,
            Mono.Cecil.TypeAttributes.Public | Mono.Cecil.TypeAttributes.Abstract |
            Mono.Cecil.TypeAttributes.Sealed | Mono.Cecil.TypeAttributes.BeforeFieldInit,
            module.TypeSystem.Object);
        module.Types.Add(loaderType);

        // Field: private static bool s_loaded
        var loadedField = new FieldDefinition(GameConstants.LoadedFlag,
            Mono.Cecil.FieldAttributes.Private | Mono.Cecil.FieldAttributes.Static,
            module.TypeSystem.Boolean);
        loaderType.Fields.Add(loadedField);

        // Field: internal static bool s_offlineRequested (checked by QueueStartupJobs)
        var offlineFlag = new FieldDefinition(GameConstants.OfflineFlag,
            Mono.Cecil.FieldAttributes.Public | Mono.Cecil.FieldAttributes.Static,
            module.TypeSystem.Boolean);
        loaderType.Fields.Add(offlineFlag);

        // Method: public static void Init()
        var initMethod = new MethodDefinition(GameConstants.Init,
            Mono.Cecil.MethodAttributes.Public | Mono.Cecil.MethodAttributes.Static |
            Mono.Cecil.MethodAttributes.HideBySig,
            module.TypeSystem.Void);
        loaderType.Methods.Add(initMethod);

        var il = initMethod.Body.GetILProcessor();

        // --- Import helpers ---
        var debugLogMethod = CecilHelper.ResolveMethod(module, "UnityEngine.Debug", "Log",
            new[] { "System.Object" });
        var readAllBytes = CecilHelper.ResolveMethod(module, "System.IO.File", "ReadAllBytes",
            new[] { "System.String" });
        // Assembly.Load(byte[], byte[]): game's mscorlib doesn't have Load(byte[])
        var asmLoad = CecilHelper._resolveAssemblyLoad(module); // returns Load(byte[], byte[])
        var asmGetType = CecilHelper.ResolveMethod(module, "System.Reflection.Assembly", "GetType",
            new[] { "System.String" });
        var goCtor = CecilHelper.ResolveMethod(module, "UnityEngine.GameObject", ".ctor",
            new[] { "System.String" });
        var addComponentMethod = CecilHelper.ResolveMethod(module, "UnityEngine.GameObject",
            "AddComponent", new[] { "System.Type" });
        var appType = CecilHelper.ResolveType(module, "UnityEngine.Application")
            ?? throw new Exception("UnityEngine.Application type not found");
        var dataPathProp = module.ImportReference(
            appType.Properties.First(p => p.Name == "dataPath").GetMethod);
        var pathCombine = CecilHelper.ResolveMethod(module, "System.IO.Path", "Combine",
            new[] { "System.String", "System.String" });
        var stringConcat = CecilHelper.ResolveMethod(module, "System.String", "Concat",
            new[] { "System.String", "System.String" });

        // --- Local variables ---
        var exType = CecilHelper.ResolveType(module, "System.Exception")
            ?? throw new Exception("System.Exception type not found");
        var exVar = new VariableDefinition(module.ImportReference(exType));
        initMethod.Body.Variables.Add(exVar);
        var pathVar = new VariableDefinition(module.TypeSystem.String);
        initMethod.Body.Variables.Add(pathVar);
        var byteType = CecilHelper.ResolveType(module, "System.Byte")
            ?? throw new Exception("System.Byte type not found");
        var bytesVar = new VariableDefinition(
            new ArrayType(module.ImportReference(byteType)));
        initMethod.Body.Variables.Add(bytesVar);
        var asmVar = new VariableDefinition(module.ImportReference(
            CecilHelper.ResolveType(module, "System.Reflection.Assembly")));
        initMethod.Body.Variables.Add(asmVar);
        var typeVar = new VariableDefinition(module.ImportReference(
            CecilHelper.ResolveType(module, "System.Type")));
        initMethod.Body.Variables.Add(typeVar);
        var goVar = new VariableDefinition(module.ImportReference(
            CecilHelper.ResolveType(module, "UnityEngine.GameObject")));
        initMethod.Body.Variables.Add(goVar);

        // --- IL: guard + try-catch wrapper ---
        // if (s_loaded) return;
        il.Emit(OpCodes.Ldsfld, loadedField);
        var retInst = il.Create(OpCodes.Ret);
        il.Emit(OpCodes.Brtrue, retInst);

        // if (!Environment.CommandLine.Contains("-offline")) return;
        var getCmdArgs = CecilHelper.ResolveMethod(module, "System.Environment", "GetCommandLineArgs",
            System.Array.Empty<string>());
        var arrayIndexOf = CecilHelper._resolveArrayIndexOfObject(module);
        il.Emit(OpCodes.Call, getCmdArgs);   // string[] on stack
        il.Emit(OpCodes.Ldstr, GameConstants.OfflineSwitch);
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

        // Path: <gameRoot>/AlphaToolRuntime.dll
        // dataPath = <gameRoot>/Hearthstone_Data, so Path.GetDirectoryName(dataPath) = gameRoot

        // var dir = Path.GetDirectoryName(Application.dataPath)
        il.Emit(OpCodes.Call, dataPathProp);
        var dirNameMethod = CecilHelper.ResolveMethod(module, "System.IO.Path", "GetDirectoryName",
            new[] { "System.String" });
        il.Emit(OpCodes.Call, dirNameMethod);

        // Path.Combine(dir, "AlphaToolRuntime.dll")
        il.Emit(OpCodes.Ldstr, GameConstants.RuntimeDllName);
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
        il.Emit(OpCodes.Ldstr, GameConstants.AlphaToolTypeName);
        il.Emit(OpCodes.Call, asmGetType);
        il.Emit(OpCodes.Stloc, typeVar);

        // GameObject go = new GameObject("AlphaToolObj");
        il.Emit(OpCodes.Ldstr, GameConstants.AlphaToolObjName);
        il.Emit(OpCodes.Newobj, goCtor);
        il.Emit(OpCodes.Stloc, goVar);

        // go.AddComponent(type);  —— AddComponent(Type) is NOT virtual, call works
        il.Emit(OpCodes.Ldloc, goVar);
        il.Emit(OpCodes.Ldloc, typeVar);
        il.Emit(OpCodes.Call, addComponentMethod);
        il.Emit(OpCodes.Pop);

        // GameObject.AddComponent will call AlphaTool.Awake() → Start()

        il.Emit(OpCodes.Leave, retInst);

        // } catch (Exception ex) { Debug.Log("[AlphaTool] Load failed"); Debug.Log(ex); }
        var catchStart = il.Create(OpCodes.Stloc, exVar); // save exception
        il.Append(catchStart);
        il.Emit(OpCodes.Ldstr, "[AlphaTool] Load failed");
        il.Emit(OpCodes.Call, debugLogMethod);
        il.Emit(OpCodes.Ldloc, exVar);
        il.Emit(OpCodes.Call, debugLogMethod); // log exception details
        il.Emit(OpCodes.Leave, retInst);

        // Wire up exception handler
        var handler = new ExceptionHandler(ExceptionHandlerType.Catch)
        {
            TryStart = tryStart,
            TryEnd = catchStart,
            HandlerStart = catchStart,
            HandlerEnd = retInst,
            CatchType = module.ImportReference(
                CecilHelper.ResolveType(module, "System.Exception")),
        };
        initMethod.Body.ExceptionHandlers.Add(handler);

        // return
        il.Append(retInst);

        initMethod.Body.SimplifyMacros();
        initMethod.Body.OptimizeMacros();

        Console.WriteLine($"  [add] AlphaToolLoader (1 type, {loaderType.Methods.Count} methods, {loaderType.Fields.Count} fields)");
    }
}
