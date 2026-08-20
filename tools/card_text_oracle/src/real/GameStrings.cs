using System;
using System.Collections.Generic;
using System.Linq;
using System.Text;
using System.Text.RegularExpressions;
using Assets;
using Blizzard.T5.Core;
using Blizzard.T5.Core.Utils;
using Blizzard.T5.Jobs;
using Hearthstone.Util;
using PegasusShared;
using UnityEngine;

public class GameStrings
{
	public class PluralNumber
	{
		public int m_index;

		public int m_number;

		public bool m_useForOnlyThisIndex;
	}

	public const string s_UnknownName = "UNKNOWN";

	private static Map<Global.GameStringCategory, GameStringTable> s_tables = new Map<Global.GameStringCategory, GameStringTable>();

	private static readonly char[] LANGUAGE_RULE_ARG_DELIMITERS = new char[1] { ',' };

	private static List<Global.GameStringCategory> s_nativeGameStringCatetories = new List<Global.GameStringCategory>
	{
		Global.GameStringCategory.GLOBAL,
		Global.GameStringCategory.GLUE,
		Global.GameStringCategory.TUTORIAL,
		Global.GameStringCategory.GAMEPLAY,
		Global.GameStringCategory.PRESENCE
	};

	private const string NUMBER_PATTERN = "(?<!\\/)(?:[0-9]+,)*[0-9]+(?!\\/)";

	private const string NUMBER_PATTERN_ALT = "(?<!\\/)(?:[0-9]+,)*[0-9]+";

	private const string SKIPPABLE_KOREAN_CHARACTERS = ")}]:;?/*&^!~`/\\|_'\"";

	private const int KOREAN_NO_JONGSEONG = 51060;

	private const int KOREAN_JONGSEONG = 50689;

	private const int KOREAN_RIEUL_JONGSEONG = 51068;

	public static Map<TAG_CLASS, string> s_classNames = new Map<TAG_CLASS, string>
	{
		{
			TAG_CLASS.DEATHKNIGHT,
			"GLOBAL_CLASS_DEATHKNIGHT"
		},
		{
			TAG_CLASS.DRUID,
			"GLOBAL_CLASS_DRUID"
		},
		{
			TAG_CLASS.HUNTER,
			"GLOBAL_CLASS_HUNTER"
		},
		{
			TAG_CLASS.MAGE,
			"GLOBAL_CLASS_MAGE"
		},
		{
			TAG_CLASS.PALADIN,
			"GLOBAL_CLASS_PALADIN"
		},
		{
			TAG_CLASS.PRIEST,
			"GLOBAL_CLASS_PRIEST"
		},
		{
			TAG_CLASS.ROGUE,
			"GLOBAL_CLASS_ROGUE"
		},
		{
			TAG_CLASS.SHAMAN,
			"GLOBAL_CLASS_SHAMAN"
		},
		{
			TAG_CLASS.WARLOCK,
			"GLOBAL_CLASS_WARLOCK"
		},
		{
			TAG_CLASS.WARRIOR,
			"GLOBAL_CLASS_WARRIOR"
		},
		{
			TAG_CLASS.DEMONHUNTER,
			"GLOBAL_CLASS_DEMONHUNTER"
		},
		{
			TAG_CLASS.NEUTRAL,
			"GLOBAL_CLASS_NEUTRAL"
		}
	};

	public static Map<TAG_RACE, string> s_raceNames = new Map<TAG_RACE, string>
	{
		{
			TAG_RACE.BLOODELF,
			"GLOBAL_RACE_BLOODELF"
		},
		{
			TAG_RACE.DRAENEI,
			"GLOBAL_RACE_DRAENEI"
		},
		{
			TAG_RACE.DWARF,
			"GLOBAL_RACE_DWARF"
		},
		{
			TAG_RACE.GNOME,
			"GLOBAL_RACE_GNOME"
		},
		{
			TAG_RACE.GOBLIN,
			"GLOBAL_RACE_GOBLIN"
		},
		{
			TAG_RACE.HUMAN,
			"GLOBAL_RACE_HUMAN"
		},
		{
			TAG_RACE.NIGHTELF,
			"GLOBAL_RACE_NIGHTELF"
		},
		{
			TAG_RACE.ORC,
			"GLOBAL_RACE_ORC"
		},
		{
			TAG_RACE.TAUREN,
			"GLOBAL_RACE_TAUREN"
		},
		{
			TAG_RACE.TROLL,
			"GLOBAL_RACE_TROLL"
		},
		{
			TAG_RACE.UNDEAD,
			"GLOBAL_RACE_UNDEAD"
		},
		{
			TAG_RACE.WORGEN,
			"GLOBAL_RACE_WORGEN"
		},
		{
			TAG_RACE.MURLOC,
			"GLOBAL_RACE_MURLOC"
		},
		{
			TAG_RACE.DEMON,
			"GLOBAL_RACE_DEMON"
		},
		{
			TAG_RACE.SCOURGE,
			"GLOBAL_RACE_SCOURGE"
		},
		{
			TAG_RACE.MECHANICAL,
			"GLOBAL_RACE_MECHANICAL"
		},
		{
			TAG_RACE.ELEMENTAL,
			"GLOBAL_RACE_ELEMENTAL"
		},
		{
			TAG_RACE.OGRE,
			"GLOBAL_RACE_OGRE"
		},
		{
			TAG_RACE.BEAST,
			"GLOBAL_RACE_PET"
		},
		{
			TAG_RACE.TOTEM,
			"GLOBAL_RACE_TOTEM"
		},
		{
			TAG_RACE.NERUBIAN,
			"GLOBAL_RACE_NERUBIAN"
		},
		{
			TAG_RACE.PIRATE,
			"GLOBAL_RACE_PIRATE"
		},
		{
			TAG_RACE.DRAGON,
			"GLOBAL_RACE_DRAGON"
		},
		{
			TAG_RACE.ALL,
			"GLOBAL_RACE_ALL"
		},
		{
			TAG_RACE.EGG,
			"GLOBAL_RACE_EGG"
		},
		{
			TAG_RACE.QUILBOAR,
			"GLOBAL_RACE_QUILBOAR"
		},
		{
			TAG_RACE.CENTAUR,
			"GLOBAL_RACE_CENTAUR"
		},
		{
			TAG_RACE.FURBOLG,
			"GLOBAL_RACE_FURBOLG"
		},
		{
			TAG_RACE.HIGHELF,
			"GLOBAL_RACE_HIGHELF"
		},
		{
			TAG_RACE.TREANT,
			"GLOBAL_RACE_TREANT"
		},
		{
			TAG_RACE.OWLKIN,
			"GLOBAL_RACE_OWLKIN"
		},
		{
			TAG_RACE.HALFORC,
			"GLOBAL_RACE_HALFORC"
		},
		{
			TAG_RACE.LOCK,
			"GLOBAL_RACE_LOCK"
		},
		{
			TAG_RACE.NAGA,
			"GLOBAL_RACE_NAGA"
		},
		{
			TAG_RACE.OLDGOD,
			"GLOBAL_RACE_OLDGOD"
		},
		{
			TAG_RACE.PANDAREN,
			"GLOBAL_RACE_PANDAREN"
		},
		{
			TAG_RACE.GRONN,
			"GLOBAL_RACE_GRONN"
		},
		{
			TAG_RACE.CELESTIAL,
			"GLOBAL_RACE_CELESTIAL"
		},
		{
			TAG_RACE.GNOLL,
			"GLOBAL_RACE_GNOLL"
		},
		{
			TAG_RACE.GOLEM,
			"GLOBAL_RACE_GOLEM"
		},
		{
			TAG_RACE.HARPY,
			"GLOBAL_RACE_HARPY"
		},
		{
			TAG_RACE.VULPERA,
			"GLOBAL_RACE_VULPERA"
		}
	};

