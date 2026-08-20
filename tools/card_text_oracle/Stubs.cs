// Stubs.cs — oracle harness 的环境接缝层（capability seams）。
//
// 原则：builder/GameStrings/TextUtils/DbfLocValue 等**游戏逻辑源码原样编译**（src/builders、
// src/real），本文件只补它们引用的运行时环境（本地化、卡牌数据库、日志、Unity 单例等）。
// stub 的语义选择记录在实验 NOTES.md「stub 语义选择」节。

using System;
using System.Collections.Generic;
using System.Globalization;

// ═══════════════════════════════ Locale / Localization ═══════════════════════════════

public enum Locale
{
    enUS = 0, zhCN = 1, zhTW = 2, koKR = 3,
    jaJP = 4, frFR = 5, deDE = 6, ruRU = 7,
    itIT = 8, ptBR = 9, esES = 10, esMX = 11,
    plPL = 12, thTH = 13,
}

public static class Localization
{
    // 序 = 导出 JSON 的 locales 序；DbfLocValue 按 SupportedLocales.IndexOf 索引，
    // harness 按**名字**灌值（SetString(Enum.Parse<Locale>(name))），序差不会错位。
    public static readonly List<Locale> SupportedLocales = new List<Locale>
    {
        Locale.enUS, Locale.zhCN, Locale.zhTW, Locale.koKR, Locale.jaJP,
        Locale.frFR, Locale.deDE, Locale.ruRU, Locale.itIT, Locale.ptBR,
        Locale.esES, Locale.esMX, Locale.plPL, Locale.thTH,
    };

    private static Locale s_locale = Locale.zhCN;

    public static void SetLocale(Locale loc) => s_locale = loc;
    public static Locale GetLocale() => s_locale;
    public static Locale GetActualLocale() => s_locale;
    public static Locale GetActualLocale(Locale loc) => loc;
    public static string GetLocaleName() => s_locale.ToString();
    public static CultureInfo GetCultureInfo() => new CultureInfo(s_locale.ToString());
}

// ═══════════════════════════════ Entity hierarchy ═══════════════════════════════

public abstract class EntityBase
{
    protected Dictionary<int, int> _tagMap = new();
    public int GetTag(int tag) => _tagMap.TryGetValue(tag, out var v) ? v : 0;
    public int GetTag(GAME_TAG tag) => GetTag((int)tag);
    public bool HasTag(int tag) => GetTag(tag) > 0;
    public bool HasTag(GAME_TAG tag) => HasTag((int)tag);
    public void SetTag(int tag, int value) => _tagMap[tag] = value;
    public void SetTag(GAME_TAG tag, int value) => _tagMap[(int)tag] = value;
}

public class EntityDef : EntityBase
{
    public string _cardId = "";
    public string GetCardId() => _cardId;
    public int GetReferencedTag(int tag) => GetTag(tag);
    public void SetReferencedTag(int tag, int val) => SetTag(tag, val);
    public TAG_ENCHANTMENT_VISUAL GetEnchantmentBirthVisual() => TAG_ENCHANTMENT_VISUAL.INVALID;
    public TAG_ENCHANTMENT_VISUAL GetEnchantmentIdleVisual() => TAG_ENCHANTMENT_VISUAL.INVALID;
    public string GetDebugName() => "DEF:" + _cardId;
    public TAG_CLASS GetClass() => (TAG_CLASS)GetTag(GAME_TAG.CLASS);
    public string GetName() => CardTextBuilder.GetRawCardName(this);
    public bool HasValidDisplayName() => !string.IsNullOrEmpty(GetName());
    public void ClearCardTextBuilder() { }
    public override string ToString() => _cardId;
}

public class Entity : EntityBase
{
    public EntityDef GetEntityDef() => null;
    public Player GetController() => null;
    public Entity GetHero() => null;
    public string GetCardId() => "";
    public string GetName() => "";
    public bool HasValidDisplayName() => false;
    public int GetEntityId() => 0;
    public CardTextHistoryData GetCardTextHistoryData() => null;
    public CardTextBuilder GetCardTextBuilder() => new CardTextBuilder();
    public bool IsFriendlySide() => true;
    public int GetJadeGolem() => 0;
    public bool GetRealTimePoweredUp() => false;
    public bool HasCombo() => false;
    public bool IsComboActive() => false;
    public bool IsControlledByOpposingSidePlayer() => false;
    public int GetArmorBonus() => 0;
    public int GetAttackBonus() => 0;
    public int GetDamageBonus() => 0;
    public int GetDamageBonusDouble() => 0;
    public int GetHealingBonus() => 0;
    public int GetHealingDouble() => 0;
    public bool IsSpell() => false;
    public TAG_ZONE GetZone() => TAG_ZONE.PLAY;
}

