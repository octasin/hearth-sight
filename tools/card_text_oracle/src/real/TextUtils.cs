using System;
using System.Text;
using System.Text.RegularExpressions;

public static class TextUtils
{
	public class TransformCardTextParams
	{
		public int DamageBonus { get; set; }

		public int DamageBonusDouble { get; set; }

		public int HealingBonus { get; set; }

		public int HealingDouble { get; set; }

		public int AttackBonus { get; set; }

		public int ArmorBonus { get; set; }
	}

	private static StringBuilder s_textBuffer = new StringBuilder(128);

	private static readonly Regex s_infinityRegex = new Regex("\\d+", RegexOptions.Compiled);

	private static readonly int s_infinityMinDigits = GameUtils.INFINTY_THRESHOLD.ToString().Length;

	public static string TryFormat(string format, params object[] args)
	{
		try
		{
			return string.Format(format, args);
		}
		catch (Exception exception)
		{
			int num = 0;
			if (args != null && args.Length != 0)
			{
				num = args.Length;
			}
			Log.TextUtils?.PrintException(exception, $"String.Format Exception format:\"{format}\", argCount:{num}");
			return format;
		}
	}

	public static string DecodeWhitespaces(string text)
	{
		text = text.Replace("\\n", "\n");
		text = text.Replace("\\t", "\t");
		return text;
	}

	public static int CalcualteDecodedWhitespaceSpanLength(ReadOnlySpan<char> text)
	{
		int num = 0;
		for (int i = 0; i < text.Length; i++)
		{
			if (text[i] == '\\' && i < text.Length - 1 && (text[i + 1] == 'n' || text[i + 1] == 't'))
			{
				num++;
				i++;
			}
			else
			{
				num++;
			}
		}
		return num;
	}

	public static void DecodeWhitespaceInSpan(ReadOnlySpan<char> originalText, Span<char> buffer)
	{
		buffer.Clear();
		int num = 0;
		for (int i = 0; i < originalText.Length; i++)
		{
			if (num >= buffer.Length)
			{
				Log.TextUtils?.PrintError($"Error in DecodeWhitespaceInSpan, buffer of length {buffer.Length} is not long enough");
				buffer.Clear();
				break;
			}
			if (originalText[i] == '\\' && i < originalText.Length - 1)
			{
				if (originalText[i + 1] == 'n')
				{
					buffer[num++] = '\n';
					i++;
					continue;
				}
				if (originalText[i + 1] == 't')
				{
					buffer[num++] = '\t';
					i++;
					continue;
				}
			}
			buffer[num++] = originalText[i];
		}
	}

	public static string TransformCardText(Entity entity, string text)
	{
		TransformCardTextParams transformCardTextParams = new TransformCardTextParams
		{
			DamageBonus = entity.GetDamageBonus(),
			DamageBonusDouble = entity.GetDamageBonusDouble(),
			HealingBonus = entity.GetHealingBonus(),
			HealingDouble = entity.GetHealingDouble(),
			AttackBonus = entity.GetAttackBonus(),
			ArmorBonus = entity.GetArmorBonus()
		};
		if (entity.IsSpell() && entity.HasTag(GAME_TAG.SUPPRESS_SPELL_POWER_IN_TEXT))
		{
			transformCardTextParams.DamageBonus = 0;
			transformCardTextParams.DamageBonusDouble = 0;
		}
		return TransformCardText(text, transformCardTextParams);
	}

	public static string TransformCardText(Entity entity, CardTextHistoryData historyData, string text)
	{
		TransformCardTextParams transformCardTextParams = new TransformCardTextParams
		{
			DamageBonus = historyData.m_damageBonus,
			DamageBonusDouble = historyData.m_damageBonusDouble,
			HealingBonus = historyData.m_healingBonus,
			HealingDouble = historyData.m_healingDouble,
			AttackBonus = historyData.m_attackBonus,
			ArmorBonus = historyData.m_armorBonus
		};
		if (entity.IsSpell() && entity.HasTag(GAME_TAG.SUPPRESS_SPELL_POWER_IN_TEXT))
		{
			transformCardTextParams.DamageBonus = 0;
			transformCardTextParams.DamageBonusDouble = 0;
		}
		return TransformCardText(text, transformCardTextParams);
	}

	public static string TransformCardText(string text, TransformCardTextParams parameters = null)
	{
		string str = (DoesStringRequireTransformation(text) ? TransformCardTextImpl(text, parameters) : text);
		str = GameStrings.ParseLanguageRules(str);
		GameMgr gameMgr = GameMgr.Get();
		if (gameMgr != null && !gameMgr.IsBattlegrounds())
		{
			str = ParseTextForInfinity(str);
		}
		return str;
	}

	public static string ParseTextForInfinity(string text)
	{
		int num = 0;
		bool flag = false;
		for (int i = 0; i < text.Length; i++)
		{
			if (text[i] >= '0' && text[i] <= '9')
			{
				if (++num >= s_infinityMinDigits)
				{
					flag = true;
					break;
				}
			}
			else
			{
				num = 0;
			}
		}
		if (!flag)
		{
			return text;
		}
		return s_infinityRegex.Replace(text, (Match match) => (int.TryParse(match.Value, out var result) && result >= GameUtils.INFINTY_THRESHOLD && result <= 2147483647) ? "∞" : match.Value);
	}