	public static Map<TAG_RACE, string> s_raceNamesBattlegrounds = new Map<TAG_RACE, string>
	{
		{
			TAG_RACE.BLOODELF,
			"GLOBAL_RACE_BLOODELF_BATTLEGROUNDS"
		},
		{
			TAG_RACE.DRAENEI,
			"GLOBAL_RACE_DRAENEI_BATTLEGROUNDS"
		},
		{
			TAG_RACE.DWARF,
			"GLOBAL_RACE_DWARF_BATTLEGROUNDS"
		},
		{
			TAG_RACE.GNOME,
			"GLOBAL_RACE_GNOME_BATTLEGROUNDS"
		},
		{
			TAG_RACE.GOBLIN,
			"GLOBAL_RACE_GOBLIN_BATTLEGROUNDS"
		},
		{
			TAG_RACE.HUMAN,
			"GLOBAL_RACE_HUMAN_BATTLEGROUNDS"
		},
		{
			TAG_RACE.NIGHTELF,
			"GLOBAL_RACE_NIGHTELF_BATTLEGROUNDS"
		},
		{
			TAG_RACE.ORC,
			"GLOBAL_RACE_ORC_BATTLEGROUNDS"
		},
		{
			TAG_RACE.TAUREN,
			"GLOBAL_RACE_TAUREN_BATTLEGROUNDS"
		},
		{
			TAG_RACE.TROLL,
			"GLOBAL_RACE_TROLL_BATTLEGROUNDS"
		},
		{
			TAG_RACE.UNDEAD,
			"GLOBAL_RACE_UNDEAD_BATTLEGROUNDS"
		},
		{
			TAG_RACE.WORGEN,
			"GLOBAL_RACE_WORGEN_BATTLEGROUNDS"
		},
		{
			TAG_RACE.MURLOC,
			"GLOBAL_RACE_MURLOC_BATTLEGROUNDS"
		},
		{
			TAG_RACE.DEMON,
			"GLOBAL_RACE_DEMON_BATTLEGROUNDS"
		},
		{
			TAG_RACE.SCOURGE,
			"GLOBAL_RACE_SCOURGE_BATTLEGROUNDS"
		},
		{
			TAG_RACE.MECHANICAL,
			"GLOBAL_RACE_MECHANICAL_BATTLEGROUNDS"
		},
		{
			TAG_RACE.ELEMENTAL,
			"GLOBAL_RACE_ELEMENTAL_BATTLEGROUNDS"
		},
		{
			TAG_RACE.OGRE,
			"GLOBAL_RACE_OGRE_BATTLEGROUNDS"
		},
		{
			TAG_RACE.BEAST,
			"GLOBAL_RACE_PET_BATTLEGROUNDS"
		},
		{
			TAG_RACE.TOTEM,
			"GLOBAL_RACE_TOTEM_BATTLEGROUNDS"
		},
		{
			TAG_RACE.NERUBIAN,
			"GLOBAL_RACE_NERUBIAN_BATTLEGROUNDS"
		},
		{
			TAG_RACE.PIRATE,
			"GLOBAL_RACE_PIRATE_BATTLEGROUNDS"
		},
		{
			TAG_RACE.DRAGON,
			"GLOBAL_RACE_DRAGON_BATTLEGROUNDS"
		},
		{
			TAG_RACE.ALL,
			"GLOBAL_RACE_ALL_BATTLEGROUNDS"
		},
		{
			TAG_RACE.EGG,
			"GLOBAL_RACE_EGG_BATTLEGROUNDS"
		},
		{
			TAG_RACE.NAGA,
			"GLOBAL_RACE_NAGA_BATTLEGROUNDS"
		},
		{
			TAG_RACE.QUILBOAR,
			"GLOBAL_RACE_QUILBOARS_BATTLEGROUNDS"
		}
	};

	public static Map<TAG_RARITY, string> s_rarityNames = new Map<TAG_RARITY, string>
	{
		{
			TAG_RARITY.COMMON,
			"GLOBAL_RARITY_COMMON"
		},
		{
			TAG_RARITY.EPIC,
			"GLOBAL_RARITY_EPIC"
		},
		{
			TAG_RARITY.LEGENDARY,
			"GLOBAL_RARITY_LEGENDARY"
		},
		{
			TAG_RARITY.RARE,
			"GLOBAL_RARITY_RARE"
		},
		{
			TAG_RARITY.FREE,
			"GLOBAL_RARITY_FREE"
		}
	};

	public static Map<TAG_PREMIUM, string> s_premiumNames = new Map<TAG_PREMIUM, string>
	{
		{
			TAG_PREMIUM.NORMAL,
			"GLOBAL_COLLECTION_NORMAL"
		},
		{
			TAG_PREMIUM.GOLDEN,
			"GLOBAL_COLLECTION_GOLDEN"
		},
		{
			TAG_PREMIUM.DIAMOND,
			"GLOBAL_COLLECTION_DIAMOND"
		},
		{
			TAG_PREMIUM.SIGNATURE,
			"GLOBAL_COLLECTION_SIGNATURE"
		}
	};

	public static Map<TAG_CARD_SET, string> s_cardSetNames = new Map<TAG_CARD_SET, string>
	{
		{
			TAG_CARD_SET.BASIC,
			"GLOBAL_CARD_SET_BASIC"
		},
		{
			TAG_CARD_SET.EXPERT1,
			"GLOBAL_CARD_SET_EXPERT1"
		},
		{
			TAG_CARD_SET.HOF,
			"GLOBAL_CARD_SET_HOF"
		},
		{
			TAG_CARD_SET.PROMO,
			"GLOBAL_CARD_SET_PROMO"
		},
		{
			TAG_CARD_SET.FP1,
			"GLOBAL_CARD_SET_NAXX"
		},
		{
			TAG_CARD_SET.PE1,
			"GLOBAL_CARD_SET_GVG"
		},
		{
			TAG_CARD_SET.BRM,
			"GLOBAL_CARD_SET_BRM"
		},
		{
			TAG_CARD_SET.TGT,
			"GLOBAL_CARD_SET_TGT"
		},
		{
			TAG_CARD_SET.LOE,
			"GLOBAL_CARD_SET_LOE"
		},
		{
			TAG_CARD_SET.OG,
			"GLOBAL_CARD_SET_OG"
		},
		{
			TAG_CARD_SET.OG_RESERVE,
			"GLOBAL_CARD_SET_OG_RESERVE"
		},
		{
			TAG_CARD_SET.SLUSH,
			"GLOBAL_CARD_SET_DEBUG"
		},
		{
			TAG_CARD_SET.KARA,
			"GLOBAL_CARD_SET_KARA"
		},
		{
			TAG_CARD_SET.KARA_RESERVE,
			"GLOBAL_CARD_SET_KARA_RESERVE"
		},
		{
			TAG_CARD_SET.GANGS,
			"GLOBAL_CARD_SET_GANGS"
		},
		{
			TAG_CARD_SET.GANGS_RESERVE,
			"GLOBAL_CARD_SET_GANGS_RESERVE"
		},
		{
			TAG_CARD_SET.UNGORO,
			"GLOBAL_CARD_SET_UNGORO"
		},
		{
			TAG_CARD_SET.ICECROWN,
			"GLOBAL_CARD_SET_ICECROWN"
		},
		{
			TAG_CARD_SET.LOOTAPALOOZA,
			"GLOBAL_CARD_SET_LOOTAPALOOZA"
		},
		{
			TAG_CARD_SET.GILNEAS,
			"GLOBAL_CARD_SET_GILNEAS"
		},
		{
			TAG_CARD_SET.BOOMSDAY,
			"GLOBAL_CARD_SET_BOOMSDAY"
		},
		{
			TAG_CARD_SET.TROLL,
			"GLOBAL_CARD_SET_TROLL"
		},
		{
			TAG_CARD_SET.DALARAN,
			"GLOBAL_CARD_SET_DALARAN"
		},
		{
			TAG_CARD_SET.ULDUM,
			"GLOBAL_CARD_SET_ULDUM"
		},
		{
			TAG_CARD_SET.WILD_EVENT,
			"GLOBAL_CARD_SET_WILD_EVENT"
		},
		{
			TAG_CARD_SET.DRAGONS,
			"GLOBAL_CARD_SET_DRG"
		},
		{
			TAG_CARD_SET.YEAR_OF_THE_DRAGON,
			"GLOBAL_CARD_SET_YOD"
		},
		{
			TAG_CARD_SET.BLACK_TEMPLE,
			"GLOBAL_CARD_SET_BT"
		},
		{
			TAG_CARD_SET.DEMON_HUNTER_INITIATE,
			"GLOBAL_CARD_SET_DHI"
		},
		{
			TAG_CARD_SET.SCHOLOMANCE,
			"GLOBAL_CARD_SET_SCH"
		},
		{
			TAG_CARD_SET.DARKMOON_FAIRE,
			"GLOBAL_CARD_SET_DMF"
		},
		{
			TAG_CARD_SET.THE_BARRENS,
			"GLOBAL_CARD_SET_BAR"
		},
		{
			TAG_CARD_SET.LEGACY,
			"GLOBAL_CARD_SET_LEGACY"
		},
		{
			TAG_CARD_SET.CORE,
			"GLOBAL_CARD_SET_CORE"
		},
		{
			TAG_CARD_SET.VANILLA,
			"GLOBAL_CARD_SET_VANILLA"
		},
		{
			TAG_CARD_SET.STORMWIND,
			"GLOBAL_CARD_SET_SW"
		},
		{
			TAG_CARD_SET.ALTERAC_VALLEY,
			"GLOBAL_CARD_SET_AV"
		},
		{
			TAG_CARD_SET.THE_SUNKEN_CITY,
			"GLOBAL_CARD_SET_TSC"
		},
		{
			TAG_CARD_SET.REVENDRETH,
			"GLOBAL_CARD_SET_REV"
		},
		{
			TAG_CARD_SET.RETURN_OF_THE_LICH_KING,
			"GLOBAL_CARD_SET_RLK"
		},
		{
			TAG_CARD_SET.PATH_OF_ARTHAS,
			"GLOBAL_CARD_SET_PA"
		},
		{
			TAG_CARD_SET.BATTLE_OF_THE_BANDS,
			"GLOBAL_CARD_SET_ETC"
		},
		{
			TAG_CARD_SET.TITANS,
			"GLOBAL_CARD_SET_TTN"
		},
		{
			TAG_CARD_SET.WONDERS,
			"GLOBAL_CARD_SET_WON"
		},
		{
			TAG_CARD_SET.WILD_WEST,
			"GLOBAL_CARD_SET_WST"
		},
		{
			TAG_CARD_SET.WHIZBANGS_WORKSHOP,
			"GLOBAL_CARD_SET_TOY"
		},
		{
			TAG_CARD_SET.TUTORIAL,
			"GLOBAL_CARD_SET_TUT"
		},
		{
			TAG_CARD_SET.EVENT,
			"GLOBAL_CARD_SET_EVE"
		},
		{
			TAG_CARD_SET.CORE_HIDDEN,
			"GLOBAL_CARD_SET_CORE_HIDDEN"
		},
		{
			TAG_CARD_SET.ISLAND_VACATION,
			"GLOBAL_CARD_SET_VAC"
		},
		{
			TAG_CARD_SET.SPACE,
			"GLOBAL_CARD_SET_GDB"
		},
		{
			TAG_CARD_SET.EMERALD_DREAM,
			"GLOBAL_CARD_SET_EDR"
		},
		{
			TAG_CARD_SET.THE_LOST_CITY,
			"GLOBAL_CARD_SET_TLC"
		},
		{
			TAG_CARD_SET.PET,
			"GLOBAL_CARD_SET_PET"
		},
		{
			TAG_CARD_SET.TIME_TRAVEL,
			"GLOBAL_CARD_SET_TIME"
		},
		{
			TAG_CARD_SET.CATACLYSM,
			"GLOBAL_CARD_SET_CATA"
		},
		{
			TAG_CARD_SET.ESCAPEFROM_VIOLET_HOLD,
			"GLOBAL_CARD_SET_JAIL"
		}
	};