public class Player : Entity
{
}

public class GameEntity : Entity
{
}

// ═══════════════════════════════ Card DB (GameDbf) ═══════════════════════════════

public class CardDbfRecord
{
    public int DbfId;
    public DbfLocValue TextInHand;
    public DbfLocValue Name;
    public DbfLocValue ShortName;
    public DbfLocValue TargetArrowText;
}

// GameStrings.GetKeywordName 用（DYNAMIC_KEYWORD builder）；数据由 harness 灌入
public class KeywordTextDbfRecord
{
    public int Tag;
    public DbfLocValue Name;
    public DbfLocValue Text;
    public DbfLocValue CollectionText;
    public DbfLocValue RefText;
}

public class KeywordTextDbfTable
{
    public readonly List<KeywordTextDbfRecord> Records = new();
    public KeywordTextDbfRecord GetRecord(Func<KeywordTextDbfRecord, bool> pred)
    {
        foreach (var r in Records) if (pred(r)) return r;
        return null;
    }
}

public class GameDbf
{
    private static GameDbf _instance;
    public static GameDbf GetIndex() => _instance ??= new GameDbf();
    public static GameDbf Card => GetIndex();
    public static KeywordTextDbfTable KeywordText = new();

    public CardDbfRecord GetCardRecord(string cardId)
        => CardDb._byString.TryGetValue(cardId ?? "", out var r) ? r : null;

    public CardDbfRecord GetRecord(int dbId)
        => CardDb._byDbf.TryGetValue(dbId, out var r) ? r : null;
}

public static class CardDb
{
    public static Dictionary<string, CardDbfRecord> _byString = new();
    public static Dictionary<int, CardDbfRecord> _byDbf = new();
}

// ═══════════════════════════════ Assets.Card.CardTextBuilderType ═══════════════════════════════

namespace Assets
{
    public static class Card
    {
        public enum CardTextBuilderType
        {
            DEFAULT, JADE_GOLEM, JADE_GOLEM_TRIGGER, MODULAR_ENTITY,
            KAZAKUS_POTION_EFFECT, PRIMORDIAL_WAND, ALTERNATE_CARD_TEXT,
            SCRIPT_DATA_NUM_1, GALAKROND_COUNTER, DECORATE,
            PLAYER_TAG_THRESHOLD, ENTITY_TAG_THRESHOLD, MULTIPLE_ENTITY_NAMES,
            GAMEPLAY_STRING, ZOMBEAST, ZOMBEAST_ENCHANTMENT,
            HIDDEN_CHOICE, INVESTIGATE, REFERENCE_CREATOR_ENTITY,
            REFERENCE_SCRIPT_DATA_NUM_1_ENTITY, REFERENCE_SCRIPT_DATA_NUM_1_NUM_2_ENTITY,
            UNDATAKAH_ENCHANT, SPELL_DAMAGE_ONLY, DRUSTVAR_HORROR,
            HIDDEN_ENTITY, SCORE_VALUE_COUNT_DOWN, SCRIPT_DATA_NUM_1_NUM_2,
            POWERED_UP, MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS,
            REFERENCE_SCRIPT_DATA_NUM_1_ENTITY_POWER, REFERENCE_SCRIPT_DATA_NUM_1_CARD_DBID,
            REFERENCE_SCRIPT_DATA_NUM_CARD_RACE, BG_QUEST,
            MULTIPLE_ALT_TEXT_SCRIPT_DATA_NUMS_REF_SDN6_CARD_DBID,
            ZILLIAX_DELUXE_3000, REFERENCE_SCRIPT_DATA_NUM_1_NUM_2_ENTITY_POWER,
            BATTLEGROUNDS_ZILLIAX, SPELL_ABSORB,
            ALT_TEXT_REFERENCE_SCRIPT_DATA_NUM_1_NUM_2_ENTITY_POWER,
            REWIND_MECHANIC_CARD_TEXT_BUILDER, BATTLEGROUNDS_TAVERN_SPELL,
            DYNAMIC_KEYWORD, REFERENCE_SCRIPT_DATA_NUM_1_CLASS, HERALD,
            ALTERNATE_CARD_TEXT_WITH_SCRIPT_DATA, BATTLEGROUNDS_DEEP_BLUES_SPELL,
            SILVER_HAND_RECRUIT, UNIVERSAL,
        }
    }
}

// ═══════════════════════════════ CardTextHistoryData subclasses ═══════════════════════════════

public class DecorateCardTextHistoryData : CardTextHistoryData
{
    public int m_cost;
    public int m_decorationProgress;
}

