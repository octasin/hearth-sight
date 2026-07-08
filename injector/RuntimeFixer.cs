#nullable enable

using System;
using System.IO;
using System.Linq;
using System.Threading;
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
            string tmp = dllPath + ".tmp";
            string bak = dllPath + ".bak";
            asm.Write(tmp);
            asm.Dispose();

            const int maxAttempts = 5;
            for (int attempt = 0; attempt < maxAttempts; attempt++)
            {
                try
                {
                    File.Replace(tmp, dllPath, bak);
                    break;
                }
                catch (IOException) when (attempt < maxAttempts - 1)
                {
                    int delay = 100 * (1 << attempt);
                    GC.Collect();
                    GC.WaitForPendingFinalizers();
                    Thread.Sleep(delay);
                }
                catch (NotSupportedException)
                {
                    File.Copy(tmp, dllPath, overwrite: true);
                    File.Delete(tmp);
                    break;
                }
            }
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

    // ── Diagnostics ────────────────────────────────────────────────────────────

    internal static void DumpRefs(string dllPath)
    {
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
            return;
        }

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

    // ── Netstandard type remapping ──────────────────────────────────────────────

    internal static bool _isNetstandardScope(TypeReference tr)
    {
        if (tr == null) return false;
        return tr.Scope != null
            && tr.Scope is AssemblyNameReference anr
            && anr.Name == "netstandard";
    }

    internal static TypeReference _remapType(TypeReference tr, ModuleDefinition module)
    {
        if (tr is GenericInstanceType git)
        {
            var openType = _findAndImportType(git.ElementType.FullName, module);
            if (openType == null)
                throw new InvalidOperationException(
                    $"Cannot remap netstandard generic type '{git.ElementType.FullName}' — no matching type found in game assemblies");

            var fixedGit = new GenericInstanceType(openType);
            foreach (var arg in git.GenericArguments)
                fixedGit.GenericArguments.Add(_remapType(arg, module));
            return fixedGit;
        }

        if (tr.IsByReference)
        {
            var elemType = _remapType(tr.GetElementType(), module);
            return new ByReferenceType(elemType);
        }

        if (tr.IsArray)
        {
            var elemType = _findAndImportType(tr.GetElementType().FullName, module);
            if (elemType == null)
                throw new InvalidOperationException(
                    $"Cannot remap netstandard array element type '{tr.GetElementType().FullName}' — no matching type found in game assemblies");
            return new ArrayType(elemType, ((ArrayType)tr).Rank);
        }

        var result = _findAndImportType(tr.FullName, module);
        if (result == null)
            throw new InvalidOperationException(
                $"Cannot remap netstandard type '{tr.FullName}' — no matching type found in game assemblies. " +
                "The game may have added or renamed a system assembly.");
        return result;
    }

    private static TypeReference? _findAndImportType(string fullName, ModuleDefinition module)
    {
        // Search references first (netstandard types should resolve to real assemblies)
        var td = CecilHelper.ResolveTypeInReferences(module, fullName);
        if (td != null) return module.ImportReference(td);
        // Fallback: module itself
        foreach (var t in module.Types)
            if (t.FullName == fullName)
                return t;
        return null;
    }
}