	public static Map<TAG_CARD_SET, string> s_cardSetNamesShortened = new Map<TAG_CARD_SET, string>
	{
		{
			TAG_CARD_SET.BASIC,
			"GLOBAL_CARD_SET_BASIC"
		},
		{
			TAG_CARD_SET.EXPERT1,
			"GLOBAL_CARD_SET_EXPERT1"
		},
		{
			TAG_CARD_SET.HOF,
			"GLOBAL_CARD_SET_HOF"
		},
		{
			TAG_CARD_SET.PROMO,
			"GLOBAL_CARD_SET_PROMO"
		},
		{
			TAG_CARD_SET.FP1,
			"GLOBAL_CARD_SET_NAXX"
		},
		{
			TAG_CARD_SET.PE1,
			"GLOBAL_CARD_SET_GVG"
		},
		{
			TAG_CARD_SET.BRM,
			"GLOBAL_CARD_SET_BRM"
		},
		{
			TAG_CARD_SET.TGT,
			"GLOBAL_CARD_SET_TGT_SHORT"
		},
		{
			TAG_CARD_SET.LOE,
			"GLOBAL_CARD_SET_LOE_SHORT"
		},
		{
			TAG_CARD_SET.OG,
			"GLOBAL_CARD_SET_OG_SHORT"
		},
		{
			TAG_CARD_SET.OG_RESERVE,
			"GLOBAL_CARD_SET_OG_RESERVE"
		},
		{
			TAG_CARD_SET.SLUSH,
			"GLOBAL_CARD_SET_DEBUG"
		},
		{
			TAG_CARD_SET.KARA,
			"GLOBAL_CARD_SET_KARA_SHORT"
		},
		{
			TAG_CARD_SET.KARA_RESERVE,
			"GLOBAL_CARD_SET_KARA_RESERVE"
		},
		{
			TAG_CARD_SET.GANGS,
			"GLOBAL_CARD_SET_GANGS_SHORT"
		},
		{
			TAG_CARD_SET.GANGS_RESERVE,
			"GLOBAL_CARD_SET_GANGS_RESERVE"
		},
		{
			TAG_CARD_SET.UNGORO,
			"GLOBAL_CARD_SET_UNGORO_SHORT"
		},
		{
			TAG_CARD_SET.ICECROWN,
			"GLOBAL_CARD_SET_ICECROWN_SHORT"
		},
		{
			TAG_CARD_SET.LOOTAPALOOZA,
			"GLOBAL_CARD_SET_LOOTAPALOOZA_SHORT"
		},
		{
			TAG_CARD_SET.GILNEAS,
			"GLOBAL_CARD_SET_GILNEAS_SHORT"
		},
		{
			TAG_CARD_SET.BOOMSDAY,
			"GLOBAL_CARD_SET_BOOMSDAY_SHORT"
		},
		{
			TAG_CARD_SET.TROLL,
			"GLOBAL_CARD_SET_TROLL_SHORT"
		},
		{
			TAG_CARD_SET.DALARAN,
			"GLOBAL_CARD_SET_DALARAN_SHORT"
		},
		{
			TAG_CARD_SET.ULDUM,
			"GLOBAL_CARD_SET_ULDUM_SHORT"
		},
		{
			TAG_CARD_SET.WILD_EVENT,
			"GLOBAL_CARD_SET_WILD_EVENT_SHORT"
		},
		{
			TAG_CARD_SET.DRAGONS,
			"GLOBAL_CARD_SET_DRG_SHORT"
		},
		{
			TAG_CARD_SET.YEAR_OF_THE_DRAGON,
			"GLOBAL_CARD_SET_YOD_SHORT"
		},
		{
			TAG_CARD_SET.BLACK_TEMPLE,
			"GLOBAL_CARD_SET_BT_SHORT"
		},
		{
			TAG_CARD_SET.DEMON_HUNTER_INITIATE,
			"GLOBAL_CARD_SET_DHI_SHORT"
		},
		{
			TAG_CARD_SET.SCHOLOMANCE,
			"GLOBAL_CARD_SET_SCH_SHORT"
		},
		{
			TAG_CARD_SET.DARKMOON_FAIRE,
			"GLOBAL_CARD_SET_DMF_SHORT"
		},
		{
			TAG_CARD_SET.THE_BARRENS,
			"GLOBAL_CARD_SET_BAR_SHORT"
		},
		{
			TAG_CARD_SET.LEGACY,
			"GLOBAL_CARD_SET_LEGACY_SHORT"
		},
		{
			TAG_CARD_SET.CORE,
			"GLOBAL_CARD_SET_CORE_SHORT"
		},
		{
			TAG_CARD_SET.VANILLA,
			"GLOBAL_CARD_SET_VANILLA_FORMAT_SHORT"
		},
		{
			TAG_CARD_SET.STORMWIND,
			"GLOBAL_CARD_SET_SW_SHORT"
		},
		{
			TAG_CARD_SET.ALTERAC_VALLEY,
			"GLOBAL_CARD_SET_AV_SHORT"
		},
		{
			TAG_CARD_SET.THE_SUNKEN_CITY,
			"GLOBAL_CARD_SET_TSC_SHORT"
		},
		{
			TAG_CARD_SET.REVENDRETH,
			"GLOBAL_CARD_SET_REV_SHORT"
		},
		{
			TAG_CARD_SET.RETURN_OF_THE_LICH_KING,
			"GLOBAL_CARD_SET_RLK_SHORT"
		},
		{
			TAG_CARD_SET.PATH_OF_ARTHAS,
			"GLOBAL_CARD_SET_PA_SHORT"
		},
		{
			TAG_CARD_SET.BATTLE_OF_THE_BANDS,
			"GLOBAL_CARD_SET_ETC_SHORT"
		},
		{
			TAG_CARD_SET.TITANS,
			"GLOBAL_CARD_SET_TTN_SHORT"
		},
		{
			TAG_CARD_SET.WONDERS,
			"GLOBAL_CARD_SET_WON_SHORT"
		},
		{
			TAG_CARD_SET.WILD_WEST,
			"GLOBAL_CARD_SET_WST_SHORT"
		},
		{
			TAG_CARD_SET.WHIZBANGS_WORKSHOP,
			"GLOBAL_CARD_SET_TOY_SHORT"
		},
		{
			TAG_CARD_SET.TUTORIAL,
			"GLOBAL_CARD_SET_TUT_SHORT"
		},
		{
			TAG_CARD_SET.EVENT,
			"GLOBAL_CARD_SET_EVE_SHORT"
		},
		{
			TAG_CARD_SET.ISLAND_VACATION,
			"GLOBAL_CARD_SET_VAC_SHORT"
		},
		{
			TAG_CARD_SET.SPACE,
			"GLOBAL_CARD_SET_GDB_SHORT"
		},
		{
			TAG_CARD_SET.EMERALD_DREAM,
			"GLOBAL_CARD_SET_EDR_SHORT"
		},
		{
			TAG_CARD_SET.THE_LOST_CITY,
			"GLOBAL_CARD_SET_TLC_SHORT"
		},
		{
			TAG_CARD_SET.PET,
			"GLOBAL_CARD_SET_PET_SHORT"
		},
		{
			TAG_CARD_SET.TIME_TRAVEL,
			"GLOBAL_CARD_SET_TIME_SHORT"
		},
		{
			TAG_CARD_SET.CATACLYSM,
			"GLOBAL_CARD_SET_CATA_SHORT"
		},
		{
			TAG_CARD_SET.ESCAPEFROM_VIOLET_HOLD,
			"GLOBAL_CARD_SET_JAIL_SHORT"
		}
	};

