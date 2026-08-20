using System.Collections.Generic;
using UnityEngine;

public class BattlegroundsZilliaxCardTextBuilder : CardTextBuilder
{
	private readonly Dictionary<int, GAME_TAG> m_zilliaxMinionDBIDToKeywords = new Dictionary<int, GAME_TAG>
	{
		{
			107909,
			GAME_TAG.TAUNT
		},
		{
			107910,
			GAME_TAG.REBORN
		},
		{
			107911,
			GAME_TAG.DIVINE_SHIELD
		},
		{
			108931,
			GAME_TAG.STEALTH
		},
		{
			109802,
			GAME_TAG.WINDFURY
		},
		{
			109811,
			GAME_TAG.MAGNETIC
		}
	};

	public BattlegroundsZilliaxCardTextBuilder()
	{
		m_useEntityForTextInPlay = true;
	}

	protected string BuildCardText(string rawText, int[] baseMinionIDs)
	{
		string text = "";
		HashSet<int> hashSet = new HashSet<int>();
		foreach (int num in baseMinionIDs)
		{
			if (num != 0 && !hashSet.Contains(num))
			{
				hashSet.Add(num);
				if (!m_zilliaxMinionDBIDToKeywords.ContainsKey(num))
				{
					Debug.LogWarning($"BattlegroundsZilliaxCardTextBuilder - Unknown base zilliax module {num}");
				}
				else
				{
					text = ((text.Length != 0) ? (text + "\n" + GameStrings.GetKeywordName(m_zilliaxMinionDBIDToKeywords[num])) : GameStrings.GetKeywordName(m_zilliaxMinionDBIDToKeywords[num]));
				}
			}
		}
		return TextUtils.TransformCardText(rawText.Replace("@", text));
	}

	private int GetTripleBaseMinionID(Entity entity, GAME_TAG tag)
	{
		int tag2 = entity.GetTag(tag);
		if (tag2 == 0)
		{
			tag2 = entity.GetEntityDef().GetTag(tag);
		}
		return tag2;
	}

	protected string BuildCardTextInternal(Entity entity)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId());
		return BuildCardText(rawCardTextInHand, new int[3]
		{
			GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID),
			GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2),
			GetTripleBaseMinionID(entity, GAME_TAG.BACON_TRIPLED_BASE_MINION_ID3)
		});
	}

	protected string BuildCardTextInternal(EntityDef entityDef)
	{
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entityDef.GetCardId());
		return BuildCardText(rawCardTextInHand, new int[3]
		{
			entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID),
			entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID2),
			entityDef.GetTag(GAME_TAG.BACON_TRIPLED_BASE_MINION_ID3)
		});
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		return BuildCardTextInternal(entity);
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		return BuildCardTextInternal(entity);
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		return BuildCardTextInternal(entityDef);
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		GAME_TAG tag = (GAME_TAG)tagChange.tag;
		if (tag == GAME_TAG.BACON_TRIPLED_BASE_MINION_ID || (uint)(tag - 3499) <= 1u)
		{
			if (card != null && card.GetActor() != null)
			{
				card.GetActor().UpdateTextComponents();
			}
		}
		else
		{
			base.OnTagChange(card, tagChange);
		}
	}
}
