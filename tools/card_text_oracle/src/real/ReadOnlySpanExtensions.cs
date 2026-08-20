using System;

public static class ReadOnlySpanExtensions
{
	public ref struct SplitEnumerator
	{
		private ReadOnlySpan<char> m_stringSpan;

		private ReadOnlySpan<char> m_delimiter;

		public ReadOnlySpan<char> Current { get; private set; }

		public SplitEnumerator(ReadOnlySpan<char> stringSpan, ReadOnlySpan<char> delimiters)
		{
			m_stringSpan = stringSpan;
			m_delimiter = delimiters;
			Current = default(ReadOnlySpan<char>);
		}

		public SplitEnumerator GetEnumerator()
		{
			return this;
		}

		public bool MoveNext()
		{
			ReadOnlySpan<char> stringSpan = m_stringSpan;
			if (stringSpan.Length == 0)
			{
				return false;
			}
			int num = stringSpan.IndexOfAny(m_delimiter);
			if (num == -1)
			{
				m_stringSpan = ReadOnlySpan<char>.Empty;
				Current = stringSpan;
				return true;
			}
			Current = stringSpan.Slice(0, num);
			m_stringSpan = stringSpan.Slice(num + 1);
			return true;
		}
	}

	public static SplitEnumerator Split(this ReadOnlySpan<char> span, ReadOnlySpan<char> delimiters)
	{
		return new SplitEnumerator(span, delimiters);
	}

	public static bool HasNonSpaceCharacter(this ReadOnlySpan<char> span)
	{
		int length = span.Length;
		bool result = false;
		for (int i = 0; i < length; i++)
		{
			if (span[i] != ' ')
			{
				result = true;
				break;
			}
		}
		return result;
	}
}