	public static Map<TAG_CARD_SET, string> s_cardSetNamesInitials = new Map<TAG_CARD_SET, string>
	{
		{
			TAG_CARD_SET.FP1,
			"GLOBAL_CARD_SET_NAXX_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.PE1,
			"GLOBAL_CARD_SET_GVG_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.BRM,
			"GLOBAL_CARD_SET_BRM_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.TGT,
			"GLOBAL_CARD_SET_TGT_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.LOE,
			"GLOBAL_CARD_SET_LOE_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.OG,
			"GLOBAL_CARD_SET_OG_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.GANGS,
			"GLOBAL_CARD_SET_GANGS_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.LOOTAPALOOZA,
			"GLOBAL_CARD_SET_LOOTAPALOOZA_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.BOOMSDAY,
			"GLOBAL_CARD_SET_BOOMSDAY_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.TROLL,
			"GLOBAL_CARD_SET_TROLL_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.DALARAN,
			"GLOBAL_CARD_SET_DALARAN_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.ULDUM,
			"GLOBAL_CARD_SET_ULDUM_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.DRAGONS,
			"GLOBAL_CARD_SET_DRG_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.BLACK_TEMPLE,
			"GLOBAL_CARD_SET_BT_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.DEMON_HUNTER_INITIATE,
			"GLOBAL_CARD_SET_DHI_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.SCHOLOMANCE,
			"GLOBAL_CARD_SET_SCH_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.DARKMOON_FAIRE,
			"GLOBAL_CARD_SET_DMF_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.THE_BARRENS,
			"GLOBAL_CARD_SET_BAR_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.LEGACY,
			"GLOBAL_CARD_SET_LEGACY_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.CORE,
			"GLOBAL_CARD_SET_CORE_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.VANILLA,
			"GLOBAL_CARD_SET_VANILLA_FORMAT_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.STORMWIND,
			"GLOBAL_CARD_SET_SW_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.ALTERAC_VALLEY,
			"GLOBAL_CARD_SET_AV_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.THE_SUNKEN_CITY,
			"GLOBAL_CARD_SET_TSC_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.REVENDRETH,
			"GLOBAL_CARD_SET_REV_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.RETURN_OF_THE_LICH_KING,
			"GLOBAL_CARD_SET_RLK_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.PATH_OF_ARTHAS,
			"GLOBAL_CARD_SET_PA_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.BATTLE_OF_THE_BANDS,
			"GLOBAL_CARD_SET_ETC_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.TITANS,
			"GLOBAL_CARD_SET_TTN_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.WONDERS,
			"GLOBAL_CARD_SET_WON_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.WILD_WEST,
			"GLOBAL_CARD_SET_WST_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.WHIZBANGS_WORKSHOP,
			"GLOBAL_CARD_SET_TOY_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.TUTORIAL,
			"GLOBAL_CARD_SET_TUT_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.EVENT,
			"GLOBAL_CARD_SET_EVE_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.ISLAND_VACATION,
			"GLOBAL_CARD_SET_VAC_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.SPACE,
			"GLOBAL_CARD_SET_GDB_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.EMERALD_DREAM,
			"GLOBAL_CARD_SET_EDR_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.THE_LOST_CITY,
			"GLOBAL_CARD_SET_TLC_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.PET,
			"GLOBAL_CARD_SET_PET_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.TIME_TRAVEL,
			"GLOBAL_CARD_SET_TIME_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.CATACLYSM,
			"GLOBAL_CARD_SET_CATA_SEARCHABLE_SHORTHAND_NAMES"
		},
		{
			TAG_CARD_SET.ESCAPEFROM_VIOLET_HOLD,
			"GLOBAL_CARD_SET_JAIL_SEARCHABLE_SHORTHAND_NAMES"
		}
	};

	public static Map<TAG_CARD_SET, string> s_miniSetNames = new Map<TAG_CARD_SET, string>
	{
		{
			TAG_CARD_SET.DARKMOON_FAIRE,
			"GLOBAL_MINI_SET_DMF"
		},
		{
			TAG_CARD_SET.THE_BARRENS,
			"GLOBAL_MINI_SET_BAR"
		},
		{
			TAG_CARD_SET.ALTERAC_VALLEY,
			"GLOBAL_MINI_SET_ONY"
		}
	};

	public static Map<TAG_CARDTYPE, string> s_cardTypeNames = new Map<TAG_CARDTYPE, string>
	{
		{
			TAG_CARDTYPE.HERO,
			"GLOBAL_CARDTYPE_HERO"
		},
		{
			TAG_CARDTYPE.MINION,
			"GLOBAL_CARDTYPE_MINION"
		},
		{
			TAG_CARDTYPE.SPELL,
			"GLOBAL_CARDTYPE_SPELL"
		},
		{
			TAG_CARDTYPE.ENCHANTMENT,
			"GLOBAL_CARDTYPE_ENCHANTMENT"
		},
		{
			TAG_CARDTYPE.WEAPON,
			"GLOBAL_CARDTYPE_WEAPON"
		},
		{
			TAG_CARDTYPE.ITEM,
			"GLOBAL_CARDTYPE_ITEM"
		},
		{
			TAG_CARDTYPE.TOKEN,
			"GLOBAL_CARDTYPE_TOKEN"
		},
		{
			TAG_CARDTYPE.HERO_POWER,
			"GLOBAL_CARDTYPE_HEROPOWER"
		},
		{
			TAG_CARDTYPE.LOCATION,
			"GLOBAL_CARDTYPE_LOCATION"
		},
		{
			TAG_CARDTYPE.BATTLEGROUND_HERO_BUDDY,
			"GLOBAL_CARDTYPE_BACONHEROBUDDY"
		},
		{
			TAG_CARDTYPE.BATTLEGROUND_QUEST_REWARD,
			"GLOBAL_CARDTYPE_BACONQUESTREWARD"
		},
		{
			TAG_CARDTYPE.BATTLEGROUND_ANOMALY,
			"GLOBAL_CARDTYPE_ANOMALY"
		},
		{
			TAG_CARDTYPE.BATTLEGROUND_SPELL,
			"GLOBAL_CARDTYPE_SPELL"
		},
		{
			TAG_CARDTYPE.BATTLEGROUND_TRINKET,
			"GLOBAL_CARDTYPE_TRINKET"
		}
	};

