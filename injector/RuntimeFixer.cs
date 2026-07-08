#nullable enable

using System;
using System.IO;
using System.Linq;
using Mono.Cecil;
using Mono.Cecil.Cil;

namespace Injector;

/// <summary>
/// Fixes AlphaToolRuntime.dll's netstandard references so the game's Mono runtime can load it.
/// Also provides --dump-refs diagnostics.
/// </summary>
internal static class RuntimeFixer
{
    /// <summary>
    /// Process AlphaToolRuntime.dll to remove netstandard dependency.
    /// The DLL was compiled against netstandard2.0, but the game's Mono runtime
    /// doesn't have netstandard.dll. We need to redirect all type references to
    /// the game's mscorlib/System equivalents.
    /// </summary>
    internal static void FixRuntimeDll(string dllPath, string managedDir)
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
        if (type.BaseType != null && CecilHelper._isNetstandardScope(type.BaseType))
        {
            type.BaseType = CecilHelper._remapType(type.BaseType, module);
            count++;
        }
        foreach (var iface in type.Interfaces)
        {
            if (CecilHelper._isNetstandardScope(iface.InterfaceType))
            {
                iface.InterfaceType = CecilHelper._remapType(iface.InterfaceType, module);
                count++;
            }
        }
        foreach (var field in type.Fields)
            if (CecilHelper._isNetstandardScope(field.FieldType))
            {
                field.FieldType = CecilHelper._remapType(field.FieldType, module);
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
        if (CecilHelper._isNetstandardScope(method.ReturnType))
        {
            method.ReturnType = CecilHelper._remapType(method.ReturnType, module);
            count++;
        }
        // Parameters
        foreach (var p in method.Parameters)
            if (CecilHelper._isNetstandardScope(p.ParameterType))
            {
                p.ParameterType = CecilHelper._remapType(p.ParameterType, module);
                count++;
            }
        // Variables
        if (method.HasBody)
        {
            foreach (var v in method.Body.Variables)
                if (CecilHelper._isNetstandardScope(v.VariableType))
                {
                    v.VariableType = CecilHelper._remapType(v.VariableType, module);
                    count++;
                }
            // Exception handlers
            foreach (var eh in method.Body.ExceptionHandlers)
                if (eh.CatchType != null && CecilHelper._isNetstandardScope(eh.CatchType))
                {
                    eh.CatchType = CecilHelper._remapType(eh.CatchType, module);
                    count++;
                }
            // IL operands
            foreach (var inst in method.Body.Instructions)
            {
                if (inst.Operand is TypeReference tr && CecilHelper._isNetstandardScope(tr))
                {
                    inst.Operand = CecilHelper._remapType(tr, module);
                    count++;
                }
            }
        }
        return count;
    }

    // ── Diagnostics ────────────────────────────────────────────────────────────

    internal static void DumpRefs(string dllPath)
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
        if (CecilHelper._isNetstandardScope(td.BaseType)) c++;
        foreach (var iface in td.Interfaces)
            if (CecilHelper._isNetstandardScope(iface.InterfaceType)) c++;
        foreach (var f in td.Fields)
            if (CecilHelper._isNetstandardScope(f.FieldType)) c++;
        foreach (var m in td.Methods)
        {
            if (CecilHelper._isNetstandardScope(m.ReturnType)) c++;
            foreach (var p in m.Parameters)
                if (CecilHelper._isNetstandardScope(p.ParameterType)) c++;
            if (m.HasBody)
            {
                foreach (var v in m.Body.Variables)
                    if (CecilHelper._isNetstandardScope(v.VariableType)) c++;
                foreach (var inst in m.Body.Instructions)
                    if (inst.Operand is TypeReference tr && CecilHelper._isNetstandardScope(tr)) c++;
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
            if (CecilHelper._isNetstandardScope(ca.AttributeType)) c++;
        foreach (var f in td.Fields)
            foreach (var ca in f.CustomAttributes)
                if (CecilHelper._isNetstandardScope(ca.AttributeType)) c++;
        foreach (var m in td.Methods)
            foreach (var ca in m.CustomAttributes)
                if (CecilHelper._isNetstandardScope(ca.AttributeType)) c++;
        foreach (var n in td.NestedTypes)
            c += _countNetstandardCA(n);
        return c;
    }
}