	public static string ToHexString(this byte[] bytes)
	{
		char[] array = new char[bytes.Length * 2];
		for (int i = 0; i < bytes.Length; i++)
		{
			int num = bytes[i] >> 4;
			array[i * 2] = (char)(55 + num + ((num - 10 >> 31) & -7));
			num = bytes[i] & 0xF;
			array[i * 2 + 1] = (char)(55 + num + ((num - 10 >> 31) & -7));
		}
		return new string(array);
	}

	public static string ToHexString(string str)
	{
		return Encoding.UTF8.GetBytes(str).ToHexString();
	}

	public static string FromHexString(string str)
	{
		if (str.Length % 2 == 1)
		{
			throw new Exception("Hex string must have an even number of digits");
		}
		byte[] array = new byte[str.Length >> 1];
		for (int i = 0; i < str.Length >> 1; i++)
		{
			array[i] = (byte)((GetHexValue(str[i << 1]) << 4) + GetHexValue(str[(i << 1) + 1]));
		}
		return Encoding.UTF8.GetString(array);
	}

	private static int GetHexValue(char hex)
	{
		return hex - ((hex < ':') ? 48 : 55);
	}

	public static bool HasBonusDamage(string powersText)
	{
		return HasBonusToken(powersText, '$');
	}

	public static bool HasBonusHealing(string powersText)
	{
		return HasBonusToken(powersText, '#');
	}

	private static bool HasBonusToken(string powersText, char token)
	{
		if (powersText == null)
		{
			return false;
		}
		for (int i = 0; i < powersText.Length; i++)
		{
			if (powersText[i] != token)
			{
				continue;
			}
			int j;
			for (j = ++i; j < powersText.Length; j++)
			{
				char num = powersText[j];
				bool flag = char.IsDigit(num);
				bool flag2 = num == '@';
				bool flag3 = false;
				if (num == '{' && j + 1 < powersText.Length)
				{
					char c = powersText[j + 1];
					if ((c == '0' || c == '1') && j + 2 < powersText.Length)
					{
						flag3 = powersText[j + 2] == '}';
						if (flag3)
						{
							j += 2;
						}
					}
				}
				if (!flag && !flag2 && !flag3)
				{
					break;
				}
			}
			if (j != i)
			{
				return true;
			}
		}
		return false;
	}

	public static string StripHTMLTags(string input)
	{
		if (string.IsNullOrEmpty(input))
		{
			return input;
		}
		return Regex.Replace(input, "<.*?>", string.Empty);
	}

	private static bool DoesStringRequireTransformation(string powersText)
	{
		if (!powersText.Contains("$", StringComparison.Ordinal))
		{
			return powersText.Contains("#", StringComparison.Ordinal);
		}
		return true;
	}

	private static string TransformCardTextImpl(string powersText, TransformCardTextParams parameters = null)
	{
		int num = parameters?.DamageBonus ?? 0;
		int num2 = parameters?.DamageBonusDouble ?? 0;
		int num3 = parameters?.HealingBonus ?? 0;
		int num4 = parameters?.HealingDouble ?? 0;
		int b = parameters?.AttackBonus ?? 0;
		int num5 = parameters?.ArmorBonus ?? 0;
		if (powersText == null)
		{
			return string.Empty;
		}
		if (powersText == string.Empty)
		{
			return string.Empty;
		}
		s_textBuffer.Clear();
		bool flag = num != 0 || num2 > 0;
		bool flag2 = num3 != 0 || num4 > 0;
		for (int i = 0; i < powersText.Length; i++)
		{
			char c = powersText[i];
			if (c != '$' && c != '#')
			{
				s_textBuffer.Append(c);
				continue;
			}
			i++;
			if (i < powersText.Length)
			{
				char c2 = powersText[i];
				if (c2 == 'a' || c2 == 'd')
				{
					c = c2;
					i++;
				}
			}
			int j;
			for (j = i; j < powersText.Length; j++)
			{
				char c3 = powersText[j];
				if (c3 < '0' || c3 > '9')
				{
					break;
				}
			}
			if (j == i)
			{
				continue;
			}
			int num6 = int.Parse(powersText.AsSpan(i, j - i));
			switch (c)
			{
			case '$':
			{
				num6 = SafeAddInt(num6, num);
				for (int l = 0; l < num2; l++)
				{
					num6 = SafeAddInt(num6, num6);
				}
				if (num6 < 0)
				{
					num6 = 0;
				}
				break;
			}
			case '#':
			{
				num6 = SafeAddInt(num6, num3);
				for (int k = 0; k < num4; k++)
				{
					num6 = SafeAddInt(num6, num6);
				}
				break;
			}
			case 'a':
				num6 = SafeAddInt(num6, b);
				if (num6 < 0)
				{
					num6 = 0;
				}
				break;
			case 'd':
				num6 += num5;
				if (num6 < 0)
				{
					num6 = 0;
				}
				break;
			}
			if ((flag && c == '$') || (flag2 && c == '#'))
			{
				s_textBuffer.Append('*');
				s_textBuffer.Append(num6);
				s_textBuffer.Append('*');
			}
			else
			{
				s_textBuffer.Append(num6);
			}
			i = j - 1;
		}
		return s_textBuffer.ToString();
	}

	public static int SafeAddInt(int a, int b)
	{
		if (b > 0 && a > 2147483647 - b)
		{
			return 2147483647;
		}
		if (b < 0 && a < -2147483648 - b)
		{
			return -2147483648;
		}
		return a + b;
	}
}
