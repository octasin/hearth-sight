using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using Blizzard.T5.Core;
using Blizzard.T5.Core.Utils;
using Blizzard.T5.Logging;
using MiniJSON;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.Networking;
using UnityEngine.UI;
using Blizzard.T5.MaterialService.Extensions;


public partial class AlphaTool : MonoBehaviour
{
	private struct OpenFileName
	{
		public int lStructSize;
		public IntPtr hwndOwner;
		public IntPtr hInstance;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpstrFilter;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpstrCustomFilter;
		public int nMaxCustFilter;
		public int nFilterIndex;
		public IntPtr lpstrFile;
		public int nMaxFile;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpstrFileTitle;
		public int nMaxFileTitle;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpstrInitialDir;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpstrTitle;
		public int Flags;
		public short nFileOffset;
		public short nFileExtension;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpstrDefExt;
		public IntPtr lCustData;
		public IntPtr lpfnHook;
		[MarshalAs(UnmanagedType.LPWStr)]
		public string lpTemplateName;
		public IntPtr pvReserved;
		public int dwReserved;
		public int FlagsEx;
	}

	[DllImport("comdlg32.dll", CharSet = CharSet.Unicode, SetLastError = true)]
	private static extern bool GetOpenFileNameW(ref AlphaTool.OpenFileName ofn);

	private static string ShowOpenFileDialog(string title, string filter)
	{
		const int MAX_PATH = 32768;
		if (string.IsNullOrEmpty(filter))
		{
			filter = "All Files (*.*)\0*.*\0\0";
		}
		else if (!filter.EndsWith("\0\0", StringComparison.Ordinal))
		{
			filter += "\0";
		}
		IntPtr fileBuffer = Marshal.AllocHGlobal(MAX_PATH * 2);
		try
		{
			Marshal.Copy(new byte[MAX_PATH * 2], 0, fileBuffer, MAX_PATH * 2);
			AlphaTool.OpenFileName ofn = default(AlphaTool.OpenFileName);
			ofn.lStructSize = Marshal.SizeOf(ofn);
			ofn.lpstrFilter = filter;
			ofn.nFilterIndex = 1;
			ofn.lpstrFile = fileBuffer;
			ofn.nMaxFile = MAX_PATH;
			ofn.lpstrTitle = title;
			ofn.lpstrDefExt = "json";
			ofn.Flags = 0x00001000 | 0x00000800; // OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST
			if (AlphaTool.GetOpenFileNameW(ref ofn))
			{
				return Marshal.PtrToStringUni(fileBuffer);
			}
			return null;
		}
		finally
		{
			Marshal.FreeHGlobal(fileBuffer);
		}
	}
}
