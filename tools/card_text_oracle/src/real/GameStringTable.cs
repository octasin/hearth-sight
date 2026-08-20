using System;
using System.Collections.Generic;
using System.IO;
using Assets;
using UnityEngine;

public class GameStringTable
{
	public class Entry
	{
		public string m_key;

		public string m_value;
	}

	public class Header
	{
		public int m_entryStartIndex = -1;

		public int m_keyIndex = -1;

		public int m_valueIndex = -1;
	}

	private delegate string FilePathFromCategoryCallback(Global.GameStringCategory cat, Locale locale, bool native);

	public const string KEY_FIELD_NAME = "TAG";

	public const string VALUE_FIELD_NAME = "TEXT";

	private Global.GameStringCategory m_category;

	private Dictionary<string, string> m_table = new Dictionary<string, string>();

	public bool Load(Global.GameStringCategory cat, bool native = false)
	{
		string filePathWithLoadOrder = GetFilePathWithLoadOrder(cat, native, GetFilePathFromCategory);
		string filePathWithLoadOrder2 = GetFilePathWithLoadOrder(cat, native, GetAudioFilePathFromCategory);
		return Load(cat, filePathWithLoadOrder, filePathWithLoadOrder2);
	}

	public bool Load(Global.GameStringCategory cat, Locale locale, bool native = false)
	{
		string filePathFromCategory = GetFilePathFromCategory(cat, locale, native);
		string audioFilePathFromCategory = GetAudioFilePathFromCategory(cat, locale, native);
		return Load(cat, filePathFromCategory, audioFilePathFromCategory);
	}

	public bool Load(Global.GameStringCategory cat, string path, string audioPath)
	{
		m_category = Global.GameStringCategory.INVALID;
		m_table.Clear();
		if (File.Exists(path) && !LoadFile(path))
		{
			Error.AddDevWarningNonRepeating("GameStrings Error", "GameStringTable.Load() - Failed to load {0} for category {1}.", path, cat);
			return false;
		}
		if (File.Exists(audioPath) && !LoadFile(audioPath))
		{
			Error.AddDevWarningNonRepeating("GameStrings Error", "GameStringTable.Load() - Failed to load {0} for category {1}.", audioPath, cat);
			return false;
		}
		if (m_table.Count == 0)
		{
			Error.AddDevWarningNonRepeating("GameStrings Error", "GameStringTable.Load() - There are no entries for category {0} - path: {1}.", cat, path);
			return false;
		}
		m_category = cat;
		return true;
	}

	public string Get(string key)
	{
		m_table.TryGetValue(key, out var value);
		return value;
	}

	public Dictionary<string, string> GetAll()
	{
		return m_table;
	}

	public Global.GameStringCategory GetCategory()
	{
		return m_category;
	}

	public bool LoadFile(string path)
	{
		Header header = null;
		bool flag = false;
		try
		{
			using ReadOnlySpanStreamReader readOnlySpanStreamReader = new ReadOnlySpanStreamReader(path);
			int num = 0;
			ReadOnlySpan<char> line = null;
			while (readOnlySpanStreamReader.ReadLine(ref line))
			{
				num++;
				if (!flag)
				{
					header = LoadFileHeader(line);
					flag = header != null;
				}
				else
				{
					LoadEntry(header, line, num, path);
				}
			}
		}
		catch (Exception ex)
		{
			Debug.LogWarning($"GameStringTable.LoadFile() - Failed to read \"{path}\".\n\nException: {ex.Message}");
			return false;
		}
		if (!flag)
		{
			Debug.LogWarning($"GameStringTable.LoadFile() - \"{path}\" had a malformed header.");
			return false;
		}
		return true;
	}

	private static string GetFilePathWithLoadOrder(Global.GameStringCategory cat, bool native, FilePathFromCategoryCallback pathCallback)
	{
		Locale actualLocale = Localization.GetActualLocale();
		string text = pathCallback(cat, actualLocale, native);
		if (File.Exists(text))
		{
			return text;
		}
		Log.Downloader.PrintDebug("category {0}, native {1}, locale {2}, path {3}.", cat, native, Localization.GetLocaleName(), text);
		return null;
	}

	private static string GetFilePathFromCategory(Global.GameStringCategory cat, Locale locale, bool native)
	{
		string fileName = $"{cat}.txt";
		return GameStrings.GetAssetPath(locale, fileName, native);
	}

	private static string GetAudioFilePathFromCategory(Global.GameStringCategory cat, Locale locale, bool native)
	{
		string fileName = $"{cat}_AUDIO.txt";
		return GameStrings.GetAssetPath(locale, fileName, native);
	}

	private static Header LoadFileHeader(ReadOnlySpan<char> lineSpan)
	{
		if (lineSpan.Length == 0)
		{
			return null;
		}
		if (lineSpan[0] == '#')
		{
			return null;
		}
		Header header = new Header();
		ReadOnlySpan<char> span = lineSpan;
		Span<char> span2 = stackalloc char[1] { '\t' };
		ReadOnlySpanExtensions.SplitEnumerator splitEnumerator = span.Split(span2);
		int num = 0;
		ReadOnlySpanExtensions.SplitEnumerator enumerator = splitEnumerator.GetEnumerator();
		while (enumerator.MoveNext())
		{
			ReadOnlySpan<char> current = enumerator.Current;
			if (current.Equals("TAG".AsSpan(), StringComparison.InvariantCulture))
			{
				header.m_keyIndex = num;
				if (header.m_valueIndex >= 0)
				{
					break;
				}
			}
			else if (current.Equals("TEXT".AsSpan(), StringComparison.InvariantCulture))
			{
				header.m_valueIndex = num;
				if (header.m_keyIndex >= 0)
				{
					break;
				}
			}
			num++;
		}
		if (header.m_keyIndex < 0 && header.m_valueIndex < 0)
		{
			return null;
		}
		return header;
	}

	private void LoadEntry(Header header, ReadOnlySpan<char> lineSpan, int lineNum, string path)
	{
		if (lineSpan.Length == 0 || lineSpan[0] == '#' || !lineSpan.HasNonSpaceCharacter())
		{
			return;
		}
		ReadOnlySpan<char> span = lineSpan;
		Span<char> span2 = stackalloc char[1] { '\t' };
		ReadOnlySpanExtensions.SplitEnumerator splitEnumerator = span.Split(span2);
		string text = null;
		string text2 = null;
		int num = 0;
		bool flag = false;
		bool flag2 = false;
		ReadOnlySpanExtensions.SplitEnumerator enumerator = splitEnumerator.GetEnumerator();
		while (enumerator.MoveNext())
		{
			ReadOnlySpan<char> current = enumerator.Current;
			if (num == header.m_keyIndex)
			{
				text = current.ToString();
				flag = true;
			}
			else if (num == header.m_valueIndex)
			{
				text2 = TextUtils.DecodeWhitespaces(current.Trim().ToString());
				flag2 = true;
			}
			if (flag && flag2)
			{
				break;
			}
			num++;
		}
		if (string.IsNullOrEmpty(text))
		{
			if (!string.IsNullOrEmpty(text2))
			{
				string text3 = lineSpan.ToString();
				Debug.LogErrorFormat("GameStringTable loading bad line #{0} of file {1} <{2}>", lineNum, path, text3);
			}
		}
		else
		{
			text2 = text2 ?? string.Empty;
			if (flag)
			{
				m_table[text] = (flag2 ? text2 : string.Empty);
			}
		}
	}
}
