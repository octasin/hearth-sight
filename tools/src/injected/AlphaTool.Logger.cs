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
	private void InitLogger()
	{
		if (this.m_logger == null)
		{
			var logSystem = LogSystem.Get();
			if (logSystem == null)
			{
				UnityEngine.Debug.Log("[inject] LogSystem.Get() returned null, skipping logger init");
				return;
			}
			LogInfo logInfo = new LogInfo();
			logInfo.m_name = "AlphaTool";
			logInfo.m_defaultLevel = Blizzard.T5.Logging.LogLevel.Debug;
			logInfo.m_consolePrinting = false;
			logInfo.m_filePrinting = true;
			logInfo.m_alwaysPrintErrors = true;
			this.m_logger = logSystem.CreateLogger("AlphaTool", logInfo);
		}
	}

	public void Debug(string param)
	{
		if (this.m_logger != null)
		{
			this.m_logger.Log(Blizzard.T5.Core.LogLevel.Information, "[inject] " + param, Array.Empty<object>());
		}
		Console.WriteLine("[" + DateTime.Now.ToString("HH:mm:ss") + "] [inject] " + param);
	}

	public void Debug(int param)
	{
		this.Debug(param.ToString());
	}
}