	public static Map<TAG_SPELL_SCHOOL, string> s_spellSchoolNames = new Map<TAG_SPELL_SCHOOL, string>
	{
		{
			TAG_SPELL_SCHOOL.ARCANE,
			"GLOBAL_SPELL_SCHOOL_ARCANE"
		},
		{
			TAG_SPELL_SCHOOL.FIRE,
			"GLOBAL_SPELL_SCHOOL_FIRE"
		},
		{
			TAG_SPELL_SCHOOL.FROST,
			"GLOBAL_SPELL_SCHOOL_FROST"
		},
		{
			TAG_SPELL_SCHOOL.NATURE,
			"GLOBAL_SPELL_SCHOOL_NATURE"
		},
		{
			TAG_SPELL_SCHOOL.HOLY,
			"GLOBAL_SPELL_SCHOOL_HOLY"
		},
		{
			TAG_SPELL_SCHOOL.SHADOW,
			"GLOBAL_SPELL_SCHOOL_SHADOW"
		},
		{
			TAG_SPELL_SCHOOL.FEL,
			"GLOBAL_SPELL_SCHOOL_FEL"
		},
		{
			TAG_SPELL_SCHOOL.PHYSICAL_COMBAT,
			"GLOBAL_SPELL_SCHOOL_PHYSICAL_COMBAT"
		},
		{
			TAG_SPELL_SCHOOL.TAVERN,
			"GLOBAL_SPELL_SCHOOL_TAVERN"
		},
		{
			TAG_SPELL_SCHOOL.SPELLCRAFT,
			"GLOBAL_SPELL_SCHOOL_SPELLCRAFT"
		},
		{
			TAG_SPELL_SCHOOL.LESSER_TRINKET,
			"GLOBAL_SPELL_SCHOOL_LESSER_TRINKET"
		},
		{
			TAG_SPELL_SCHOOL.GREATER_TRINKET,
			"GLOBAL_SPELL_SCHOOL_GREATER_TRINKET"
		},
		{
			TAG_SPELL_SCHOOL.UPGRADE,
			"GLOBAL_SPELL_SCHOOL_UPGRADE"
		}
	};

	public static Map<FormatType, string> s_formatNames = new Map<FormatType, string>
	{
		{
			FormatType.FT_STANDARD,
			"GLOBAL_STANDARD"
		},
		{
			FormatType.FT_WILD,
			"GLOBAL_WILD"
		},
		{
			FormatType.FT_CLASSIC,
			"GLOBAL_CLASSIC"
		}
	};

	public static Map<TAG_ROLE, string> s_roleNames = new Map<TAG_ROLE, string>
	{
		{
			TAG_ROLE.FIGHTER,
			"GLOBAL_ROLE_FIGHTER"
		},
		{
			TAG_ROLE.TANK,
			"GLOBAL_ROLE_TANK"
		},
		{
			TAG_ROLE.CASTER,
			"GLOBAL_ROLE_CASTER"
		}
	};

	public static Map<TAG_LETTUCE_FACTION, string> s_mercenaryFactionNames = new Map<TAG_LETTUCE_FACTION, string>
	{
		{
			TAG_LETTUCE_FACTION.ALLIANCE,
			"GLOBAL_MERCENARY_FACTION_ALLIANCE"
		},
		{
			TAG_LETTUCE_FACTION.HORDE,
			"GLOBAL_MERCENARY_FACTION_HORDE"
		},
		{
			TAG_LETTUCE_FACTION.EMPIRE,
			"GLOBAL_MERCENARY_FACTION_EMPIRE"
		},
		{
			TAG_LETTUCE_FACTION.EXPLORER,
			"GLOBAL_MERCENARY_FACTION_EXPLORER"
		},
		{
			TAG_LETTUCE_FACTION.LEGION,
			"GLOBAL_MERCENARY_FACTION_LEGION"
		},
		{
			TAG_LETTUCE_FACTION.PIRATE,
			"GLOBAL_MERCENARY_FACTION_PIRATE"
		},
		{
			TAG_LETTUCE_FACTION.SCOURGE,
			"GLOBAL_MERCENARY_FACTION_SCOURGE"
		}
	};

	public static Map<RewardItem.UnlockableGameMode, string> s_gameModeNames = new Map<RewardItem.UnlockableGameMode, string>
	{
		{
			RewardItem.UnlockableGameMode.TAVERN_BRAWL,
			"GLOBAL_TAVERN_BRAWL"
		},
		{
			RewardItem.UnlockableGameMode.ARENA,
			"GLOBAL_ARENA"
		},
		{
			RewardItem.UnlockableGameMode.BATTLEGROUNDS,
			"GLOBAL_BATTLEGROUNDS"
		},
		{
			RewardItem.UnlockableGameMode.SOLO_ADVENTURES,
			"GLUE_ADVENTURE"
		},
		{
			RewardItem.UnlockableGameMode.MERCENARIES,
			"GLOBAL_MERCENARIES"
		}
	};

	public static Global.GameStringCategory[] NativeGameStringCatetories => s_nativeGameStringCatetories.ToArray();

	public static void LoadAll()
	{
		float realtimeSinceStartup = Time.realtimeSinceStartup;
		foreach (Global.GameStringCategory value in Enum.GetValues(typeof(Global.GameStringCategory)))
		{
			if (value != Global.GameStringCategory.INVALID)
			{
				LoadCategory(value, native: false);
			}
		}
		float realtimeSinceStartup2 = Time.realtimeSinceStartup;
		Log.Performance.Print($"Loading All GameStrings took {realtimeSinceStartup2 - realtimeSinceStartup}s)");
	}

	public static IEnumerator<IAsyncJobResult> Job_LoadAll()
	{
		JobResultCollection jobResultCollection = new JobResultCollection();
		foreach (Global.GameStringCategory value in Enum.GetValues(typeof(Global.GameStringCategory)))
		{
			if (value != Global.GameStringCategory.INVALID)
			{
				jobResultCollection.Add(CreateLoadCategoryJob(value, native: false));
			}
		}
		yield return jobResultCollection;
	}

	private static IAsyncJobResult CreateLoadCategoryJob(Global.GameStringCategory category, bool native)
	{
		return new JobDefinition($"GameStrings.LoadCategory[{category}]", Job_LoadCategory(category, native));
	}

	private static IEnumerator<IAsyncJobResult> Job_LoadCategory(Global.GameStringCategory category, bool native)
	{
		if (s_tables.ContainsKey(category))
		{
			UnloadCategory(category);
		}
		LoadCategory(category, native);
		yield break;
	}

	private static void ReloadAllInternal(bool native)
	{
		float realtimeSinceStartup = Time.realtimeSinceStartup;
		foreach (Global.GameStringCategory value in Enum.GetValues(typeof(Global.GameStringCategory)))
		{
			if (value != Global.GameStringCategory.INVALID && (!native || s_nativeGameStringCatetories.Contains(value)))
			{
				if (s_tables.ContainsKey(value))
				{
					UnloadCategory(value);
				}
				LoadCategory(value, native);
			}
		}
		float realtimeSinceStartup2 = Time.realtimeSinceStartup;
		Log.Performance.Print(string.Format("Reloading {0} GameStrings took {1}s)", native ? "Native" : "All", realtimeSinceStartup2 - realtimeSinceStartup));
	}

	public static void ReloadAll()
	{
		ReloadAllInternal(native: false);
	}

	public static void LoadNative()
	{
		ReloadAllInternal(native: true);
	}

	public static string GetAssetPath(Locale locale, string fileName, bool native = false)
	{
		if (native)
		{
			return PlatformFilePaths.GetAssetPath(string.Format("{0}/{1}/{2}", "NativeStrings", locale, fileName), useAssetBundleFolder: false);
		}
		return PlatformFilePaths.GetAssetPath(string.Format("{0}/{1}/{2}", "Strings", locale, fileName));
	}

	public static bool HasKey(string key)
	{
		return Find(key) != null;
	}

	public static string Get(string key)
	{
		if (!FindSafe(key, out var value))
		{
			return value;
		}
		return ParseLanguageRules(value);
	}

	public static string Format(string key, params object[] args)
	{
		if (!FindSafe(key, out var value))
		{
			return value;
		}
		return FormatLocalizedString(value, args);
	}

	public static string FormatLocalizedString(string text, params object[] args)
	{
		text = string.Format(Localization.GetCultureInfo(), text, args);
		text = ParseLanguageRules(text);
		return text;
	}

	public static string FormatLocalizedStringWithPlurals(string text, PluralNumber[] pluralNumbers, params object[] args)
	{
		text = string.Format(Localization.GetCultureInfo(), text, args);
		text = ParseLanguageRules(text, pluralNumbers);
		return text;
	}

	public static string FormatPlurals(string key, PluralNumber[] pluralNumbers, params object[] args)
	{
		if (!FindSafe(key, out var value))
		{
			return value;
		}
		value = string.Format(Localization.GetCultureInfo(), value, args);
		return ParseLanguageRules(value, pluralNumbers);
	}

	public static string FormatStringWithPlurals(List<LocalizedString> protoLocalized, string stringKey, params object[] optionalFormatArgs)
	{
		Locale locale = Localization.GetActualLocale();
		LocalizedString localizedString = protoLocalized.FirstOrDefault((LocalizedString s) => s.Key == stringKey);
		LocalizedStringValue localizedStringValue = null;
		if (localizedString == null)
		{
			Debug.LogWarning($"GameStrings.FormatStringWithPlurals() - localizedStr was null for string key {stringKey}");
			return null;
		}
		localizedStringValue = localizedString.Values.FirstOrDefault((LocalizedStringValue v) => v.Locale == (int)locale);
		if (localizedStringValue.Value == null)
		{
			Debug.LogWarning($"GameStrings.FormatStringWithPlurals() - localizedVal was null");
			return null;
		}
		return ParseLanguageRules(string.Format(localizedStringValue.Value, optionalFormatArgs));
	}

