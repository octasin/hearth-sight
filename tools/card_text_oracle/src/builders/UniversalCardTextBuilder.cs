using System;
using System.Collections.Generic;
using System.Diagnostics.CodeAnalysis;
using System.Linq;
using System.Runtime.CompilerServices;
using System.Text;
using UnityEngine;

public class UniversalCardTextBuilder : CardTextBuilder
{
	protected abstract class Node
	{
		public struct NumberOrTag(int number, TagToken? tag)
		{
			public int Number = number;

			public TagToken? TagToken = tag;

			public int GetValue(ref BuildContext context)
			{
				if (TagToken == null)
				{
					return Number;
				}
				return TagToken.Owner switch
				{
					TagOwner.Player => context.HasEntity ? context.Entity.GetController().GetTag((int)TagToken.Tag) : 0, 
					TagOwner.Hero => context.HasEntity ? context.Entity.GetController().GetHero().GetTag((int)TagToken.Tag) : 0, 
					TagOwner.Entity => context.GetTag(TagToken.Tag), 
					_ => 0, 
				};
			}

			public override string ToString()
			{
				if (TagToken == null)
				{
					return $"NumberOrTag[Number:{Number}]";
				}
				return "NumberOrTag[Tag:" + TagToken.Name + "]";
			}

			public void RegisterTagsUsed(List<TagID> tags)
			{
				if (TagToken != null)
				{
					tags.Add(TagToken.Tag);
				}
			}
		}

		public virtual void RegisterTagsUsed(List<TagID> tags)
		{
		}

