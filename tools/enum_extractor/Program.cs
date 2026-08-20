using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Text.Json;
using Mono.Cecil;

namespace EnumExtractor;

class Program
{
    static int Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.Error.WriteLine("Usage: enum_extractor <dll_path> <enum_type_name>");
            return 1;
        }

        string dllPath = args[0];
        string enumTypeName = args[1];

        if (!File.Exists(dllPath))
        {
            Console.Error.WriteLine($"DLL not found: {dllPath}");
            return 1;
        }

        try
        {
            using var assembly = AssemblyDefinition.ReadAssembly(dllPath,
                new ReaderParameters { ReadWrite = false });

            var enumType = ResolveType(assembly, enumTypeName);

            if (enumType == null)
            {
                Console.Error.WriteLine($"Enum type not found: {enumTypeName}");
                return 1;
            }

            if (!enumType.IsEnum)
            {
                Console.Error.WriteLine($"Type {enumTypeName} is not an enum");
                return 1;
            }

            var dict = new Dictionary<string, string>();
            foreach (var field in enumType.Fields)
            {
                if (field.IsSpecialName && field.Name == "value__")
                    continue;
                dict[field.Constant.ToString()] = field.Name;
            }

            var json = JsonSerializer.Serialize(dict);
            Console.WriteLine(json);
            return 0;
        }
        catch (Exception ex)
        {
            Console.Error.WriteLine($"Error: {ex.Message}");
            return 1;
        }
    }

    static TypeDefinition ResolveType(AssemblyDefinition assembly, string typeName)
    {
        var parts = typeName.Split('.');

        // 1. Simple name search (backward compatible) — first segment is top-level
        // type, subsequent are nested
        var type = assembly.MainModule.Types
            .FirstOrDefault(t => t.Name == parts[0]);
        for (int i = 1; i < parts.Length && type != null; i++)
            type = type.NestedTypes.FirstOrDefault(t => t.Name == parts[i]);
        if (type != null)
            return type;

        // 2. Namespace-qualified fallback — first k segments are namespace,
        // segment k is top-level type, remainder are nested.
        // e.g. Assets.Card.CardTextBuilderType → ns="Assets", type=Card, nested=CardTextBuilderType
        for (int k = 1; k < parts.Length; k++)
        {
            var ns = string.Join(".", parts[..k]);
            type = assembly.MainModule.Types
                .FirstOrDefault(t => t.Namespace == ns && t.Name == parts[k]);
            if (type == null)
                continue;

            var found = true;
            for (int j = k + 1; j < parts.Length && type != null; j++)
            {
                type = type.NestedTypes.FirstOrDefault(t => t.Name == parts[j]);
                if (type == null) { found = false; break; }
            }
            if (found)
                return type;
        }

        return null;
    }
}