	public static PluralNumber[] MakePlurals(params int[] quantities)
	{
		List<PluralNumber> list = new List<PluralNumber>();
		for (int i = 0; i < quantities.Length; i++)
		{
			PluralNumber item = new PluralNumber
			{
				m_index = i,
				m_number = quantities[i]
			};
			list.Add(item);
		}
		return list.ToArray();
	}

	public static string ParseLanguageRules(string str)
	{
		str = ParseLanguageRule1(str);
		str = ParseLanguageRule4(str);
		return str;
	}

	public static string ParseLanguageRules(string str, PluralNumber[] pluralNumbers)
	{
		str = ParseLanguageRule1(str);
		str = ParseLanguageRule4(str, pluralNumbers);
		return str;
	}

	public static bool HasClassName(TAG_CLASS tag)
	{
		return s_classNames.ContainsKey(tag);
	}

	public static string GetClassName(TAG_CLASS tag)
	{
		string value = null;
		if (!s_classNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetClassesName(IList<TAG_CLASS> tags)
	{
		string value = null;
		for (int i = 0; i < tags.Count; i++)
		{
			TAG_CLASS key = tags[i];
			value += (s_classNames.TryGetValue(key, out value) ? Get(value) : "UNKNOWN");
			if (i != tags.Count - 1)
			{
				value += "/";
			}
		}
		return value;
	}

	public static string GetClassesNameComma(IList<TAG_CLASS> tags)
	{
		string value = null;
		for (int i = 0; i < tags.Count; i++)
		{
			TAG_CLASS key = tags[i];
			value += (s_classNames.TryGetValue(key, out value) ? Get(value) : "UNKNOWN");
			if (i != tags.Count - 1)
			{
				value += ", ";
			}
		}
		return value;
	}

	public static string GetClassNameKey(TAG_CLASS tag)
	{
		string value = null;
		if (!s_classNames.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static string GetRoleName(TAG_ROLE tag)
	{
		string value = null;
		if (!s_roleNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetRoleNameKey(TAG_ROLE tag)
	{
		string value = null;
		if (!s_roleNames.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	private static KeywordTextDbfRecord GetKeywordTextRecord(GAME_TAG tag)
	{
		return GameDbf.KeywordText.GetRecord((KeywordTextDbfRecord r) => r.Tag == (int)tag);
	}

	public static bool HasKeywordName(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || string.IsNullOrEmpty(keywordTextRecord.Name))
		{
			return false;
		}
		return true;
	}

	public static string GetKeywordName(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.Name == null)
		{
			return "UNKNOWN";
		}
		return Get(GetModeSpecificKey(keywordTextRecord.Name));
	}

	public static bool HasKeywordText(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || string.IsNullOrEmpty(keywordTextRecord.Text))
		{
			return false;
		}
		return true;
	}

	public static string GetKeywordText(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.Text == null)
		{
			return "UNKNOWN";
		}
		return Get(keywordTextRecord.Text);
	}

	public static string GetKeywordTextKey(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.Text == null)
		{
			return "UNKNOWN";
		}
		return GetModeSpecificKey(keywordTextRecord.Text);
	}

	public static bool HasRefKeywordText(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || string.IsNullOrEmpty(keywordTextRecord.RefText))
		{
			return false;
		}
		return true;
	}

	public static string GetRefKeywordText(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.RefText == null)
		{
			return "UNKNOWN";
		}
		return Get(keywordTextRecord.RefText);
	}

	public static string GetRefKeywordTextKey(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.RefText == null)
		{
			return "UNKNOWN";
		}
		return GetModeSpecificKey(keywordTextRecord.RefText);
	}