public class JadeGolemCardTextHistoryData : CardTextHistoryData
{
    public int m_jadeGolem;
    public bool m_wasInPlay;
}

public class SilverHandCardTextHistoryData : CardTextHistoryData
{
    public (int atk, int hp) m_currentStats;
}

// CardTextHistoryData.SetHistoryData 签名用（Entity 路径，oracle 不走）
public class HistoryInfo { }

// ═══════════════════════════════ Game subsystems（null 单例）═══════════════════════════════
// 静态卡路径不碰运行态；这些单例 Get() 一律 null，防御分支自然走"无游戏"侧。

public class GameState
{
    private static GameState _instance;
    public static GameState Get() => _instance; // 永远 null
    public Entity GetEntity(int id) => null;
    public GameEntity GetGameEntity() => null;
    public Player GetLocalSidePlayer() => null;
    public Player GetFriendlySidePlayer() => null;
    public bool IsMulliganPhase() => false;
    public bool IsMulliganPhasePending() => false;
}

public class GameMgr
{
    private static GameMgr _instance;
    public static GameMgr Get() => _instance; // null → TextUtils 跳过 ∞ 替换（静态卡语义）
    public bool IsBattlegrounds() => false;
}

public class SceneMgr
{
    public enum Mode { INVALID, LETTUCE_COLLECTION, LETTUCE_MAP }
    private static SceneMgr _instance;
    public static SceneMgr Get() => _instance;
    public Mode GetMode() => Mode.INVALID;
}

public class InputManager
{
    private static InputManager _instance;
    public static InputManager Get() => _instance;
    public void ForceRefreshTargetingArrowText() { }
}

public class UniversalInputManager
{
    private static UniversalInputManager _instance;
    public static UniversalInputManager Get() => _instance;
    public static bool UsePhoneUI => false;
    public bool IsTouchMode() => false;
}

public class CollectionManager
{
    private static CollectionManager _instance;
    public static CollectionManager Get() => _instance;
    public static List<TAG_CLASS> GetCollectionManagerClasses() => new List<TAG_CLASS>();
    public bool IsBattlegroundsHeroCard(string cardId) => false;
    public bool GetBattlegroundsHeroSkinIdForSkinCardId(int skinCardId, out int skinId) { skinId = 0; return false; }
    public bool GetBattlegroundsBaseCardIdForHeroSkinId(int skinId, out int baseHeroCardId) { baseHeroCardId = 0; return false; }
}

public class Network
{
    private static Network _instance;
    public static Network Get() => _instance;
    public bool IsInMercenaries() => false;
}

public class ZoneMgr
{
    private static ZoneMgr _instance;
    public static ZoneMgr Get() => _instance;
    public bool IsBattlegroundShoppingPhase() => false;
}

public class DefLoader
{
    private static DefLoader _instance;
    public static DefLoader Get() => _instance;
    public EntityDef GetEntityDef(int dbId) => null;
}

public class DraftManager
{
    public class DraftDeck
    {
        public System.Collections.Generic.List<TAG_CLASS> GetClasses() => new();
    }
    private static DraftManager _instance;
    public static DraftManager Get() => _instance;
    public DraftDeck GetDraftDeck() => null;
}

public class SetRotationManager
{
    private static SetRotationManager _instance;
    public static SetRotationManager Get() => _instance;
    public LocalizedString GetActiveSetRotationYearLocalizedString() => null;
}

public class HearthstoneApplication
{
    // oracle 按公开版客户端语义：IsPublic=true / IsInternal=false
    public static bool IsPublic() => true;
    public static bool IsInternal() => false;
}

public class LettuceMissionEntity { }

public class CardDef { }

public class Actor
{
    public Entity GetEntity() => null;
    public void UpdatePowersText() { }
    public void UpdateTextComponents() { }
}

public class Card
{
    public Entity GetEntity() => new Entity();
    public Actor GetActor() => new Actor();
}

public class AlertPopup { }

public static class GameUtils
{
    public const int INFINTY_THRESHOLD = 1000000; // 游戏常量（TextUtils ∞ 替换阈值；GameMgr=null 时本就走不到）
    public static int TranslateCardIdToDbId(string cardId)
        => int.TryParse(cardId, out var id) ? id : 0;
}

// AltText(38) Entity 路径专用（oracle 不走），passthrough
public static class UberText
{
    public static string RemoveMarkupAndCollapseWhitespaces(string text,
        bool replaceCarriageReturnWithBreakHint = false, bool preserveBreakHint = false,
        bool preserveBold = false) => text;
}

// ═══════════════════════════════ Platform / job / logging ═══════════════════════════════

