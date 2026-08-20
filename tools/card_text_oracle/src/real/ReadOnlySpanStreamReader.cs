using System;
using System.IO;

public class ReadOnlySpanStreamReader : IDisposable
{
	private StreamReader m_streamReader;

	private char[] m_readBuffer;

	private readonly int m_capacity;

	private int m_position;

	private int m_size;

	private bool m_fileHasMoreContent;

	public ReadOnlySpanStreamReader(string path)
	{
		m_capacity = 1024;
		Init(path);
	}

	public void Dispose()
	{
		m_streamReader.Dispose();
	}

	public bool ReadLine(ref ReadOnlySpan<char> line)
	{
		if (!m_fileHasMoreContent && m_position >= m_size)
		{
			return false;
		}
		if (m_position >= m_size)
		{
			m_size = 0;
			ReadFromFile();
		}
		if (!m_fileHasMoreContent && m_size == 0)
		{
			return false;
		}
		int num = IndexOfNewLine();
		if (num == -1)
		{
			int size = m_size - m_position;
			int num2 = m_position;
			int num3 = 0;
			while (num2 < m_size)
			{
				m_readBuffer[num3] = m_readBuffer[num2];
				num2++;
				num3++;
			}
			m_size = size;
			ReadFromFile();
			num = IndexOfNewLine();
			if (num == -1)
			{
				num = m_size;
			}
		}
		int length = num - m_position;
		line = new ReadOnlySpan<char>(m_readBuffer, m_position, length);
		m_position = num;
		SkipNewline();
		return true;
	}

	private void Init(string path)
	{
		m_readBuffer = new char[m_capacity];
		m_streamReader = new StreamReader(path);
		m_fileHasMoreContent = true;
		m_size = 0;
		m_position = 0;
		ReadFromFile();
	}

	private void ReadFromFile()
	{
		int num = m_capacity - m_size;
		if (num <= 0)
		{
			m_size = 0;
			num = m_capacity;
		}
		int val = m_streamReader.Read(m_readBuffer, m_size, num);
		m_fileHasMoreContent = m_streamReader.Peek() != -1;
		m_position = 0;
		m_size += Math.Max(0, val);
		SkipNewline();
	}

	private int IndexOfNewLine()
	{
		for (int i = m_position; i < m_size; i++)
		{
			if (m_readBuffer[i] == '\r' || m_readBuffer[i] == '\n')
			{
				return i;
			}
		}
		return -1;
	}

	private void SkipNewline()
	{
		while (m_position < m_size && (m_readBuffer[m_position] == '\r' || m_readBuffer[m_position] == '\n'))
		{
			m_position++;
		}
	}
}
