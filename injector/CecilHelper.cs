#nullable enable

using System;
using System.Collections.Generic;
using System.Linq;
using Mono.Cecil;

namespace Injector;

/// <summary>
/// Mono.Cecil type/method resolution and netstandard remapping utilities.
/// </summary>
internal static class CecilHelper
{
    /// <summary>Find a type through the target module's assembly references.</summary>
    internal static TypeDefinition? ResolveType(ModuleDefinition module, string typeFullName)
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
    internal static MethodReference ResolveMethod(ModuleDefinition module, string typeFullName,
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
            Program.Log($"  [fallback-match] {typeFullName}.{methodName}");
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
            Program.Log($"  [fallback-ambiguous] {typeFullName}.{methodName} — picked first of {candidates.Count}");
            return _buildMethodRef(module, candidates[0], importedType);
        }

        throw new Exception($"Method not found: {typeFullName}.{methodName}");
    }

    /// <summary>Find Array.IndexOf(Array, object).</summary>
    internal static MethodReference _resolveArrayIndexOfObject(ModuleDefinition module)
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
    internal static MethodReference _resolveAssemblyLoad(ModuleDefinition module)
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
    private static MethodReference _buildMethodRef(ModuleDefinition module, MethodDefinition m,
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

    private static bool _paramTypesMatch(string actual, string expected)
    {
        if (actual == expected) return true;
        // Handle array types: "System.Byte[]" vs "System.Byte[]"
        var aIsArray = actual.EndsWith("[]");
        var eIsArray = expected.EndsWith("[]");
        if (aIsArray && eIsArray)
            return actual.TrimEnd('[', ']') == expected.TrimEnd('[', ']');
        return false;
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

    private static TypeReference? _findAndImportType(string fullName, ModuleDefinition module)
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
}
