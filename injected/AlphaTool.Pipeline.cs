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
	private static bool GetBool(Dictionary<string, object> dict, string key, bool defaultValue)
	{
		// 1. 检查键是否存在且不为 null
		if (dict.TryGetValue(key, out object val) && val != null)
		{
			// 2. 如果已经是布尔类型，直接返回
			if (val is bool b) return b;

			// 3. 兼容字符串 "1"、"true"、"0"、"false" 以及数字 1, 0
			string s = val.ToString().Trim().ToLower();
			if (s == "1" || s == "true") return true;
			if (s == "0" || s == "false") return false;
		}

		// 4. 找不到键或解析失败，返回默认值
		return defaultValue;
	}
	private static int GetInt(Dictionary<string, object> dict, string key, int defaultValue)
	{
		if (dict.TryGetValue(key, out object val) && val != null)
		{
			// 即使传入的是字符串形式的数字，也能安全转换
			if (int.TryParse(val.ToString(), out int result))
				return result;
		}
		return defaultValue;
	}
	private static T GetEnum<T>(Dictionary<string, object> dict, string key, T defaultValue) where T : struct
	{
		if (dict.TryGetValue(key, out object val) && val != null)
		{
			// 1. 如果输入已经是该枚举类型
			if (val is T result) return result;

			string s = val.ToString();
			// 2. 尝试作为字符串名称解析 (例如 "GOLDEN") 或作为数字解析 (例如 "1")
			if (Enum.TryParse<T>(s, true, out T parsed))
			{
				return parsed;
			}
		}
		return defaultValue;
	}
	private static float GetFloat(Dictionary<string, object> dict, string key, float defaultValue)
	{
		if (dict.TryGetValue(key, out object val) && val != null)
		{
			// 尝试解析字符串或直接转换数字
			if (float.TryParse(val.ToString(), out float result))
			{
				return result;
			}
		}
		return defaultValue;
	}
	private static string GetString(Dictionary<string, object> dict, string key, string defaultValue, bool ignoreEmpty = true)
	{
		if (dict.TryGetValue(key, out object val) && val != null)
		{
			string s = val.ToString();
			// 如果 ignoreEmpty 为 true，则空字符串也会触发返回默认值
			if (!ignoreEmpty || !string.IsNullOrEmpty(s))
			{
				return s;
			}
		}
		return defaultValue;
	}
	private IEnumerator WaitForSceneMgr(float timeoutSec = 60f)
	{
		float start = Time.realtimeSinceStartup;
		while (true)
		{
			try { if (SceneMgr.Get() != null) yield break; }
			catch (Exception ex) { UnityEngine.Debug.LogWarning($"[inject] WaitForSceneMgr — SceneMgr.Get() threw: {ex.Message}"); }
			if (Time.realtimeSinceStartup - start > timeoutSec)
			{
				this.Debug("Timeout waiting for SceneMgr — proceeding anyway");
				yield break;
			}
			yield return null;
		}
	}

	private IEnumerator DumpAllCardIds()
	{
		yield return new WaitForSecondsRealtime(2f);
		yield return this.StartCoroutine(this.WaitForSceneMgr());
		try { DefLoader.Get().Initialize(); }
		catch (Exception ex)
		{
			UnityEngine.Debug.LogError($"[inject] DumpAllCardIds - DefLoader.Initialize() failed: {ex}");
			yield break;
		}

		var allDefs = DefLoader.Get().GetAllEntityDefs();
		if (allDefs == null)
		{
			this.Debug("GetAllEntityDefs returned null in DumpAllCardIds");
			yield break;
		}
		var ids = new List<string>(allDefs.Keys);
		ids.Sort();
		string path = Path.Combine(Application.dataPath, "..", "all_card_ids.txt");
		File.WriteAllLines(path, ids.ToArray(), Encoding.UTF8);
		this.Debug($"Dumped {ids.Count} card IDs to {path}");
		Application.Quit();
	}
	private List<object> ReadJsonList(string path)
	{
		string text;
		try
		{
			text = File.ReadAllText(path);
		}
		catch (Exception ex)
		{
			this.Debug("读取文件失败: " + ex.Message);
			return null;
		}
		if (string.IsNullOrEmpty(text))
		{
			this.Debug("文件内容为空");
			return null;
		}
		this.Debug("读取 JSON 文件成功");
		object deserialized = Json.Deserialize(text);
		if (deserialized is List<object> list)
		{
			return list;
		}
		if (deserialized is Dictionary<string, object> dict)
		{
			this.Debug("检测到旧版字典格式，已自动转换为列表处理。");
			return new List<object>(dict.Values);
		}
		this.Debug("JSON 格式无法识别");
		return null;
	}

	private IEnumerator ImportJsonSelectAndRun()
	{
		// 从命令行解析导出延迟（默认 2 秒）
		float exportDelay = 2f;
		string[] cmdArgs = Environment.GetCommandLineArgs();
		int delayIdx = Array.IndexOf(cmdArgs, "-export-delay");
		if (delayIdx >= 0 && delayIdx + 1 < cmdArgs.Length)
		{
			if (float.TryParse(cmdArgs[delayIdx + 1], out float parsed))
				exportDelay = parsed;
		}
		UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun() entry, delay=" + exportDelay + "s");
		yield return new WaitForSecondsRealtime(exportDelay);

		yield return this.StartCoroutine(this.WaitForSceneMgr());
		this.Debug("Initializing DefLoader...");
		try { DefLoader.Get().Initialize(); }
		catch (Exception ex)
		{
			UnityEngine.Debug.LogError($"[inject] ImportJsonSelectAndRun - DefLoader.Initialize() failed: {ex}");
			Application.Quit();
			yield break;
		}

		// 先检查游戏根目录是否存在 card_change.json
		string defaultPath = Path.Combine(Application.dataPath, "..", "change_card.json");
		defaultPath = Path.GetFullPath(defaultPath); // 规范化路径

		string path;
		if (File.Exists(defaultPath))
		{
			path = defaultPath;
			this.Debug("检测到默认文件: " + path);
		}
		else if (Array.IndexOf(Environment.GetCommandLineArgs(), "-autoexport") >= 0)
			{
				this.Debug("未找到默认文件，自动退出");
				Application.Quit();
				yield break;
			}
			else
			{
				this.Debug("未找到 card_change.json，请选择文件");
				path = AlphaTool.ShowOpenFileDialog("选择 JSON 文件", "JSON 文件 (*.json)\0*.json\0所有文件 (*.*)\0*.*\0\0");
				if (string.IsNullOrEmpty(path))
					yield break;
			}
		
		List<object> jsonList = ReadJsonList(path);
		if (jsonList == null)
		{
			yield break;
		}

		// 2. 统一错误检查
		if (jsonList == null)
		{
			this.Debug("解析 JSON 失败：既不是列表也不是有效的字典结构");
			yield break;
		}

		int count = jsonList.Count;
		UnityEngine.Debug.Log("[inject] loaded JSON, count=" + count + " entries");

		// 写入批次启动标记，Python 侧用以区分"启动即崩"和"中途崩溃"
		string ckDir = Path.Combine(Application.dataPath, "..", "export", "checkpoints");
		Directory.CreateDirectory(ckDir);
		File.WriteAllText(Path.Combine(ckDir, ".batch_start"), jsonList.Count.ToString());

		// 读取黑名单（Python 侧每批启动前同步），防御深度
		HashSet<string> blacklist = new HashSet<string>();
		string blPath = Path.Combine(Application.dataPath, "..", "render_blacklist.txt");
		if (File.Exists(blPath))
		{
			foreach (string line in File.ReadAllLines(blPath))
			{
				string t = line.Trim();
				if (!string.IsNullOrEmpty(t) && !t.StartsWith("#"))
					blacklist.Add(t);
			}
		}

		int num = 0;
		Dictionary<float, WaitForSecondsRealtime> wfsrCache = new Dictionary<float, WaitForSecondsRealtime>();
		foreach (object item in jsonList)
		{
			// 列表中的每一项通常是一个 Dictionary (JsonNode)
			Dictionary<string, object> entry = item as Dictionary<string, object>;

			if (entry == null)
			{
				UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun - skipping non-dict entry at index=" + num);
				continue;
			}



			// 读取渲染参数
			TAG_PREMIUM premiumType = GetEnum(entry, "premium", TAG_PREMIUM.NORMAL) ;
			int width = GetInt(entry, "width", 512);
			int height = GetInt(entry, "height", 707);
			bool bgs = GetBool(entry, "useBattlegroundsStyle", false);
			bool isHero = GetBool(entry, "useHeroStyle", false);
			bool dynamic = GetBool(entry, "dynamic", false);
			float waitTime = GetFloat(entry, "waitTime", 0.1f);
			string cardId = GetString(entry, "cardID", "UnknownID"+num);
			string outName = GetString(entry, "outName", cardId);
			string folder = GetString(entry, "folder", null);
			bool hasCardName = entry.ContainsKey("cardName");
			bool hasCardText = entry.ContainsKey("cardText");
			string overrideName = GetString(entry, "cardName", null);
			string overrideText = GetString(entry, "cardText", null);

			if (blacklist.Contains(cardId))
			{
				UnityEngine.Debug.Log("[inject] skipping blacklisted cardID=" + cardId);
				num++;
				continue;
			}

			this.Debug(string.Concat(new string[] { "(", num.ToString(), "/", count.ToString(), ") 正在导出卡牌: ",  cardId}));

			bool changed = false;
			bool doExport = true;

			try
			{
				if (GetBool(entry, "noChange", false))
				{
					// 写入 per-card checkpoint（渲染前），RenderAndSaveImpl 成功后删除
					string ckPath = Path.Combine(ckDir, outName);
					File.WriteAllText(ckPath, cardId);
					// 不修改任何内容，直接渲染
					this.RenderAndSave(cardId, premiumType, width, height, bgs, isHero, outName, folder, ckPath);
					changed = true;
				}
				else
				{
					// 存在修改
					EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
					if (entityDef != null)
					{
						CardDbfRecord cardRec = GameDbf.GetIndex().GetCardRecord(cardId);
						if (cardRec != null)
						{
							if (hasCardName && cardRec.Name != null)
							{
								AlphaTool.DebugBrowser_SetDbfLocString(cardRec.Name, overrideName);
								AlphaTool.DebugBrowser_InvalidateEntityNameCache(entityDef);
								changed = true;
							}
							if (hasCardText && cardRec.TextInHand != null)
							{
								AlphaTool.DebugBrowser_SetDbfLocString(cardRec.TextInHand, overrideText);
								changed = true;
							}
						}
						else
						{
							UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun - GetCardRecord returned null for cardID=" + cardId);
						}
						if (entry.ContainsKey("text_builder_type"))
						{
							int builderType = Convert.ToInt32(entry["text_builder_type"]);
							entityDef.SetTag(GAME_TAG.OVERRIDECARDTEXTBUILDER, builderType);
							entityDef.ClearCardTextBuilder();
							changed = true;
						}
						if (entry.ContainsKey("tags"))
						{
							Dictionary<string, object> tags = entry["tags"] as Dictionary<string, object>;
							if (tags != null && tags.Count > 0)
							{
								foreach (KeyValuePair<string, object> tagKv in tags)
									entityDef.SetTag((GAME_TAG)Convert.ToInt32(tagKv.Key), Convert.ToInt32(tagKv.Value.ToString()));
								changed = true;
							}
						}

					}
					else
					{
						UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun - GetEntityDef returned null for cardID=" + cardId);
					}

					// 导出图片（除非 export == "0"）
					doExport = GetBool(entry, "export", true);
					if (doExport && changed)
					{
						string ckPath = Path.Combine(ckDir, outName);
						File.WriteAllText(ckPath, cardId);
						this.RenderAndSave(cardId, premiumType, width, height, bgs, isHero, outName, folder, ckPath);
					}
				}
			}
			catch (Exception ex)
			{
				UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun - EXCEPTION for cardID=" + cardId + ": " + ex.Message);
			}

			UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun - card " + cardId + " processed, export=" + doExport + " changed=" + changed);
			num++;
			if (!wfsrCache.TryGetValue(waitTime, out var wfsr))
		{
			wfsr = new WaitForSecondsRealtime(waitTime);
			wfsrCache[waitTime] = wfsr;
		}
		yield return wfsr;
		}
		UnityEngine.Debug.Log("[inject] ImportJsonSelectAndRun complete, total=" + count + " processed=" + num);
		this.Debug("JSON 导入完成，共 " + count + " 条");
		try { File.Delete(Path.Combine(ckDir, ".batch_start")); } catch (Exception ex) { UnityEngine.Debug.LogWarning($"[inject] ImportJsonSelectAndRun — failed to delete .batch_start: {ex.Message}"); }
		if (Array.IndexOf(cmdArgs, "-autoexport") >= 0)
			Application.Quit();
		yield break;
	}
}