		public abstract void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb);
	}

	protected abstract class GroupNode : Node
	{
		protected List<Node>? m_children;

		public void AddChild(Node item)
		{
			if (m_children == null)
			{
				m_children = new List<Node>();
			}
			m_children.Add(item);
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			if (m_children == null)
			{
				return;
			}
			foreach (Node child in m_children)
			{
				child.RegisterTagsUsed(tags);
			}
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			if (m_children == null)
			{
				return;
			}
			foreach (Node child in m_children)
			{
				child.ProcessNode(ref context, phrase, sb);
			}
		}
	}

	protected class PhraseNode : GroupNode
	{
		public string BuildText(BuildContext context)
		{
			StringBuilder stringBuilder = new StringBuilder();
			ProcessNode(ref context, this, stringBuilder);
			return stringBuilder.ToString();
		}
	}

	protected class PhraseErrorNode : PhraseNode
	{
		public PhraseErrorNode(string text)
		{
			AddChild(new StringNode("Error: " + text));
		}
	}

	protected class StringNode : Node
	{
		public string Text { get; private set; }

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			sb.Append(Text);
		}

		public StringNode(string text)
		{
			Text = text;
		}
	}

	protected class TagNode : Node
	{
		public TagToken Token { get; private set; }

		public TagNode(TagToken token)
		{
			Token = token;
		}

		public override string ToString()
		{
			return "TagNode[" + Token.Name + "]";
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			tags.Add(Token.Tag);
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			sb.Append(context.GetTag(Token.Tag).ToString());
		}
	}

	protected class ModifierNode : Node
	{
		public ModifierToken Token { get; private set; }

		public NumberOrTag Target { get; private set; }

		public TagToken? GenericModifier { get; private set; }

		public ModifierNode(ModifierToken modToken, int number, TagToken? tagToken, TagToken? genericModifier = null)
		{
			Token = modToken;
			Target = new NumberOrTag(number, tagToken);
			GenericModifier = genericModifier;
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			Target.RegisterTagsUsed(tags);
			if (Target.TagToken != null)
			{
				tags.Add(Target.TagToken.Tag);
			}
			if (GenericModifier != null)
			{
				tags.Add(GenericModifier.Tag);
			}
		}

		protected bool UseBold(bool boosted)
		{
			return Token.BoldStrategy switch
			{
				ModifierBoldStrategy.Never => false, 
				ModifierBoldStrategy.Always => true, 
				ModifierBoldStrategy.WhenBoosted => boosted, 
				_ => false, 
			};
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			int unModifiedValue = GetUnModifiedValue(ref context);
			if (!context.HasEntity)
			{
				sb.Append(unModifiedValue);
				return;
			}
			int modifiedValue = GetModifiedValue(ref context, unModifiedValue);
			bool flag = Token.StartDecorationChar.HasValue && modifiedValue > unModifiedValue;
			bool num = UseBold(flag);
			if (num)
			{
				sb.Append("<b>");
			}
			if (flag)
			{
				sb.Append(Token.StartDecorationChar);
			}
			sb.Append(modifiedValue);
			if (flag)
			{
				sb.Append(Token.EndDecorationChar);
			}
			if (num)
			{
				sb.Append("</b>");
			}
		}

		protected int GetUnModifiedValue(ref BuildContext context)
		{
			return Target.GetValue(ref context);
		}

		protected int GetModifiedValue(ref BuildContext context, int unmodifiedValue)
		{
			int num = unmodifiedValue;
			switch (Token.Modifier)
			{
			case ModifierID.SpellDamage:
			{
				if (context.Entity.IsSpell() && context.Entity.HasTag(GAME_TAG.SUPPRESS_SPELL_POWER_IN_TEXT))
				{
					return num;
				}
				num += context.Entity.GetDamageBonus();
				for (int i = 0; i < context.Entity.GetDamageBonusDouble(); i++)
				{
					num *= 2;
				}
				if (num < 0)
				{
					num = 0;
				}
				break;
			}
			case ModifierID.HealingBonus:
			{
				num += context.Entity.GetHealingBonus();
				for (int j = 0; j < context.Entity.GetHealingDouble(); j++)
				{
					num *= 2;
				}
				if (num < 0)
				{
					num = 0;
				}
				break;
			}
			case ModifierID.AttackBonus:
				num += context.Entity.GetAttackBonus();
				if (num < 0)
				{
					num = 0;
				}
				break;
			case ModifierID.ArmorBonus:
				num += context.Entity.GetArmorBonus();
				if (num < 0)
				{
					num = 0;
				}
				break;
			case ModifierID.GenericBonus:
				num += context.Entity.GetTag((int)GenericModifier.Tag);
				if (num < 0)
				{
					num = 0;
				}
				break;
			}
			return num;
		}
	}

	protected class AltTextList : Node
	{
		public PhraseNode[] Choices { get; private set; }

		public int Count => Choices.Length;

		public PhraseNode GetChoice(int index)
		{
			index = Math.Max(0, index);
			index = Math.Min(index, Count - 1);
			return Choices[index];
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			PhraseNode[] choices = Choices;
			for (int i = 0; i < choices.Length; i++)
			{
				choices[i].RegisterTagsUsed(tags);
			}
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
		}

		public AltTextList(List<PhraseNode> choices)
		{
			Choices = choices.ToArray();
		}
	}

	protected class UseDefNode : Node
	{
		[CompilerGenerated]
		private Token _003CRuleToken_003Ek__BackingField;

		private Token RuleToken
		{
			[CompilerGenerated]
			set
			{
				_003CRuleToken_003Ek__BackingField = value;
			}
		}

		public AltTextList Choices { get; private set; }

		public UseDefNode(Token ruleToken, AltTextList choices)
		{
			RuleToken = ruleToken;
			Choices = choices;
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			if (Choices.Count != 0)
			{
				Choices.GetChoice(0).ProcessNode(ref context, phrase, sb);
			}
		}
	}

	protected class IndexedDefNode : UseDefNode
	{
		public NumberOrTag Indexer { get; private set; }

		public IndexedDefNode(RuleToken ruleToken, int number, TagToken? tagToken, AltTextList choices)
			: base(ruleToken, choices)
		{
			Indexer = new NumberOrTag(number, tagToken);
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			Indexer.RegisterTagsUsed(tags);
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			if (base.Choices.Count != 0)
			{
				base.Choices.GetChoice(Indexer.GetValue(ref context)).ProcessNode(ref context, phrase, sb);
			}
		}
	}

	protected class ExpandListNode : BaseRuleNode
	{
		public NumberOrTag IndexerFirstBound { get; private set; }

		public NumberOrTag IndexerSecondBound { get; private set; }

		public string LastElementIntroduction { get; private set; }

		public ExpandListNode(RuleToken ruleToken, int firstNumber, TagToken? firstTagToken, int secondNumber, TagToken? secondTagToken, string lastElementIntroductionString)
			: base(ruleToken)
		{
			IndexerFirstBound = new NumberOrTag(firstNumber, firstTagToken);
			IndexerSecondBound = new NumberOrTag(secondNumber, secondTagToken);
			LastElementIntroduction = lastElementIntroductionString;
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			IndexerFirstBound.RegisterTagsUsed(tags);
			IndexerSecondBound.RegisterTagsUsed(tags);
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			NumberOrTag numberOrTag = IndexerFirstBound;
			int value = numberOrTag.GetValue(ref context);
			numberOrTag = IndexerSecondBound;
			int value2 = numberOrTag.GetValue(ref context);
			value = Math.Max(1, value);
			value2 = Math.Max(1, value2);
			int num = Math.Min(value, value2);
			int num2 = Math.Max(value, value2);
			bool flag = num2 - num + 1 > 2;
			int num3 = num2 - 1;
			Locale locale = Localization.GetLocale();
			bool flag2 = LanguageHasOxfordComma(locale);
			char listSeparatorForLocale = GetListSeparatorForLocale(locale);
			for (int i = num; i <= num2; i++)
			{
				sb.Append(i);
				if (locale == Locale.ruRU)
				{
					sb.Append("-го");
				}
				if (i < num3 && flag)
				{
					sb.Append(listSeparatorForLocale);
				}
				if (i == num3)
				{
					if (flag && flag2)
					{
						sb.Append(listSeparatorForLocale);
					}
					if (!string.IsNullOrEmpty(LastElementIntroduction))
					{
						sb.Append(' ');
						sb.Append(LastElementIntroduction);
					}
				}
				if (i < num2)
				{
					sb.Append(' ');
				}
			}
		}

		private static char GetListSeparatorForLocale(Locale loc)
		{
			switch (loc)
			{
			default:
				return ',';
			case Locale.koKR:
				return '、';
			case Locale.zhTW:
			case Locale.zhCN:
				return '、';
			}
		}

		private static bool LanguageHasOxfordComma(Locale loc)
		{
			return loc == Locale.enUS;
		}
	}

	protected abstract class BaseRuleNode : Node
	{
		[CompilerGenerated]
		private Token _003CRuleToken_003Ek__BackingField;

		private Token RuleToken
		{
			[CompilerGenerated]
			set
			{
				_003CRuleToken_003Ek__BackingField = value;
			}
		}

		public BaseRuleNode(Token ruleToken)
		{
			RuleToken = ruleToken;
		}
	}

	protected class CardNameNode : BaseRuleNode
	{
		public TagToken Target { get; private set; }

		public CardNameNode(Token ruleToken, TagToken target)
			: base(ruleToken)
		{
			Target = target;
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			tags.Add(Target.Tag);
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			int tag = context.GetTag(Target.Tag);
			CardDbfRecord record = GameDbf.Card.GetRecord(tag);
			if (record == null)
			{
				sb.Append("**");
				Log.ErrorReporter.PrintWarning($"Universal Text Builder: CardNameNode.ProcessNode() - Bad dbId {0} referenced by {1}!", tag, context.CardID);
			}
			else
			{
				string value = record.Name.GetString();
				sb.Append(value);
			}
		}
	}

	protected class AnNode : BaseRuleNode
	{
		public TagToken Target { get; private set; }

		public AnNode(Token ruleToken, TagToken target)
			: base(ruleToken)
		{
			Target = target;
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			tags.Add(Target.Tag);
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			int tag = context.GetTag(Target.Tag);
			if (tag == 8 || tag == 11 || tag == 18)
			{
				sb.Append("an ");
			}
			else
			{
				sb.Append("a ");
			}
			sb.Append(tag);
		}
	}

	protected class PluralNode : BaseRuleNode
	{
		public enum PluralTextOption
		{
			SHOW_NUMBER,
			HIDE_NUMBER
		}

		public TagToken Target { get; private set; }

		public PhraseNode Singular { get; private set; }

		public PhraseNode Plural { get; private set; }

		public PluralTextOption Option { get; private set; }

		public PluralNode(Token ruleToken, TagToken target, PhraseNode singular, PhraseNode plural, PluralTextOption option)
			: base(ruleToken)
		{
			Target = target;
			Singular = singular;
			Plural = plural;
			Option = option;
		}

		public override void RegisterTagsUsed(List<TagID> tags)
		{
			tags.Add(Target.Tag);
		}

		public override void ProcessNode(ref BuildContext context, PhraseNode phrase, StringBuilder sb)
		{
			int tag = context.GetTag(Target.Tag);
			if (Option == PluralTextOption.SHOW_NUMBER)
			{
				sb.Append(tag);
				sb.Append(' ');
			}
			if (tag == 1)
			{
				string value = Singular.BuildText(context);
				sb.Append(value);
			}
			else
			{
				string value2 = Plural.BuildText(context);
				sb.Append(value2);
			}
		}
	}

	protected class Parser
	{
		public EntityDef Definition { get; private set; }

		public Dictionary<HeaderID, AltTextList> Stock { get; } = new Dictionary<HeaderID, AltTextList>();

		public bool ParsingHeaderToken { get; private set; }

		public Parser(EntityDef def)
		{
			Definition = def;
		}

		public CardTemplate CreateTemplate(ReadOnlySpan<char> rawNameText, ReadOnlySpan<char> rawBodyText)
		{
			PhraseNode name = ParseName(rawNameText);
			PhraseNode body = ParseBody(rawBodyText);
			return new CardTemplate(Definition, name, body, Stock);
		}

		protected PhraseNode ParseName(ReadOnlySpan<char> rawNameText)
		{
			int index = 0;
			if (TryParsePhrase(rawNameText, ref index, out PhraseNode result, out string error))
			{
				return result;
			}
			return new PhraseErrorNode(error);
		}

		protected PhraseNode ParseBody(ReadOnlySpan<char> rawBodyText)
		{
			int index = 0;
			string error = null;
			if (!TryParseHeader(rawBodyText, ref index, out error))
			{
				return new PhraseErrorNode(error);
			}
			if (TryParsePhrase(rawBodyText, ref index, out PhraseNode result, out error))
			{
				return result;
			}
			return new PhraseErrorNode(error);
		}

		protected string GetErrorAt(ReadOnlySpan<char> text, int index)
		{
			string text2 = text.Slice(index, Math.Min(6, text.Length - index)).ToString();
			return "'" + text2 + "'";
		}

		protected bool TryParseHeader(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			while (index < text.Length)
			{
				if (!TryAdvanceToRuleOrQuote(text, ref index, out error))
				{
					return false;
				}
				if (text[index] == '"')
				{
					return true;
				}
				if (!TryParseHeaderRule(text, ref index, out error))
				{
					return false;
				}
			}
			error = "Unknown error while parsing header. Contact an engineer";
			return false;
		}

		protected bool TryParsePhrase(ReadOnlySpan<char> text, ref int index, [NotNullWhen(true)] out PhraseNode? result, [NotNullWhen(false)] out string? error)
		{
			if (index >= text.Length || text[index] != '"')
			{
				string text2 = new string(' ', index);
				Debug.LogWarning(string.Format("{0}.{1}: expected \" at index {2}, but found '{3}'\n{4}\n{5}^", "UniversalCardTextBuilder", "TryParsePhrase", index, text[index], text.ToString(), text2.ToString()));
			}
			index++;
			error = null;
			result = null;
			PhraseNode phraseNode = new PhraseNode();
			while (index < text.Length)
			{
				if (!TryAdvanceToNextTokenInPhrase(phraseNode, text, ref index, out error))
				{
					return false;
				}
				switch (text[index])
				{
				case '"':
					index++;
					result = phraseNode;
					return true;
				case '@':
				{
					if (!TryParseTag(phraseNode, text, ref index, out TagToken token, out error))
					{
						return false;
					}
					phraseNode.AddChild(new TagNode(token));
					break;
				}
				case '$':
					if (!TryParseModifier(phraseNode, text, ref index, out error))
					{
						return false;
					}
					break;
				case '#':
					if (!TryParseRule(phraseNode, text, ref index, out error))
					{
						return false;
					}
					break;
				default:
					error = $"Unknown Token '{text[index]}' while parsing phrase. Notify an engineer.";
					return false;
				}
			}
			error = "Unknown error while parsing phrase. Contact an engineer";
			return false;
		}

		protected bool TryParseToken(ReadOnlySpan<char> text, ref int index, [NotNullWhen(true)] out string? tokenName, [NotNullWhen(false)] out string? error)
		{
			tokenName = null;
			error = null;
			if (text[index] != '@' && text[index] == '$' && text[index] == '#')
			{
				error = $"Unknown ruleToken prefix '{text[index]}' at: {GetErrorAt(text, index)}";
				return false;
			}
			object obj = text[index] switch
			{
				'@' => s_tagKeys, 
				'$' => s_modKeys, 
				'#' => ParsingHeaderToken ? s_headerKeys : s_ruleKeys, 
				_ => throw new NotImplementedException(), 
			};
			index++;
			int num = index;
			string[] array = (string[])obj;
			foreach (string text2 in array)
			{
				bool flag = num <= text.Length - text2.Length;
				if (!flag)
				{
					continue;
				}
				int num2 = num;
				for (int j = 0; j < text2.Length; j++)
				{
					if (text2[j] == text[num2])
					{
						num2++;
						continue;
					}
					flag = false;
					break;
				}
				if (flag)
				{
					tokenName = text.Slice(index, text2.Length).ToString();
					index += text2.Length;
					return true;
				}
			}
			error = "Unknown ruleToken name: " + GetErrorAt(text, num - 1);
			return false;
		}

		protected bool TryParseTag(PhraseNode parent, ReadOnlySpan<char> text, ref int index, [NotNullWhen(true)] out TagToken? token, [NotNullWhen(false)] out string? error)
		{
			token = null;
			error = null;
			if (!TryParseToken(text, ref index, out string tokenName, out error))
			{
				return false;
			}
			token = s_tagLookup[tokenName];
			return true;
		}

		protected bool TryParseModifier(PhraseNode parent, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			TagToken token = null;
			int number = 0;
			if (!TryParseToken(text, ref index, out string tokenName, out error))
			{
				return false;
			}
			ModifierToken modifierToken = s_modifierLookup[tokenName];
			if (!TryParseNumberOrTag(text, ref index, out number, out token, out error))
			{
				error = "Modifier must be followed by a tag or number. Example: $S5 or $S@2. Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (modifierToken.Modifier != ModifierID.GenericBonus)
			{
				parent.AddChild(new ModifierNode(modifierToken, number, token));
				return true;
			}
			if (text[index] != '@')
			{
				error = "Generic modifiers require a secondary tag parameter. Example: $G5@1. Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (!TryParseToken(text, ref index, out string tokenName2, out error))
			{
				return false;
			}
			TagToken genericModifier = s_tagLookup[tokenName2];
			parent.AddChild(new ModifierNode(modifierToken, number, token, genericModifier));
			return true;
		}

		protected bool TryParseHeaderRule(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			ParsingHeaderToken = true;
			if (!TryParseToken(text, ref index, out string tokenName, out error))
			{
				return false;
			}
			ParsingHeaderToken = false;
			HeaderToken headerToken = s_headerLookup[tokenName];
			if (headerToken.Type == HeaderType.Ignore)
			{
				return true;
			}
			if (headerToken.Type == HeaderType.Definition)
			{
				if (Stock.ContainsKey(headerToken.Header))
				{
					error = "Duplicate definition in header: " + headerToken.Name;
					return false;
				}
				new List<PhraseNode>();
				if (!TryAdvancePastOpenParenthesis(text, ref index, out error))
				{
					return false;
				}
				if (!TryAdvanceToQuote(text, ref index, out error))
				{
					return false;
				}
				if (!TryParseAltTextGroup(text, ref index, out AltTextList group, out error))
				{
					return false;
				}
				Stock.Add(headerToken.Header, group);
				return true;
			}
			error = $"Unhandled Header Rule '{headerToken.Header}({headerToken.Type})'. Notify an engineer.";
			return false;
		}

		protected bool TryParseRule(PhraseNode parent, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			string tokenName = null;
			if (!TryParseToken(text, ref index, out tokenName, out error))
			{
				return false;
			}
			RuleToken ruleToken = s_ruleLookup[tokenName];
			switch (ruleToken.Type)
			{
			case RuleType.Use:
				return TryParseRule_Use(parent, ruleToken, text, ref index, out error);
			case RuleType.General:
				switch (ruleToken.Rule)
				{
				case RuleID.Alt:
					return TryParseRule_Alt(parent, ruleToken, text, ref index, out error);
				case RuleID.CardName:
					return TryParseRule_CardName(parent, ruleToken, text, ref index, out error);
				case RuleID.An:
					return TryParseRule_An(parent, ruleToken, text, ref index, out error);
				case RuleID.Plural:
					return TryParseRule_Plural(parent, ruleToken, text, ref index, out error);
				case RuleID.ExpandList:
					return TryParseRule_ExpandList(parent, ruleToken, text, ref index, out error);
				}
				break;
			}
			error = $"Unhandled Rule {ruleToken.Rule}[{ruleToken.Type}]). Notify an engineer.";
			return false;
		}

		protected bool TryParseRule_Use(PhraseNode parent, RuleToken ruleToken, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			if (!Stock.ContainsKey(ruleToken.UseDefID))
			{
				error = $"No stock definition found for {ruleToken.UseDefID} at: {GetErrorAt(text, index)}";
				return false;
			}
			parent.AddChild(new UseDefNode(ruleToken, Stock[ruleToken.UseDefID]));
			return true;
		}

		protected bool TryParseRule_Alt(PhraseNode parent, RuleToken ruleToken, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			int number = 0;
			TagToken token = null;
			if (!TryAdvancePastOpenParenthesis(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == '@' || text[index] == '-' || char.IsNumber(text[index]))
			{
				if (!TryParseNumberOrTag(text, ref index, out number, out token, out error))
				{
					return false;
				}
				if (!TryAdvancePastComma(text, ref index, out error))
				{
					return false;
				}
			}
			else
			{
				token = s_tagLookup["ALT"];
			}
			if (text[index] == '#')
			{
				if (!TryParseToken(text, ref index, out string tokenName, out error))
				{
					return false;
				}
				RuleToken ruleToken2 = s_ruleLookup[tokenName];
				if (ruleToken2.Type != RuleType.Use)
				{
					error = "#ALT expected #1..#4 for definition. Found: " + ruleToken2.Name + ". Examples: #ALT(#1), #ALT(@3,#2). Error at: " + GetErrorAt(text, index2);
					return false;
				}
				if (!TrySkipSpaces(text, ref index, out error))
				{
					return false;
				}
				if (text[index] == ')')
				{
					error = "#ALT expected closing ). Examples: #ALT(#1), #ALT(@3,#2). Error at: " + GetErrorAt(text, index2);
				}
				index++;
				parent.AddChild(new IndexedDefNode(ruleToken, number, token, Stock[ruleToken2.UseDefID]));
				return true;
			}
			if (!TryAdvanceToQuote(text, ref index, out error))
			{
				error = "#ALT expected #1..#4 or \". Examples: #ALT(#1), #ALT(\"One\", \"two\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (!TryParseAltTextGroup(text, ref index, out AltTextList group, out error))
			{
				return false;
			}
			parent.AddChild(new IndexedDefNode(ruleToken, number, token, group));
			return true;
		}

		protected bool TryParseRule_CardName(PhraseNode parent, RuleToken ruleToken, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			if (!TryAdvancePastOpenParenthesis(text, ref index, out error))
			{
				return false;
			}
			if (!TryParseToken(text, ref index, out string tokenName, out error))
			{
				return false;
			}
			TagToken target = s_tagLookup[tokenName];
			if (!TryAdvancePastClosingParenthesis(text, ref index, out error))
			{
				return false;
			}
			parent.AddChild(new CardNameNode(ruleToken, target));
			return true;
		}

		protected bool TryParseRule_An(PhraseNode parent, RuleToken ruleToken, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			if (!TryAdvancePastOpenParenthesis(text, ref index, out error))
			{
				return false;
			}
			if (text[index] != '@' || !TryParseTag(parent, text, ref index, out TagToken token, out error))
			{
				error = "#AN requires a valid tag. Example: #AN(@1). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (!TryAdvancePastClosingParenthesis(text, ref index, out error))
			{
				return false;
			}
			parent.AddChild(new AnNode(ruleToken, token));
			return true;
		}

		protected bool TryParseRule_Plural(PhraseNode parent, RuleToken ruleToken, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			if (!TryAdvancePastOpenParenthesis(text, ref index, out error))
			{
				return false;
			}
			if (text[index] != '@' || !TryParseTag(parent, text, ref index, out TagToken token, out error))
			{
				error = "#PL requires a valid tag. Example: #PL(@1,\"man\",\"men\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (!TryAdvancePastComma(text, ref index, out error))
			{
				error = "#PL was expecting a comma. Example: #PL(@1,\"man\",\"men\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (text[index] != '"' || !TryParsePhrase(text, ref index, out PhraseNode result, out error))
			{
				error = "#PL  requires a string for singular. Example: #PL(@1,\"man\",\"men\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (!TryAdvancePastComma(text, ref index, out error))
			{
				error = "#PL was expecting a comma. Example: #PL(@1,\"man\",\"men\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (text[index] != '"' || !TryParsePhrase(text, ref index, out PhraseNode result2, out error))
			{
				error = "#PL requires a string for plural. Example: #PL(@1,\"man\",\"men\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			PluralNode.PluralTextOption? result3 = null;
			if (TryAdvancePastComma(text, ref index, out error) && !TryAdvancePastOptionalEnum(text, ref index, out result3, out error))
			{
				return false;
			}
			PluralNode.PluralTextOption valueOrDefault = result3.GetValueOrDefault();
			if (!result3.HasValue)
			{
				valueOrDefault = PluralNode.PluralTextOption.SHOW_NUMBER;
				result3 = valueOrDefault;
			}
			if (!TryAdvancePastClosingParenthesis(text, ref index, out error))
			{
				error = "#PL requires closing parenthesis. Example: #PL(@1,\"man\",\"men\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			parent.AddChild(new PluralNode(ruleToken, token, result, result2, result3.Value));
			return true;
		}

		protected bool TryParseRule_ExpandList(PhraseNode parent, RuleToken ruleToken, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			int[] array = new int[2];
			TagToken[] array2 = new TagToken[2];
			if (!TryAdvancePastOpenParenthesis(text, ref index, out error))
			{
				return false;
			}
			for (int i = 0; i < 2; i++)
			{
				if (text[index] == '@' || text[index] == '-' || char.IsNumber(text[index]))
				{
					if (!TryParseNumberOrTag(text, ref index, out array[i], out array2[i], out error))
					{
						return false;
					}
					if (!TryAdvancePastComma(text, ref index, out error))
					{
						error = "#EXPANDLIST expects a comma between parameters";
						return false;
					}
					continue;
				}
				error = "Unable to parse param in EXPANDLIST as int or tag value.";
				return false;
			}
			if (text[index] != '"' || !TryParseStardardString(text, ref index, out string result, out error))
			{
				error = "#EXPANDLIST requires a specifier for how introduce the last value, such as \"and\" or \"or\" in English, or \"y\" in Spanish, etc. Example: #EXPANDLIST(@1,@2,\"and\"). Error at: " + GetErrorAt(text, index2);
				return false;
			}
			if (!TryAdvancePastClosingParenthesis(text, ref index, out error, advancePastTrailingSpaces: false))
			{
				return false;
			}
			parent.AddChild(new ExpandListNode(ruleToken, array[0], array2[0], array[1], array2[1], result));
			return true;
		}

		protected bool TryParseNumber(ReadOnlySpan<char> text, ref int index, out int value, [NotNullWhen(false)] out string? error)
		{
			error = null;
			value = 0;
			int num = index;
			index++;
			while (index < text.Length && char.IsNumber(text[index]))
			{
				index++;
			}
			if (int.TryParse(text.Slice(num, index - num).ToString(), out value))
			{
				return true;
			}
			error = "Numeric number expected but not found at: '" + GetErrorAt(text, num) + "'.";
			return false;
		}

		protected bool TryParseNumberOrTag(ReadOnlySpan<char> text, ref int index, out int number, out TagToken? token, [NotNullWhen(false)] out string? error)
		{
			number = -1;
			token = null;
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == '@')
			{
				if (!TryParseToken(text, ref index, out string tokenName, out error))
				{
					return false;
				}
				token = s_tagLookup[tokenName];
				return true;
			}
			if (text[index] == '-' || char.IsNumber(text[index]))
			{
				if (!TryParseNumber(text, ref index, out number, out error))
				{
					return false;
				}
				return true;
			}
			error = $"Expected a tag or a number but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryParseAltTextGroup(ReadOnlySpan<char> text, ref int index, [NotNullWhen(true)] out AltTextList? group, [NotNullWhen(false)] out string? error)
		{
			error = null;
			group = null;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			int index2 = index;
			List<PhraseNode> list = new List<PhraseNode>();
			while (index < text.Length)
			{
				if (!TryParsePhrase(text, ref index, out PhraseNode result, out error))
				{
					return false;
				}
				list.Add(result);
				if (!TryAdvancePastCommaOrClosing(text, ref index, out var wasClosing, out error))
				{
					return false;
				}
				if (wasClosing)
				{
					group = new AltTextList(list);
					return true;
				}
				if (!TryAdvanceToQuote(text, ref index, out error))
				{
					return false;
				}
			}
			error = "Unknown error in TryParseAltTextGroup: '" + GetErrorAt(text, index2) + "'. Notify an engineer.";
			return false;
		}

		protected bool TrySkipSpaces(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			while (index < text.Length && text[index] == ' ')
			{
				index++;
			}
			if (index < text.Length)
			{
				return true;
			}
			error = "Unexpected end of file. Check for missing quotes and mismatched parenthesis.";
			return false;
		}

		protected bool TryAdvanceToNextTokenInPhrase(PhraseNode parent, ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int num = index;
			StringBuilder stringBuilder = new StringBuilder();
			while (true)
			{
				if (index >= text.Length)
				{
					error = "Unexpected end of file. Check for missing quotes and mismatched parenthesis.";
					return false;
				}
				if (text[index] == '\\' && index < text.Length - 1 && s_builderEscapeChars.Contains(text[index + 1]))
				{
					stringBuilder.Append(text[index + 1]);
					index += 2;
					continue;
				}
				if (text[index] == '@' || text[index] == '$' || text[index] == '#' || text[index] == '"')
				{
					break;
				}
				stringBuilder.Append(text[index]);
				index++;
			}
			if (index > num)
			{
				parent.AddChild(new StringNode(stringBuilder.ToString()));
			}
			return true;
		}

		protected bool TryAdvanceToQuote(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == '"')
			{
				return true;
			}
			error = $"Rule was expecting \" but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryAdvanceToRuleOrQuote(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == '#' || text[index] == '"')
			{
				return true;
			}
			error = $"Expected # or \" but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryAdvancePastOpenParenthesis(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == '(')
			{
				index++;
				TrySkipSpaces(text, ref index, out error);
				return true;
			}
			error = $"Rule was expecting ( but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryAdvancePastComma(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error)
		{
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == ',')
			{
				index++;
				if (!TrySkipSpaces(text, ref index, out error))
				{
					return false;
				}
				return true;
			}
			error = $"Rule was expecting comma but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryAdvancePastCommaOrClosing(ReadOnlySpan<char> text, ref int index, out bool wasClosing, [NotNullWhen(false)] out string? error)
		{
			error = null;
			wasClosing = false;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == ',' || text[index] == ')')
			{
				wasClosing = text[index] == ')';
				index++;
				return true;
			}
			error = $"Expected comma or ) but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryAdvancePastClosingParenthesis(ReadOnlySpan<char> text, ref int index, [NotNullWhen(false)] out string? error, bool advancePastTrailingSpaces = true)
		{
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] == ')')
			{
				index++;
				if (advancePastTrailingSpaces)
				{
					TrySkipSpaces(text, ref index, out error);
				}
				return true;
			}
			error = $"Rule was expecting ) but found '{text[index]}' at: {GetErrorAt(text, index2)}";
			return false;
		}

		protected bool TryParseStardardString(ReadOnlySpan<char> text, ref int index, [NotNullWhen(true)] out string? result, [NotNullWhen(false)] out string? error)
		{
			result = null;
			error = null;
			int index2 = index;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] != '"')
			{
				error = $"Expected a quote but found '{text[index]}' at: {GetErrorAt(text, index2)}";
				return false;
			}
			index++;
			StringBuilder stringBuilder = new StringBuilder();
			while (index < text.Length && text[index] != '"')
			{
				stringBuilder.Append(text[index]);
				index++;
			}
			if (index >= text.Length || text[index] != '"')
			{
				error = "Expected a closing quote at: " + GetErrorAt(text, index2);
				return false;
			}
			index++;
			result = stringBuilder.ToString();
			return true;
		}

		protected bool TryAdvancePastOptionalEnum<TEnum>(ReadOnlySpan<char> text, ref int index, out TEnum? result, [NotNullWhen(false)] out string? error) where TEnum : struct
		{
			result = null;
			error = null;
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			StringBuilder stringBuilder = new StringBuilder();
			while (index < text.Length && (char.IsLetterOrDigit(text[index]) || text[index] == '_'))
			{
				stringBuilder.Append(text[index]);
				index++;
			}
			if (!TrySkipSpaces(text, ref index, out error))
			{
				return false;
			}
			if (text[index] != ')')
			{
				error = $"Expected either ')' or ',' when parsing optional enum value following {stringBuilder.ToString()}, but found '{text[index]}'";
				return false;
			}
			string text2 = stringBuilder.ToString();
			if (string.IsNullOrEmpty(text2))
			{
				return true;
			}
			if (!Enum.TryParse<TEnum>(text2, out var result2))
			{
				string text3 = StringArrayToCommaSeparatedList(Enum.GetNames(typeof(TEnum)));
				error = "Unable to parse \"" + text2 + "\" as a value of \"" + typeof(TEnum).Name + "\". Valid values are: " + text3;
				return false;
			}
			result = result2;
			return true;
		}

		private static string StringArrayToCommaSeparatedList(string[] strings)
		{
			StringBuilder stringBuilder = new StringBuilder();
			for (int i = 0; i < strings.Length; i++)
			{
				stringBuilder.Append(strings[i]);
				if (i < strings.Length - 1)
				{
					stringBuilder.Append(", ");
				}
			}
			return stringBuilder.ToString();
		}
	}

	protected class CardTemplate
	{
		[CompilerGenerated]
		private EntityDef _003CDefinition_003Ek__BackingField;

		[CompilerGenerated]
		private PhraseNode _003CName_003Ek__BackingField;

		private EntityDef Definition
		{
			[CompilerGenerated]
			set
			{
				_003CDefinition_003Ek__BackingField = value;
			}
		}

		private PhraseNode Name
		{
			[CompilerGenerated]
			set
			{
				_003CName_003Ek__BackingField = value;
			}
		}

		public PhraseNode Body { get; private set; }

		public Dictionary<HeaderID, AltTextList> Stock { get; private set; }

		public CardTemplate(EntityDef entityDef, PhraseNode name, PhraseNode body, Dictionary<HeaderID, AltTextList> stock)
		{
			Definition = entityDef;
			Name = name;
			Body = body;
			Stock = stock;
		}

		public void GetReferencedTags(out int[]? result)
		{
			List<TagID> list = new List<TagID>();
			Body.RegisterTagsUsed(list);
			foreach (AltTextList value in Stock.Values)
			{
				value.RegisterTagsUsed(list);
			}
			List<int> list2 = new List<int>();
			foreach (TagID item in list)
			{
				if (!list2.Contains((int)item))
				{
					list2.Add((int)item);
				}
			}
			result = list2.ToArray();
		}
	}

	protected class Token
	{
		public string Name { get; protected set; }

		public Token(string name)
		{
			Name = name;
		}
	}

	protected enum TagID
	{
		SDN1 = 2,
		SDN2 = 3,
		SDN3 = 2889,
		SDN4 = 2919,
		SDN5 = 2920,
		SDN6 = 2921,
		TEXT_ENT0 = 2655,
		TEXT_ENT1 = 2656,
		TEXT_ENT2 = 2657,
		TEXT_ENT3 = 2658,
		TEXT_ENT4 = 2659,
		TEXT_ENT5 = 2660,
		TEXT_ENT6 = 2661,
		ALT = 955,
		COST = 48,
		HEALTH = 45,
		ATK = 47,
		ARMOR = 292,
		DORMANT = 1518,
		DIVINE_SHIELD = 194,
		ZONE = 49,
		MAXMANA = 176
	}

	protected enum TagOwner
	{
		Entity,
		Player,
		Hero
	}

	protected class TagToken : Token
	{
		public TagID Tag { get; private set; }

		public TagOwner Owner { get; private set; }

		public TagToken(TagID tag, string name, TagOwner owner = TagOwner.Entity)
			: base(name)
		{
			Tag = tag;
			Owner = owner;
		}
	}

	protected enum ModifierID
	{
		SpellDamage,
		HealingBonus,
		AttackBonus,
		ArmorBonus,
		GenericBonus
	}

	protected enum ModifierBoldStrategy
	{
		Never,
		Always,
		WhenBoosted
	}

	protected class ModifierToken : Token
	{
		public ModifierID Modifier { get; private set; }

		public ModifierBoldStrategy BoldStrategy { get; private set; }

		public char? StartDecorationChar { get; private set; }

		public char? EndDecorationChar { get; private set; }

		public ModifierToken(ModifierID modifier, string name, ModifierBoldStrategy strategy, char? startDecoration, char? endDecoration)
			: base(name)
		{
			Modifier = modifier;
			BoldStrategy = strategy;
			StartDecorationChar = startDecoration;
			EndDecorationChar = endDecoration;
		}
	}

	protected enum HeaderID
	{
		Male,
		Female,
		Def1,
		Def2,
		Def3,
		Def4
	}

	protected enum HeaderType
	{
		Ignore,
		Definition
	}

	protected class HeaderToken : Token
	{
		public HeaderID Header { get; private set; }

		public HeaderType Type { get; private set; }

		public HeaderToken(HeaderID header, string name, HeaderType type)
			: base(name)
		{
			Header = header;
			Type = type;
		}
	}

	protected enum RuleID
	{
		Use1,
		Use2,
		Use3,
		Use4,
		Alt,
		CardName,
		An,
		Plural,
		ExpandList
	}

	protected enum RuleType
	{
		General,
		Use
	}

	protected class RuleToken : Token
	{
		public RuleID Rule { get; private set; }

		public RuleType Type { get; private set; }

		public HeaderID UseDefID { get; private set; }

		public RuleToken(RuleID rule, string name, RuleType type, HeaderID useDefID = HeaderID.Def1)
			: base(name)
		{
			Rule = rule;
			Type = type;
			UseDefID = useDefID;
		}
	}

	protected ref struct BuildContext
	{
		[Flags]
		public enum Flags
		{
			None = 0,
			HandFriendly = 1,
			HandOpponent = 2,
			Hand = 3,
			PlayFriendly = 4,
			PlayOpponent = 8,
			Play = 0xC,
			HistoryFriendly = 0x10,
			HistoryOpponent = 0x20,
			History = 0x30
		}

		[CompilerGenerated]
		private Flags _003CContext_003Ek__BackingField;

		private Flags Context
		{
			[CompilerGenerated]
			set
			{
				_003CContext_003Ek__BackingField = value;
			}
		}

		public EntityDef Definition { get; private set; }

		public Entity? Entity { get; private set; }

		public string CardID => Definition.GetCardId();

		public bool HasEntity => Entity != null;

		public int GetTag(TagID tag)
		{
			if (HasEntity)
			{
				return Entity.GetTag((int)tag);
			}
			return Definition.GetTag((int)tag);
		}

		public BuildContext(Flags context, EntityDef definition, Entity? entity)
		{
			Context = context;
			Definition = definition;
			Entity = entity;
		}
	}

	protected static readonly List<char> s_builderEscapeChars = new List<char> { '@', '$', '#', '(', ')', '"' };

	protected static readonly Dictionary<string, TagToken> s_tagLookup = new Dictionary<string, TagToken>
	{
		{
			"1",
			new TagToken(TagID.SDN1, "1")
		},
		{
			"2",
			new TagToken(TagID.SDN2, "2")
		},
		{
			"3",
			new TagToken(TagID.SDN3, "3")
		},
		{
			"4",
			new TagToken(TagID.SDN4, "4")
		},
		{
			"5",
			new TagToken(TagID.SDN5, "5")
		},
		{
			"6",
			new TagToken(TagID.SDN6, "6")
		},
		{
			"TEXT_ENT0",
			new TagToken(TagID.TEXT_ENT0, "TEXT_ENT0")
		},
		{
			"TEXT_ENT1",
			new TagToken(TagID.TEXT_ENT1, "TEXT_ENT1")
		},
		{
			"TEXT_ENT2",
			new TagToken(TagID.TEXT_ENT2, "TEXT_ENT2")
		},
		{
			"TEXT_ENT3",
			new TagToken(TagID.TEXT_ENT3, "TEXT_ENT3")
		},
		{
			"TEXT_ENT4",
			new TagToken(TagID.TEXT_ENT4, "TEXT_ENT4")
		},
		{
			"TEXT_ENT5",
			new TagToken(TagID.TEXT_ENT5, "TEXT_ENT5")
		},
		{
			"TEXT_ENT6",
			new TagToken(TagID.TEXT_ENT6, "TEXT_ENT6")
		},
		{
			"ALT",
			new TagToken(TagID.ALT, "ALT")
		},
		{
			"COST",
			new TagToken(TagID.COST, "COST")
		},
		{
			"HEALTH",
			new TagToken(TagID.HEALTH, "HEALTH")
		},
		{
			"ATK",
			new TagToken(TagID.ATK, "ATK")
		},
		{
			"ARMOR",
			new TagToken(TagID.ARMOR, "ARMOR")
		},
		{
			"DORMANT",
			new TagToken(TagID.DORMANT, "DORMANT")
		},
		{
			"DIVINE_SHIELD",
			new TagToken(TagID.DIVINE_SHIELD, "DIVINE_SHIELD")
		},
		{
			"ZONE",
			new TagToken(TagID.ZONE, "ZONE")
		},
		{
			"MAXMANA",
			new TagToken(TagID.MAXMANA, "MAXMANA", TagOwner.Player)
		}
	};

	protected static readonly string[] s_tagKeys = s_tagLookup.Keys.ToArray();

	protected static Dictionary<string, ModifierToken> s_modifierLookup = new Dictionary<string, ModifierToken>
	{
		{
			"S",
			new ModifierToken(ModifierID.SpellDamage, "S", ModifierBoldStrategy.WhenBoosted, '*', '*')
		},
		{
			"H",
			new ModifierToken(ModifierID.HealingBonus, "H", ModifierBoldStrategy.Never, '*', '*')
		},
		{
			"A",
			new ModifierToken(ModifierID.AttackBonus, "A", ModifierBoldStrategy.Never, '*', '*')
		},
		{
			"D",
			new ModifierToken(ModifierID.ArmorBonus, "D", ModifierBoldStrategy.Never, '*', '*')
		},
		{
			"G",
			new ModifierToken(ModifierID.GenericBonus, "G", ModifierBoldStrategy.Never, '*', '*')
		}
	};

	protected static readonly string[] s_modKeys = s_modifierLookup.Keys.ToArray();

	protected static readonly Dictionary<string, HeaderToken> s_headerLookup = new Dictionary<string, HeaderToken>
	{
		{
			"MALE",
			new HeaderToken(HeaderID.Male, "MALE", HeaderType.Ignore)
		},
		{
			"FEMALE",
			new HeaderToken(HeaderID.Female, "FEMALE", HeaderType.Ignore)
		},
		{
			"DEF1",
			new HeaderToken(HeaderID.Def1, "DEF1", HeaderType.Definition)
		},
		{
			"DEF2",
			new HeaderToken(HeaderID.Def2, "DEF2", HeaderType.Definition)
		},
		{
			"DEF3",
			new HeaderToken(HeaderID.Def3, "DEF3", HeaderType.Definition)
		},
		{
			"DEF4",
			new HeaderToken(HeaderID.Def4, "DEF4", HeaderType.Definition)
		}
	};

	protected static readonly string[] s_headerKeys = s_headerLookup.Keys.ToArray();

	protected static readonly Dictionary<string, RuleToken> s_ruleLookup = new Dictionary<string, RuleToken>
	{
		{
			"1",
			new RuleToken(RuleID.Use1, "1", RuleType.Use)
		},
		{
			"2",
			new RuleToken(RuleID.Use2, "2", RuleType.Use, HeaderID.Def2)
		},
		{
			"3",
			new RuleToken(RuleID.Use3, "3", RuleType.Use, HeaderID.Def3)
		},
		{
			"4",
			new RuleToken(RuleID.Use4, "4", RuleType.Use, HeaderID.Def4)
		},
		{
			"ALT",
			new RuleToken(RuleID.Alt, "ALT", RuleType.General)
		},
		{
			"NAME",
			new RuleToken(RuleID.CardName, "NAME", RuleType.General)
		},
		{
			"AN",
			new RuleToken(RuleID.An, "AN", RuleType.General)
		},
		{
			"PL",
			new RuleToken(RuleID.Plural, "PL", RuleType.General)
		},
		{
			"EXPANDLIST",
			new RuleToken(RuleID.ExpandList, "EXPANDLIST", RuleType.General)
		}
	};

	protected static readonly string[] s_ruleKeys = s_ruleLookup.Keys.ToArray();

	protected CardTemplate? m_template;

	protected int[]? m_referencedTags;

	private static bool DEBUG_TAGS = false;

	private static bool DEBUG_NODES = false;

	private static bool DEBUG_PARSER = false;

	protected void LazyInitialize(EntityDef entityDef)
	{
		if (m_template == null)
		{
			Parser parser = new Parser(entityDef);
			string text = CardTextBuilder.GetRawCardName(entityDef) ?? ("Unknown: " + entityDef.GetCardId());
			string text2 = GetRawCardText(in entityDef) ?? ("Unknown: " + entityDef.GetCardId());
			m_template = parser.CreateTemplate(text.AsSpan(), text2.AsSpan());
			m_template.GetReferencedTags(out m_referencedTags);
		}
	}

	protected string GetRawCardText(in EntityDef definition)
	{
		return CardTextBuilder.GetRawCardTextInHand(definition.GetCardId());
	}

	public override string BuildCardName(Entity entity)
	{
		return TextUtils.TryFormat(CardTextBuilder.GetDefaultCardName(entity.GetEntityDef()), entity.GetTag(GAME_TAG.CARD_NAME_DATA_1));
	}

	public override string BuildCardName(EntityDef entityDef)
	{
		return TextUtils.TryFormat(CardTextBuilder.GetDefaultCardName(entityDef), entityDef.GetTag(GAME_TAG.CARD_NAME_DATA_1));
	}

	public override string BuildCardTextInHand(EntityDef entityDef)
	{
		LazyInitialize(entityDef);
		BuildContext context = new BuildContext(BuildContext.Flags.None, entityDef, null);
		return m_template.Body.BuildText(context);
	}

	public override string BuildCardTextInHand(Entity entity)
	{
		LazyInitialize(entity.GetEntityDef());
		BuildContext.Flags flags = BuildContext.Flags.None;
		bool flag = entity.GetController().IsFriendlySide();
		flags = (BuildContext.Flags)((entity.GetZone() != TAG_ZONE.PLAY) ? ((int)flags | (flag ? 1 : 2)) : ((int)flags | (flag ? 4 : 8)));
		BuildContext context = new BuildContext(flags, entity.GetEntityDef(), entity);
		return m_template.Body.BuildText(context);
	}

	public override bool ContainsBonusDamageToken(Entity entity)
	{
		return TextUtils.HasBonusDamage(CardTextBuilder.GetRawCardTextInHand(entity.GetCardId()));
	}

	public override bool ContainsBonusHealingToken(Entity entity)
	{
		return TextUtils.HasBonusHealing(CardTextBuilder.GetRawCardTextInHand(entity.GetCardId()));
	}

	public override string BuildCardTextInHistory(Entity entity)
	{
		CardTextHistoryData cardTextHistoryData = entity.GetCardTextHistoryData();
		if (cardTextHistoryData == null)
		{
			Log.All.Print("CardTextBuilder.BuildCardTextInHistory: entity {0} does not have a CardTextHistoryData object.", entity.GetEntityId());
			return "";
		}
		EntityDef entityDef = entity.GetEntityDef();
		string rawCardTextInHand = CardTextBuilder.GetRawCardTextInHand(entity.GetCardId() ?? entityDef.GetCardId());
		return TextUtils.TransformCardText(entity, cardTextHistoryData, rawCardTextInHand);
	}

	public override CardTextHistoryData CreateCardTextHistoryData()
	{
		return new CardTextHistoryData();
	}

	public override string GetTargetingArrowText(Entity entity)
	{
		CardDbfRecord cardRecord = GameDbf.GetIndex().GetCardRecord(entity.GetCardId());
		if (cardRecord == null || cardRecord.TargetArrowText == null)
		{
			return string.Empty;
		}
		return TextUtils.TransformCardText(entity, cardRecord.TargetArrowText.GetString());
	}

	public override void OnTagChange(Card card, TagDelta tagChange)
	{
		if (card == null)
		{
			return;
		}
		Actor actor = card.GetActor();
		if (!(actor == null))
		{
			if (m_referencedTags != null && m_referencedTags.Contains(tagChange.tag))
			{
				actor.UpdatePowersText();
			}
			else
			{
				base.OnTagChange(card, tagChange);
			}
		}
	}
}