	public static bool HasCollectionKeywordText(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || string.IsNullOrEmpty(keywordTextRecord.CollectionText))
		{
			return false;
		}
		return true;
	}

	public static string GetCollectionKeywordText(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.CollectionText == null)
		{
			return "UNKNOWN";
		}
		return Get(keywordTextRecord.CollectionText);
	}

	public static string GetCollectionKeywordTextKey(GAME_TAG tag)
	{
		KeywordTextDbfRecord keywordTextRecord = GetKeywordTextRecord(tag);
		if (keywordTextRecord == null || keywordTextRecord.CollectionText == null)
		{
			return "UNKNOWN";
		}
		return GetModeSpecificKey(keywordTextRecord.CollectionText);
	}

	private static string GetModeSpecificKey(string key)
	{
		if (!(GameState.Get()?.GetGameEntity() is LettuceMissionEntity))
		{
			SceneMgr sceneMgr = SceneMgr.Get();
			if (sceneMgr == null || sceneMgr.GetMode() != SceneMgr.Mode.LETTUCE_COLLECTION)
			{
				SceneMgr sceneMgr2 = SceneMgr.Get();
				if (sceneMgr2 == null || sceneMgr2.GetMode() != SceneMgr.Mode.LETTUCE_MAP)
				{
					goto IL_005f;
				}
			}
		}
		string text = key + "_MERC";
		if (HasKey(text))
		{
			return text;
		}
		goto IL_005f;
		IL_005f:
		return key;
	}

	public static bool HasRarityText(TAG_RARITY tag)
	{
		return s_rarityNames.ContainsKey(tag);
	}

	public static string GetRarityText(TAG_RARITY tag)
	{
		string value = null;
		if (!s_rarityNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetRarityTextKey(TAG_RARITY tag)
	{
		string value = null;
		if (!s_rarityNames.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static bool HasPremiumText(TAG_PREMIUM tag)
	{
		return s_premiumNames.ContainsKey(tag);
	}

	public static string GetPremiumText(TAG_PREMIUM tag)
	{
		string value = null;
		if (!s_premiumNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static bool HasRaceName(TAG_RACE tag)
	{
		return s_raceNames.ContainsKey(tag);
	}

	public static string GetRaceName(TAG_RACE tag)
	{
		string value = null;
		if (!s_raceNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetRaceNameKey(TAG_RACE tag)
	{
		string value = null;
		if (!s_raceNames.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static bool HasRaceNameBattlegrounds(TAG_RACE tag)
	{
		return s_raceNamesBattlegrounds.ContainsKey(tag);
	}

	public static string GetRaceNameBattlegrounds(TAG_RACE tag)
	{
		string value = null;
		if (!s_raceNamesBattlegrounds.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetRaceNameKeyBattlegrounds(TAG_RACE tag)
	{
		string value = null;
		if (!s_raceNamesBattlegrounds.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static bool HasCardTypeName(TAG_CARDTYPE tag)
	{
		return s_cardTypeNames.ContainsKey(tag);
	}

	public static string GetCardTypeName(TAG_CARDTYPE tag)
	{
		string value = null;
		if (!s_cardTypeNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetCardTypeNameKey(TAG_CARDTYPE tag)
	{
		string value = null;
		if (!s_cardTypeNames.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static bool HasCardSetName(TAG_CARD_SET tag)
	{
		return s_cardSetNames.ContainsKey(tag);
	}

	public static string GetCardSetName(TAG_CARD_SET tag)
	{
		string value = null;
		if (!s_cardSetNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetCardSetNameKey(TAG_CARD_SET tag)
	{
		string value = null;
		if (!s_cardSetNames.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static bool HasCardSetNameShortened(TAG_CARD_SET tag)
	{
		return s_cardSetNamesShortened.ContainsKey(tag);
	}

	public static string GetCardSetNameShortened(TAG_CARD_SET tag)
	{
		string value = null;
		if (s_cardSetNamesShortened.TryGetValue(tag, out value))
		{
			return Get(value);
		}
		Log.All.PrintWarning("GetCardSetNameShortened - Could not find a Card Set name for tag {0}; returning {1}", tag, "UNKNOWN");
		return "UNKNOWN";
	}

	public static string GetCardSetNameKeyShortened(TAG_CARD_SET tag)
	{
		string value = null;
		if (!s_cardSetNamesShortened.TryGetValue(tag, out value))
		{
			return null;
		}
		return value;
	}

	public static bool HasCardSetNameInitials(TAG_CARD_SET tag)
	{
		return s_cardSetNamesInitials.ContainsKey(tag);
	}

	public static string GetCardSetNameInitials(TAG_CARD_SET tag)
	{
		string value = null;
		if (!s_cardSetNamesInitials.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static bool HasMiniSetName(TAG_CARD_SET tag)
	{
		return s_miniSetNames.ContainsKey(tag);
	}

	public static string GetMiniSetName(TAG_CARD_SET tag)
	{
		if (!s_miniSetNames.TryGetValue(tag, out var value))
		{
			return null;
		}
		return Get(value);
	}

	public static bool HasSpellSchoolName(TAG_SPELL_SCHOOL tag)
	{
		return s_spellSchoolNames.ContainsKey(tag);
	}

	public static string GetSpellSchoolName(TAG_SPELL_SCHOOL tag)
	{
		string value = null;
		if (!s_spellSchoolNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static bool HasMercenaryFactionName(TAG_LETTUCE_FACTION tag)
	{
		return s_mercenaryFactionNames.ContainsKey(tag);
	}

	public static string GetMercenaryFactionName(TAG_LETTUCE_FACTION tag)
	{
		string value = null;
		if (!s_mercenaryFactionNames.TryGetValue(tag, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetGameModeName(RewardItem.UnlockableGameMode gameMode)
	{
		string value = null;
		if (!s_gameModeNames.TryGetValue(gameMode, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static bool HasFormatName(FormatType format)
	{
		return s_formatNames.ContainsKey(format);
	}

	public static string GetFormatName(FormatType format)
	{
		string value = null;
		if (!s_formatNames.TryGetValue(format, out value))
		{
			return "UNKNOWN";
		}
		return Get(value);
	}

	public static string GetRandomTip(TipCategory tipCategory)
	{
		List<string> listOfTips = GetListOfTips(tipCategory);
		if (listOfTips.Count == 0)
		{
			Debug.LogError($"GameStrings.GetRandomTip() - no tips in category {tipCategory}");
			return "UNKNOWN";
		}
		int index = UnityEngine.Random.Range(0, listOfTips.Count);
		return listOfTips[index];
	}

	public static string GetRandomTip(List<TipCategory> tipCategories)
	{
		List<string> list = new List<string>();
		foreach (TipCategory tipCategory in tipCategories)
		{
			list.AddRange(GetListOfTips(tipCategory));
		}
		if (list.Count == 0)
		{
			Debug.LogError($"GameStrings.GetRandomTip() - no tips in list of categories");
			return "UNKNOWN";
		}
		int index = UnityEngine.Random.Range(0, list.Count);
		return list[index];
	}

	public static string GetTip(TipCategory tipCategory, int? tipIndex)
	{
		List<string> listOfTips = GetListOfTips(tipCategory);
		if (tipIndex.HasValue && tipIndex.Value < listOfTips.Count)
		{
			return listOfTips[tipIndex.Value];
		}
		return GetRandomTip(tipCategory);
	}

	private static List<string> GetListOfTips(TipCategory tipCategory)
	{
		int num = 0;
		List<string> list = new List<string>();
		while (true)
		{
			string text = $"GLUE_TIP_{tipCategory}_{num}";
			string text2 = Get(text);
			if (text2.Equals(text))
			{
				break;
			}
			if (tipCategory == TipCategory.DEFAULT && num == 25)
			{
				text2 = Format(text, SetRotationManager.Get().GetActiveSetRotationYearLocalizedString());
			}
			if (UniversalInputManager.Get().IsTouchMode())
			{
				string text3 = text + "_TOUCH";
				string text4 = Get(text3);
				if (!text4.Equals(text3))
				{
					text2 = text4;
				}
				if ((bool)UniversalInputManager.UsePhoneUI)
				{
					string text5 = text + "_PHONE";
					string text6 = Get(text5);
					if (!text6.Equals(text5))
					{
						text2 = text6;
					}
				}
			}
			if (!string.IsNullOrEmpty(text2))
			{
				list.Add(text2);
			}
			num++;
		}
		return list;
	}

	public static string GetMonthFromDigits(int monthDigits)
	{
		if (Localization.GetLocale() == Locale.thTH)
		{
			return monthDigits switch
			{
				1 => "มกราคม", 
				2 => "ก\u0e38มภาพ\u0e31นธ\u0e4c", 
				3 => "ม\u0e35นาคม", 
				4 => "เมษายน", 
				5 => "พฤษภาคม", 
				6 => "ม\u0e34ถ\u0e38นายน", 
				7 => "กรกฎาคม", 
				8 => "ส\u0e34งหาคม", 
				9 => "ก\u0e31นยายน", 
				10 => "ต\u0e38ลาคม", 
				11 => "พฤศจ\u0e34กายน", 
				12 => "ธ\u0e31นวาคม", 
				_ => string.Empty, 
			};
		}
		return Localization.GetCultureInfo().DateTimeFormat.GetMonthName(monthDigits);
	}

	public static string GetOrdinalNumber(int number)
	{
		string text = "GLUE_ORDINAL_" + number;
		string text2 = Get(text);
		if (text2 == text)
		{
			Debug.LogError($"GameStrings.GetOrdinalNumber() - Unable to find ordinal string for number={number}");
			return number.ToString();
		}
		return text2;
	}

	private static bool LoadCategory(Global.GameStringCategory cat, bool native)
	{
		if (s_tables.ContainsKey(cat))
		{
			Debug.LogWarning($"GameStrings.LoadCategory() - {cat} is already loaded");
			return false;
		}
		GameStringTable gameStringTable = new GameStringTable();
		if (!gameStringTable.Load(cat, native))
		{
			Debug.LogError($"GameStrings.LoadCategory() - {cat} failed to load");
			return false;
		}
		s_tables.Add(cat, gameStringTable);
		return true;
	}

	private static bool UnloadCategory(Global.GameStringCategory cat)
	{
		if (!s_tables.Remove(cat))
		{
			Debug.LogWarning($"GameStrings.UnloadCategory() - {cat} was never loaded");
			return false;
		}
		return true;
	}

	private static string Find(string key)
	{
		if (key == null)
		{
			return null;
		}
		foreach (KeyValuePair<Global.GameStringCategory, GameStringTable> s_table in s_tables)
		{
			string text = s_table.Value.Get(key);
			if (text != null)
			{
				return text;
			}
		}
		return null;
	}

	private static bool FindSafe(string key, out string value)
	{
		if (key == null)
		{
			Debug.LogError("Attempting to retrieve null key from GameStrings.");
			value = string.Empty;
			return false;
		}
		if (key.Equals(string.Empty))
		{
			value = string.Empty;
			return false;
		}
		value = Find(key);
		if (value != null)
		{
			return true;
		}
		value = key;
		return false;
	}

	private static string[] ParseLanguageRuleArgs(string str, int ruleIndex, out int argStartIndex, out int argEndIndex)
	{
		argStartIndex = -1;
		argEndIndex = -1;
		argStartIndex = str.IndexOf('(', ruleIndex + 2);
		if (argStartIndex < 0)
		{
			Debug.LogWarning($"GameStrings.ParseLanguageRuleArgs() - failed to parse '(' for rule at index {ruleIndex} in string {str}");
			return null;
		}
		argEndIndex = str.IndexOf(')', argStartIndex + 1);
		if (argEndIndex < 0)
		{
			Debug.LogWarning($"GameStrings.ParseLanguageRuleArgs() - failed to parse ')' for rule at index {ruleIndex} in string {str}");
			return null;
		}
		StringBuilder stringBuilder = new StringBuilder();
		stringBuilder.Append(str, argStartIndex + 1, argEndIndex - argStartIndex - 1);
		string text = stringBuilder.ToString();
		MatchCollection matchCollection = Regex.Matches(text, "(?<!\\/)(?:[0-9]+,)*[0-9]+(?!\\/)");
		if (matchCollection.Count == 0)
		{
			matchCollection = Regex.Matches(text, "(?<!\\/)(?:[0-9]+,)*[0-9]+");
		}
		if (matchCollection.Count > 0)
		{
			stringBuilder.Remove(0, stringBuilder.Length);
			int num = 0;
			foreach (Match item in matchCollection)
			{
				stringBuilder.Append(text, num, item.Index - num);
				stringBuilder.Append('0', item.Length);
				num = item.Index + item.Length;
			}
			stringBuilder.Append(text, num, text.Length - num);
			text = stringBuilder.ToString();
		}
		string[] array = text.Split(LANGUAGE_RULE_ARG_DELIMITERS);
		int num2 = 0;
		for (int i = 0; i < array.Length; i++)
		{
			string text2 = array[i];
			if (matchCollection.Count > 0)
			{
				stringBuilder.Remove(0, stringBuilder.Length);
				int num3 = 0;
				foreach (Match item2 in matchCollection)
				{
					if (item2.Index >= num2 && item2.Index < num2 + text2.Length)
					{
						int num4 = item2.Index - num2;
						stringBuilder.Append(text2, num3, num4 - num3);
						stringBuilder.Append(item2.Value);
						num3 = num4 + item2.Length;
					}
				}
				stringBuilder.Append(text2, num3, text2.Length - num3);
				text2 = stringBuilder.ToString();
				num2 += text2.Length + 1;
			}
			text2 = text2.Trim();
			array[i] = text2;
		}
		return array;
	}

	private static bool FindPrecedingChar(string preStr, out int precedingChar)
	{
		int num = preStr.Length - 1;
		precedingChar = preStr[num];
		while (num >= 0)
		{
			precedingChar = preStr[num];
			if (precedingChar >= 44032 && precedingChar <= 55203)
			{
				break;
			}
			if ((precedingChar >= 65 && precedingChar <= 90) || (precedingChar >= 97 && precedingChar <= 122))
			{
				if (precedingChar == 76 || precedingChar == 108 || precedingChar == 82 || precedingChar == 114)
				{
					precedingChar = 51068;
				}
				else if (precedingChar == 77 || precedingChar == 109 || precedingChar == 110 || precedingChar == 110)
				{
					precedingChar = 50689;
				}
				else
				{
					precedingChar = 51060;
				}
				break;
			}
			if (!")}]:;?/*&^!~`/\\|_'\"".Contains((char)precedingChar))
			{
				if (precedingChar == 62 && preStr[num - 3] == '<')
				{
					num -= 3;
				}
				if (precedingChar >= 48 && precedingChar <= 57)
				{
					if (precedingChar == 48 || precedingChar == 51 || precedingChar == 54)
					{
						precedingChar = 50689;
					}
					else if (precedingChar == 49 || precedingChar == 55 || precedingChar == 56)
					{
						precedingChar = 51068;
					}
					else
					{
						precedingChar = 51060;
					}
					break;
				}
			}
			num--;
		}
		if (num < 0)
		{
			precedingChar = 51060;
		}
		return true;
	}

	private static string ParseLanguageRule1(string str)
	{
		int num = str.IndexOf("|1", StringComparison.Ordinal);
		if (num < 0)
		{
			return str;
		}
		StringBuilder stringBuilder = new StringBuilder();
		while (num >= 0)
		{
			string text = str.Substring(0, num);
			if (text.Length == 0)
			{
				Debug.LogWarningFormat("GameStrings.ParseLanguageRule1() - invalid preStr, str:{0}, ruleIndex:{1}", str, num);
				break;
			}
			int num2 = str.IndexOf('(', num);
			if (num2 < 0)
			{
				Debug.LogWarningFormat("GameStrings.ParseLanguageRule1() - invalid openIndex, str:{0}, ruleIndex:{1}", str, num);
				break;
			}
			int num3 = str.IndexOf(')', num2);
			if (num3 < 0)
			{
				Debug.LogWarningFormat("GameStrings.ParseLanguageRule1() - invalid closeIndex, str:{0}, ruleIndex:{1}, openIndex:{2}", str, num);
				break;
			}
			string text2 = str.Substring(num2 + 1, num3 - num2 - 1);
			string[] array = text2.Split(',');
			if (array.Length != 2)
			{
				Debug.LogWarningFormat("GameStrings.ParseLanguageRule1() - invalid args, str:{0}, argStr:{1}", str, text2);
				break;
			}
			if (!FindPrecedingChar(text, out var precedingChar))
			{
				Debug.LogWarningFormat("GameStrings.ParseLanguageRule1() - failed to find the preceding character, str:{0}, preStr{1}", str, text);
			}
			int num4 = 0;
			if (precedingChar < 44032 || precedingChar > 55203)
			{
				Debug.LogWarningFormat("GameStrings.ParseLanguageRule1() - invalid precedingChar, str:{0}, precedingChar:{1}", str, precedingChar);
				break;
			}
			int num5 = (precedingChar - 44032) % 28;
			num4 = ((num5 == 0 || (array[1][0] == '로' && num5 == 8)) ? 1 : 0);
			stringBuilder.Append(text);
			stringBuilder.Append(array[num4]);
			str = str.Substring(num3 + 1);
			num = str.IndexOf("|1", StringComparison.Ordinal);
		}
		stringBuilder.Append(str);
		return stringBuilder.ToString();
	}

	private static string ParseLanguageRule4(string str, PluralNumber[] pluralNumbers = null)
	{
		StringBuilder stringBuilder = null;
		int? num = null;
		int num2 = 0;
		int num3 = 0;
		for (int num4 = str.IndexOf("|4", StringComparison.Ordinal); num4 >= 0; num4 = str.IndexOf("|4", num4 + 2, StringComparison.Ordinal))
		{
			num3++;
			int argStartIndex;
			int argEndIndex;
			string[] array = ParseLanguageRuleArgs(str, num4, out argStartIndex, out argEndIndex);
			if (array == null)
			{
				continue;
			}
			int num5 = num2;
			int num6 = num4 - num2;
			string text = str.Substring(num5, num6);
			PluralNumber pluralNumber = null;
			if (pluralNumbers != null)
			{
				int pluralArgIndex = num3 - 1;
				pluralNumber = Array.Find(pluralNumbers, (PluralNumber currPluralNumber) => currPluralNumber.m_index == pluralArgIndex);
			}
			int number;
			if (pluralNumber != null)
			{
				num = pluralNumber.m_number;
			}
			else if (ParseLanguageRule4Number(array, text, out number))
			{
				num = number;
			}
			else if (!num.HasValue)
			{
				Debug.LogWarning($"GameStrings.ParseLanguageRule4() - failed to parse a number in substring \"{text}\" (indexes {num5}-{num6}) for rule {num3} in string \"{str}\"");
				continue;
			}
			int pluralIndex = GetPluralIndex(num.Value);
			if (pluralIndex >= array.Length)
			{
				Debug.LogWarning($"GameStrings.ParseLanguageRule4() - not enough arguments for rule {num3} in string \"{str}\"");
			}
			else
			{
				string value = array[pluralIndex];
				if (stringBuilder == null)
				{
					stringBuilder = new StringBuilder();
				}
				stringBuilder.Append(text);
				stringBuilder.Append(value);
				num2 = argEndIndex + 1;
			}
			if (pluralNumber != null && pluralNumber.m_useForOnlyThisIndex)
			{
				num = null;
			}
		}
		if (stringBuilder == null)
		{
			return str;
		}
		stringBuilder.Append(str, num2, str.Length - num2);
		return stringBuilder.ToString();
	}

	private static bool ParseLanguageRule4Number(string[] args, string betweenRulesStr, out int number)
	{
		if (ParseLanguageRule4Number_Foreward(args[0], out number))
		{
			return true;
		}
		if (ParseLanguageRule4Number_Backward(betweenRulesStr, out number))
		{
			return true;
		}
		number = 0;
		return false;
	}

	private static bool ParseLanguageRule4Number_Foreward(string str, out int number)
	{
		number = 0;
		Match match = Regex.Match(str, "(?<!\\/)(?:[0-9]+,)*[0-9]+(?!\\/)");
		if (!match.Success)
		{
			match = Regex.Match(str, "(?<!\\/)(?:[0-9]+,)*[0-9]+");
		}
		if (!match.Success)
		{
			return false;
		}
		if (!GeneralUtils.TryParseInt(match.Value, out number))
		{
			return false;
		}
		return true;
	}

	private static bool ParseLanguageRule4Number_Backward(string str, out int number)
	{
		number = 0;
		MatchCollection matchCollection = Regex.Matches(str, "(?<!\\/)(?:[0-9]+,)*[0-9]+(?!\\/)");
		if (matchCollection.Count == 0)
		{
			matchCollection = Regex.Matches(str, "(?<!\\/)(?:[0-9]+,)*[0-9]+");
		}
		if (matchCollection.Count == 0)
		{
			return false;
		}
		if (!GeneralUtils.TryParseInt(matchCollection[matchCollection.Count - 1].Value, out number))
		{
			return false;
		}
		return true;
	}

	private static int GetPluralIndex(int number)
	{
		switch (Localization.GetLocale())
		{
		case Locale.frFR:
		case Locale.koKR:
		case Locale.zhTW:
		case Locale.zhCN:
			if (number <= 1)
			{
				return 0;
			}
			return 1;
		case Locale.ruRU:
		{
			int num = number % 100;
			if ((uint)(num - 11) <= 3u)
			{
				return 2;
			}
			switch (number % 10)
			{
			case 1:
				return 0;
			case 2:
			case 3:
			case 4:
				return 1;
			default:
				return 2;
			}
		}
		case Locale.plPL:
			switch (number)
			{
			case 1:
				return 0;
			case 0:
				return 2;
			default:
			{
				int num = number % 100;
				if ((uint)(num - 11) <= 3u)
				{
					return 2;
				}
				num = number % 10;
				if ((uint)(num - 2) <= 2u)
				{
					return 1;
				}
				return 2;
			}
			}
		default:
			if (number == 1)
			{
				return 0;
			}
			return 1;
		}
	}
}
