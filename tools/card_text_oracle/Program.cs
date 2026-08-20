// Program.cs — oracle harness：读导出 JSON → 注册 GameDbf → 逐 locale 逐卡跑真 builder
// → 写参照输出 JSON。每个 (dbfId, locale) 一行：{ dbfId, locale, type, result }。
//
// 用法: oracle <oracle_input.json> <oracle_output.json> [gameRoot]
//   gameRoot 默认 D:\game\Hearthstone（GameStrings 真加载链读 Strings/<locale>/*.txt）

using System;
using System.Collections.Generic;
using System.IO;
using System.Text.Json;
using System.Text.Json.Serialization;

class OracleInput
{
    [JsonPropertyName("version_id")] public int VersionId { get; set; }
    [JsonPropertyName("version_name")] public string VersionName { get; set; }
    [JsonPropertyName("locales")] public List<string> Locales { get; set; }
    [JsonPropertyName("cards")] public Dictionary<string, OracleCard> Cards { get; set; }
    [JsonPropertyName("targets")] public List<OracleTarget> Targets { get; set; }
    [JsonPropertyName("keywordText")] public List<OracleKeywordText> KeywordText { get; set; }
}

class OracleKeywordText
{
    [JsonPropertyName("tag")] public int Tag { get; set; }
    [JsonPropertyName("name")] public Dictionary<string, string> Name { get; set; }
    [JsonPropertyName("text")] public Dictionary<string, string> Text { get; set; }
    [JsonPropertyName("refText")] public Dictionary<string, string> RefText { get; set; }
}

class OracleCard
{
    [JsonPropertyName("name")] public Dictionary<string, string> Name { get; set; }
    [JsonPropertyName("textInHand")] public Dictionary<string, string> TextInHand { get; set; }
    [JsonPropertyName("targetArrowText")] public Dictionary<string, string> TargetArrowText { get; set; }
}

class OracleTarget
{
    [JsonPropertyName("dbfId")] public int DbfId { get; set; }
    [JsonPropertyName("type")] public int Type { get; set; }
    [JsonPropertyName("noteMiniGuid")] public string NoteMiniGuid { get; set; }
    [JsonPropertyName("tags")] public Dictionary<string, int> Tags { get; set; }
}

class Program
{
    static DbfLocValue ToLocValue(Dictionary<string, string> dict)
    {
        var lv = new DbfLocValue();
        if (dict == null) return lv;
        foreach (var kv in dict)
        {
            if (Enum.TryParse<Locale>(kv.Key, out var loc))
                lv.SetString(loc, kv.Value ?? "");
        }
        return lv;
    }

    static void Main(string[] args)
    {
        if (args.Length < 2)
        {
            Console.Error.WriteLine("usage: oracle <input.json> <output.json> [gameRoot]");
            Environment.Exit(2);
        }
        var inputPath = args[0];
        var outputPath = args[1];
        PlatformFilePaths.GameRoot = args.Length > 2 ? args[2] : @"D:\game\Hearthstone";

        Console.WriteLine($"loading {inputPath} ...");
        var input = JsonSerializer.Deserialize<OracleInput>(File.ReadAllText(inputPath));
        Console.WriteLine($"version {input.VersionId} = {input.VersionName}, cards={input.Cards.Count}, targets={input.Targets.Count}");

        // ── 注册全量卡表（引用型 builder 按 dbfId 查 Name/TextInHand）──
        var targets = new Dictionary<int, OracleTarget>();
        foreach (var t in input.Targets) targets[t.DbfId] = t;

        foreach (var kv in input.Cards)
        {
            var rec = new CardDbfRecord
            {
                DbfId = int.Parse(kv.Key),
                Name = ToLocValue(kv.Value.Name),
                TextInHand = ToLocValue(kv.Value.TextInHand),
                TargetArrowText = ToLocValue(kv.Value.TargetArrowText),
            };
            // 真字符串 cardId = noteMiniGuid（GetGameStringsKey 等按 cardId 模式分发的
            // builder 依赖它）；无 guid 的卡回退 dbfId 键
            var guid = targets.ContainsKey(rec.DbfId) && !string.IsNullOrEmpty(targets[rec.DbfId].NoteMiniGuid)
                ? targets[rec.DbfId].NoteMiniGuid : rec.DbfId.ToString();
            CardDb._byString[guid] = rec;
            CardDb._byString[rec.DbfId.ToString()] = rec;
            CardDb._byDbf[rec.DbfId] = rec;
        }
        Console.WriteLine("GameDbf registered");

        if (input.KeywordText != null)
        {
            foreach (var kw in input.KeywordText)
                GameDbf.KeywordText.Records.Add(new KeywordTextDbfRecord
                {
                    Tag = kw.Tag,
                    Name = ToLocValue(kw.Name),
                    Text = ToLocValue(kw.Text),
                    RefText = ToLocValue(kw.RefText),
                });
            Console.WriteLine($"KeywordText registered: {GameDbf.KeywordText.Records.Count}");
        }

        int done = 0, errors = 0;
        using (var stream = File.Create(outputPath))
        using (var writer = new Utf8JsonWriter(stream, new JsonWriterOptions { Indented = false }))
        {
            writer.WriteStartObject();
            writer.WriteString("version_name", input.VersionName);
            writer.WriteNumber("version_id", input.VersionId);
            writer.WriteStartArray("results");

            foreach (var locName in input.Locales)
            {
                var loc = Enum.Parse<Locale>(locName);
                Localization.SetLocale(loc);
                GameStrings.ReloadAll(); // 真加载链：重读 Strings/<loc>/*.txt
                Console.WriteLine($"locale {locName}: strings reloaded");

                foreach (var t in input.Targets)
                {
                    var def = new EntityDef
                    {
                        _cardId = string.IsNullOrEmpty(t.NoteMiniGuid) ? t.DbfId.ToString() : t.NoteMiniGuid,
                    };
                    if (t.Tags != null)
                        foreach (var tag in t.Tags)
                            def.SetTag(int.Parse(tag.Key), tag.Value);

                    string result;
                    try
                    {
                        var builder = CardTextBuilderFactory.Create((Assets.Card.CardTextBuilderType)t.Type);
                        result = builder.BuildCardTextInHand(def) ?? "";
                    }
                    catch (Exception ex)
                    {
                        result = $"!EX:{ex.GetType().Name}: {ex.Message}";
                        errors++;
                    }

                    writer.WriteStartObject();
                    writer.WriteNumber("dbfId", t.DbfId);
                    writer.WriteString("locale", locName);
                    writer.WriteNumber("type", t.Type);
                    writer.WriteString("result", result);
                    writer.WriteEndObject();

                    if (++done % 100000 == 0)
                        Console.WriteLine($"  {done} rendered ({errors} errors)");
                }
            }

            writer.WriteEndArray();
            writer.WriteEndObject();
        }
        Console.WriteLine($"DONE: {done} results, {errors} exceptions -> {outputPath}");
    }
}