public static class PlatformFilePaths
{
    // harness 注入游戏根目录；GetAssetPath("Strings/<locale>/X.txt") → 真文件
    public static string GameRoot = ".";
    public static string GetAssetPath(string relativePath, bool useAssetBundleFolder = true)
        => System.IO.Path.Combine(GameRoot, relativePath.Replace('/', System.IO.Path.DirectorySeparatorChar));
}

// GameStrings.Job_* 用（异步加载路径，oracle 同步跑不到，仅满足编译）
namespace Blizzard.T5.Jobs
{
    using System.Collections.Generic;
    public interface IAsyncJobResult { }
    public class JobDefinition : IAsyncJobResult
    {
        public JobDefinition(string name, IEnumerator<IAsyncJobResult> job) { }
    }
    public class JobResultCollection : IAsyncJobResult
    {
        public void Add(IAsyncJobResult result) { }
    }
}

// GameStrings/Global 引用的工具类（TryParseInt/TryGetEnum，渲染路径不触碰）
namespace Blizzard.T5.Core.Utils
{
    using System;

    public static class GeneralUtils
    {
        public static bool TryParseInt(string s, out int value) => int.TryParse(s, out value);
    }

    public static class EnumUtils
    {
        public static bool TryGetEnum<T>(string value, out T outVal) where T : struct
            => Enum.TryParse(value, out outVal);
    }
}

// GameStrings s_formatNames（炉石赛制名，渲染路径不触碰）
public enum FormatType { UNKNOWN, FT_STANDARD, FT_CLASSIC, FT_WILD }

// GameStrings.FormatStringWithPlurals（未调用）
public class LocalizedString
{
    public string Key;
    public List<LocalizedStringValue> Values;
}

public class LocalizedStringValue
{
    public int Locale;
    public string Value;
}

public class Map<K, V> : Dictionary<K, V> { }

// GameStringTable 加载告警用
public static class Error
{
    public static void AddDevWarningNonRepeating(string title, string message, params object[] args) { }
}

// 真源 using 的空命名空间占位（无实际成员引用）
namespace Hearthstone.Util { internal class _OraclePlaceholder { } }
namespace PegasusShared { internal class _OraclePlaceholder { } }

// Log — 各真实源引用的日志面
public static class Log
{
    public class AllClass
    {
        public void Print(string fmt, params object[] args) { }
        public void PrintWarning(string fmt, params object[] args) { }
        public void PrintError(string fmt, params object[] args) { }
    }
    public static AllClass All = new();

    public class GameplayClass
    {
        public void Print(string fmt, params object[] args) { }
        public void PrintWarning(string fmt, params object[] args) { }
        public void PrintError(string fmt, params object[] args) { }
    }
    public static GameplayClass Gameplay = new();

    public class ErrorReporterClass
    {
        public void ReportDevOnly(string msg) { }
        public void PrintWarning(string fmt, params object[] args) { }
    }
    public static ErrorReporterClass ErrorReporter = new();

    public class PerformanceClass
    {
        public void Print(string msg) { }
        public void Print(string fmt, params object[] args) { }
    }
    public static PerformanceClass Performance = new();

    public class TextUtilsClass
    {
        public void PrintException(Exception ex, string msg) { }
        public void PrintError(string msg) { }
    }
    public static TextUtilsClass TextUtils = new();

    public class DownloaderClass
    {
        public void PrintDebug(string fmt, params object[] args) { }
    }
    public static DownloaderClass Downloader = new();
}

// Debug/Time 全局唯一（真源无 using UnityEngine 的文件也能解析；有 using 的文件
// 全局名优先于 using 导入，不会歧义）
public static class Debug
{
    public static void Log(object msg) { }
    public static void LogWarning(object msg) => Console.WriteLine("[Warn] " + msg);
    public static void LogWarningFormat(string fmt, params object[] args) => Console.WriteLine("[Warn] " + fmt, args);
    public static void LogError(object msg) => Console.WriteLine("[Error] " + msg);
    public static void LogErrorFormat(string fmt, params object[] args) => Console.WriteLine("[Error] " + fmt, args);
}

public static class Time
{
    public static float realtimeSinceStartup => 0f;
}

// ═══════════════════════════════ UnityEngine 命名空间接缝 ═══════════════════════════════

namespace UnityEngine
{
    public class SerializeFieldAttribute : Attribute { }

    public static class Random
    {
        public static int Range(int minInclusive, int maxExclusive) => minInclusive;
    }

    public static class Mathf
    {
        public static int Clamp(int v, int min, int max) => v < min ? min : (v > max ? max : v);
        public static int Min(int a, int b) => a < b ? a : b;
        public static int Max(int a, int b) => a > b ? a : b;
    }
}
