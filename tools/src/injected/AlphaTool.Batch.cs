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
	private const string IMAGE_TYPE_NORMAL = "1";
	private const string IMAGE_TYPE_GOLDEN = "2";
	private const string IMAGE_TYPE_DIAMOND = "3";
	private const string IMAGE_TYPE_SIGNATURE = "4";
	private const string IMAGE_TYPE_BG_NORMAL = "5";
	private const string IMAGE_TYPE_HERO = "6";

	private void BatchUpdate()
	{
		if (this.m_isBatchUpdateRunning)
		{
			this.Debug("批量更新：任务正在执行中，请勿重复点击");
			return;
		}
		this.StartCoroutine(this.BatchUpdateCoroutine());
	}
	private IEnumerator BatchUpdateCoroutine()
	{
		this.m_isBatchUpdateRunning = true;
		try
		{
		this.m_pendingBatchDataRequests = 0;
		this.m_batchDataSubmitSeq = 0;
		this.Debug("批量更新：开始获取筛选列表...");
		if (this.m_cardJsonNode == null)
		{
			this.Debug("批量更新：检测到 m_cardJsonNode 为 null，执行初始化");
			this.m_cardJsonNode = new JsonNode();
		}
		this.m_jsonCnt = 0;
		this.EnsureCardLookups();
		List<string> cardIds = this.GetFilteredCardIds();
		int total = cardIds.Count;
		if (total == 0)
		{
			this.Debug("批量更新：没有符合条件的卡牌");
			yield break;
		}
		this.Debug(string.Format("阶段1/2：更新卡牌数据开始，共 {0} 张卡牌，开始逐张构建 JSON...", total));
		int done = 0;
		int nullSkip = 0;
		foreach (string cardId in cardIds)
		{
			EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
			if (entityDef == null)
			{
				this.Debug("批量更新：EntityDef 为 null，跳过 " + cardId);
				nullSkip++;
				done++;
				continue;
			}
			this.UpdateCardData(entityDef);
			done++;
			if (done % 100 == 0)
			{
				this.Debug(string.Format("批量更新进度 {0}/{1}，本批已提交，继续下一批...", done, total));
				yield return null;
			}
			else if (done % 30 == 0)
			{
				this.Debug(string.Format("批量更新进度 {0}/{1}，待提交 {2} 条", done, total, this.m_jsonCnt));
				yield return null;
			}
		}
		this.Debug(string.Format("阶段1/2：卡牌遍历完成，跳过 null: {0}，待提交剩余: {1} 条，准备最后提交...", nullSkip, this.m_jsonCnt));
		this.SubmitCardData();
		float waitStartAt = Time.realtimeSinceStartup;
		float lastPendingChangedAt = waitStartAt;
		int lastPendingCount = this.m_pendingBatchDataRequests;
		float waitLogAt = Time.realtimeSinceStartup;
		while (this.m_pendingBatchDataRequests > 0)
		{
			float now = Time.realtimeSinceStartup;
			if (this.m_pendingBatchDataRequests != lastPendingCount)
			{
				lastPendingCount = this.m_pendingBatchDataRequests;
				lastPendingChangedAt = now;
			}
			if (now - waitStartAt >= 600f || now - lastPendingChangedAt >= 120f)
			{
				this.Debug(string.Format("阶段1/2：等待数据提交超时（等待{0:F1}s，剩余请求{1}），中止本次批量更新以避免无限等待", now - waitStartAt, this.m_pendingBatchDataRequests));
				yield break;
			}
			if (Time.realtimeSinceStartup - waitLogAt >= 2f)
			{
				this.Debug(string.Format("阶段1/2：等待数据提交回包中，剩余请求 {0}", this.m_pendingBatchDataRequests));
				waitLogAt = Time.realtimeSinceStartup;
			}
			yield return new WaitForSecondsRealtime(0.2f);
		}
		this.Debug("阶段1/2：卡牌数据全部更新完成");
		this.Debug("阶段2/2：开始更新卡牌图片...");
		yield return this.StartCoroutine(this.BatchUpdateCardImagesWithThrottle(cardIds));
		this.Debug("阶段2/2：卡牌图片更新全部完成");
		yield break;
		}
		finally
		{
			this.m_isBatchUpdateRunning = false;
		}
	}
	private IEnumerator BatchUpdateCardImagesWithThrottle(List<string> cardIds)
	{
		List<AlphaTool.BatchImageJob> jobs = new List<AlphaTool.BatchImageJob>();
		foreach (string cardId in cardIds)
		{
			EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
			if (entityDef == null || cardId == "PlaceholderCard")
			{
				continue;
			}
			bool flag = entityDef.GetCardType() == TAG_CARDTYPE.MINION && (entityDef.GetCardSet() == TAG_CARD_SET.BATTLEGROUNDS || entityDef.GetTechLevel() > 0);
			bool flag2 = (entityDef.GetCardType() == TAG_CARDTYPE.SPELL || entityDef.GetCardType() == TAG_CARDTYPE.HERO_POWER || entityDef.GetCardType() == TAG_CARDTYPE.BATTLEGROUND_TRINKET || entityDef.GetCardType() == TAG_CARDTYPE.BATTLEGROUND_QUEST_REWARD) && entityDef.GetCardSet() == TAG_CARD_SET.BATTLEGROUNDS;
			bool flag3 = entityDef.GetCardType() == TAG_CARDTYPE.BATTLEGROUND_SPELL;
			jobs.Add(new AlphaTool.BatchImageJob(cardId, TAG_PREMIUM.NORMAL, false, IMAGE_TYPE_NORMAL));
			jobs.Add(new AlphaTool.BatchImageJob(cardId, TAG_PREMIUM.GOLDEN, false, IMAGE_TYPE_GOLDEN));
			if (flag || flag2 || flag3)
			{
				jobs.Add(new AlphaTool.BatchImageJob(cardId, TAG_PREMIUM.NORMAL, true, IMAGE_TYPE_BG_NORMAL));
			}
			if (entityDef.HasTag(GAME_TAG.HAS_DIAMOND_QUALITY))
			{
				jobs.Add(new AlphaTool.BatchImageJob(cardId, TAG_PREMIUM.DIAMOND, false, IMAGE_TYPE_DIAMOND));
			}
			if (entityDef.HasTag(GAME_TAG.HAS_SIGNATURE_QUALITY))
			{
				jobs.Add(new AlphaTool.BatchImageJob(cardId, TAG_PREMIUM.SIGNATURE, false, IMAGE_TYPE_SIGNATURE));
			}
			if (entityDef.GetCardType() == TAG_CARDTYPE.HERO || flag || flag3)
			{
				jobs.Add(new AlphaTool.BatchImageJob(cardId, TAG_PREMIUM.NORMAL, false, IMAGE_TYPE_HERO));
			}
		}
		this.m_activeImageUploadJobs = 0;
		this.m_completedImageUploadJobs = 0;
		this.m_totalImageUploadJobs = jobs.Count;
		this.Debug(string.Format("阶段2/2：图片任务已生成，共 {0} 个，最大并发 5，发车间隔 {1:F2}s", this.m_totalImageUploadJobs, this.m_imageDispatchIntervalSeconds));
		int dispatchIndex = 0;
		float blockedLogAt = Time.realtimeSinceStartup;
		while (dispatchIndex < jobs.Count || this.m_activeImageUploadJobs > 0)
		{
			while (dispatchIndex < jobs.Count && this.m_activeImageUploadJobs < 5)
			{
				AlphaTool.BatchImageJob job = jobs[dispatchIndex];
				dispatchIndex++;
				this.m_activeImageUploadJobs++;
				base.StartCoroutine(this.BatchRenderAndUploadImageJob(job));
				if (dispatchIndex % 20 == 0 || dispatchIndex == jobs.Count)
				{
					this.Debug(string.Format("阶段2/2：已发出任务 {0}/{1}，进行中 {2}", dispatchIndex, jobs.Count, this.m_activeImageUploadJobs));
				}
				yield return new WaitForSecondsRealtime(this.m_imageDispatchIntervalSeconds);
			}
			if (this.m_activeImageUploadJobs >= 5 && Time.realtimeSinceStartup - blockedLogAt >= 1.5f)
			{
				this.Debug(string.Format("阶段2/2：并发已满(5)，暂停生成新图片任务，等待网络回落... 当前进行中 {0}", this.m_activeImageUploadJobs));
				blockedLogAt = Time.realtimeSinceStartup;
			}
			yield return new WaitForSecondsRealtime(0.1f);
		}
		yield break;
	}
	private IEnumerator BatchRenderAndUploadImageJob(AlphaTool.BatchImageJob job)
	{
		SnapshotCamera snapshotCamera = null;
		GameObject actor = null;
		Texture2D texture = null;
		try
		{
			snapshotCamera = SnapshotCamera.MakeSnapshotCamera(5, "Snapshot Camera");
			actor = AlphaTool.CreateActor(job.CardId, job.Premium, job.Bgs, job.Type == IMAGE_TYPE_HERO);
			if (actor == null)
			{
				this.Debug("图片任务失败：CreateActor 为空，CardID=" + job.CardId + ", type=" + job.Type);
				yield break;
			}
			yield return new WaitForSecondsRealtime(0.25f);
			// Apply custom frame after initialization
			Actor actorComponent = actor.GetComponent<Actor>();
			if (actorComponent != null)
			{
				this.ApplyCustomFrame(actorComponent);
			}
			yield return new WaitForSecondsRealtime(0.1f);
			texture = snapshotCamera.TakeObjectSnapshot(actor, this.m_exportWidth, this.m_exportHeight);
			if (texture == null)
			{
				this.Debug("图片任务失败：TakeObjectSnapshot 为空，CardID=" + job.CardId + ", type=" + job.Type);
				yield break;
			}
			byte[] png = texture.EncodeToPNG();
			if (png == null)
			{
				this.Debug("图片任务失败：EncodeToPNG 返回 null，CardID=" + job.CardId + ", type=" + job.Type);
				yield break;
			}
			yield return base.StartCoroutine(this.UploadImagesInner(job.CardId, png, job.Type));
		}
		finally
		{
			if (texture != null)
			{
				UnityEngine.Object.Destroy(texture);
			}
			if (actor != null)
			{
				UnityEngine.Object.Destroy(actor);
			}
			if (snapshotCamera != null)
			{
				UnityEngine.Object.Destroy(snapshotCamera.gameObject);
			}
			this.m_activeImageUploadJobs = Mathf.Max(0, this.m_activeImageUploadJobs - 1);
			this.m_completedImageUploadJobs++;
			if (this.m_completedImageUploadJobs % 20 == 0 || this.m_completedImageUploadJobs == this.m_totalImageUploadJobs)
			{
				this.Debug(string.Format("阶段2/2：图片完成 {0}/{1}，进行中 {2}", this.m_completedImageUploadJobs, this.m_totalImageUploadJobs, this.m_activeImageUploadJobs));
			}
		}
	}
	private void RenderCardImage(string cardId)
	{
		this.RenderCardImage(cardId, TAG_PREMIUM.NORMAL, this.m_exportWidth, this.m_exportHeight, false);
	}

	private void RenderCardImage(string cardId, TAG_PREMIUM premiumType)
	{
		this.RenderCardImage(cardId, premiumType, this.m_exportWidth, this.m_exportHeight, false);
	}

	private void RenderCardImage(string cardId, TAG_PREMIUM premiumType, int width)
	{
		this.RenderCardImage(cardId, premiumType, width, 707, false);
	}

	private void RenderCardImage(string cardId, TAG_PREMIUM premiumType, int width, int height)
	{
		this.RenderCardImage(cardId, premiumType, width, height, false);
	}

	private void RenderCardImage(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs)
	{
		this.RenderCardImage(cardId, premiumType, width, height, false, IMAGE_TYPE_NORMAL);
	}

	private void RenderCardImage(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs, string type)
	{
		base.StartCoroutine(this.RenderCardImageImpl(cardId, premiumType, width, height, bgs, type));
	}

	private IEnumerator RenderCardImageImpl(string cardId, TAG_PREMIUM premiumType = TAG_PREMIUM.NORMAL, int width = 512, int height = 707, bool bgs = false, string type = IMAGE_TYPE_NORMAL)
	{
		SnapshotCamera snapshotCamera = SnapshotCamera.MakeSnapshotCamera(5, "Snapshot Camera");
		GameObject gameObject = null;
		try
		{
			gameObject = AlphaTool.CreateActor(cardId, premiumType, bgs, type == IMAGE_TYPE_HERO);
		}
		catch (Exception ex)
		{
			UnityEngine.Debug.Log("[inject] RenderCardImageImpl - CreateActor EXCEPTION for cardID=" + cardId + ": " + ex.Message);
			UnityEngine.Object.Destroy(snapshotCamera.gameObject);
			yield break;
		}
		if (gameObject == null)
		{
			UnityEngine.Debug.Log("[inject] RenderCardImageImpl - CreateActor returned null for cardID=" + cardId);
			UnityEngine.Object.Destroy(snapshotCamera.gameObject);
			yield break;
		}
		yield return new WaitForSecondsRealtime(0.5f);
		// Apply custom frame after initialization
		Actor actor = gameObject.GetComponent<Actor>();
		if (actor != null)
		{
			this.ApplyCustomFrame(actor);
		}
		yield return new WaitForSecondsRealtime(0.1f);
		Texture2D texture2D = null;
		try
		{
			texture2D = snapshotCamera.TakeObjectSnapshot(gameObject, width, height);
			if (texture2D != null)
			{
				byte[] pngBytes = texture2D.EncodeToPNG();
				if (pngBytes != null)
				{
					this.UploadImages(cardId, pngBytes, type);
				}
				else
				{
					UnityEngine.Debug.Log("[inject] RenderCardImageImpl - EncodeToPNG returned null for cardID=" + cardId);
				}
			}
			else
			{
				UnityEngine.Debug.Log("[inject] RenderCardImageImpl - TakeObjectSnapshot returned null for cardID=" + cardId);
			}
		}
		catch (Exception ex)
		{
			UnityEngine.Debug.Log("[inject] RenderCardImageImpl - render/upload EXCEPTION for cardID=" + cardId + ": " + ex.Message);
		}
		finally
		{
			if (texture2D != null) { UnityEngine.Object.Destroy(texture2D); }
			if (gameObject != null) { UnityEngine.Object.Destroy(gameObject); }
			UnityEngine.Object.Destroy(snapshotCamera.gameObject);
		}
		yield break;
	}
	private void UploadImages(string cardId, byte[] imageBytes, string type)
	{
		base.StartCoroutine(this.UploadImagesInner(cardId, imageBytes, type));
	}
	public IEnumerator UploadImagesInner(string cardId, byte[] imageBytes, string type)
	{
		string url = string.Concat(new string[]
		{
			this.m_baseUrl,
			"/api/images/update/",
			cardId,
			"/",
			type,
			"/",
			this.m_token,
			"/",
			Localization.GetLocaleName() ?? ""
		});
		this.Debug(string.Format("开始上传图片 CardID={0}, Type={1}, URL={2}", cardId, type, url));
		UnityWebRequest unityRequest = this.CreatePostForm(url, imageBytes, cardId);
		unityRequest.timeout = 60;
		yield return unityRequest.SendWebRequest();
		if (unityRequest.result != UnityWebRequest.Result.Success)
		{
			this.Debug(string.Format("图片上传失败 CardID={0}, Type={1}, Error={2}", cardId, type, unityRequest.error));
			unityRequest.Dispose();
			yield break;
		}
		if (unityRequest.downloadHandler == null)
		{
			this.Debug(string.Format("图片上传失败 CardID={0}, Type={1}, downloadHandler is null", cardId, type));
			unityRequest.Dispose();
			yield break;
		}
		string responseText = unityRequest.downloadHandler.text ?? "";
		this.Debug(string.Format("图片上传成功 CardID={0}, Type={1}, Response={2}", cardId, type, responseText));
		unityRequest.Dispose();
		yield break;
	}
	private void SubmitCardData()
	{
		if (this.m_cardJsonNode == null)
		{
			this.Debug("提交数据：m_cardJsonNode 为 null，跳过本次提交");
			return;
		}
		if (this.m_cardJsonNode.Count == 0)
		{
			this.Debug("提交数据：当前缓存为空，跳过本次提交");
			return;
		}
		this.Debug("提交一次数据，数据量：" + this.m_cardJsonNode.Count.ToString());
		this.m_pendingBatchDataRequests++;
		this.m_batchDataSubmitSeq++;
		int currentSeq = this.m_batchDataSubmitSeq;
		this.Debug(string.Format("提交数据批次#{0} 已发起，当前待回包请求数={1}", currentSeq, this.m_pendingBatchDataRequests));
		AlphaTool.HttpPostCompletedCallback httpPostCompletedCallback = delegate(string input)
		{
			this.Debug(string.Format("提交数据批次#{0} 收到回包: {1}", currentSeq, input));
			this.m_pendingBatchDataRequests = Mathf.Max(0, this.m_pendingBatchDataRequests - 1);
			this.Debug(string.Format("提交数据批次#{0} 处理完成，剩余待回包请求数={1}", currentSeq, this.m_pendingBatchDataRequests));
		};
		base.StartCoroutine(this.CreatePostRequest("cards/update", this.m_cardJsonNode, httpPostCompletedCallback));
		this.m_cardJsonNode = new JsonNode();
		this.m_jsonCnt = 0;
	}
	private void UpdateCardData(EntityDef entityDef)
	{
		if (entityDef == null)
		{
			this.Debug("UpdateCardData: entityDef 为 null，忽略");
			return;
		}
		if (this.m_cardJsonNode == null)
		{
			this.Debug("UpdateCardData: m_cardJsonNode 为 null，执行初始化");
			this.m_cardJsonNode = new JsonNode();
		}
		this.m_cardJsonNode.Add(entityDef.GetCardId(), this.BuildCardJson(entityDef));
		this.m_jsonCnt++;
		if (this.m_jsonCnt >= 100)
		{
			this.Debug("UpdateCardData: 达到 100 条，触发自动提交");
			this.SubmitCardData();
		}
	}
	private Dictionary<int, List<int>> m_relatedCardLookup;
	private Dictionary<int, List<int>> m_counterpartLookup;

	private void EnsureCardLookups()
	{
		if (this.m_relatedCardLookup != null) { return; }
		this.m_relatedCardLookup = new Dictionary<int, List<int>>();
		foreach (RelatedCardsDbfRecord rec in GameDbf.RelatedCards.GetRecords())
		{
			if (rec == null) continue;
			if (!this.m_relatedCardLookup.TryGetValue(rec.CardId, out var lst))
			{
				lst = new List<int>();
				this.m_relatedCardLookup[rec.CardId] = lst;
			}
			lst.Add(rec.RelatedCardDatabaseId);
		}
		this.m_counterpartLookup = new Dictionary<int, List<int>>();
		foreach (CounterpartCardsDbfRecord rec in GameDbf.CounterpartCards.GetRecords())
		{
			if (rec == null) continue;
			if (!this.m_counterpartLookup.TryGetValue(rec.PrimaryCardId, out var lst))
			{
				lst = new List<int>();
				this.m_counterpartLookup[rec.PrimaryCardId] = lst;
			}
			lst.Add(rec.DeckEquivalentCardId);
		}
	}

	private JsonNode BuildCardJson(EntityDef card)
	{
		if (card == null)
		{
			return null;
		}
		JsonNode jsonNode = new JsonNode();
		int cardDbId = GameUtils.TranslateCardIdToDbId(card.GetCardId(), false);
		jsonNode["id"] = cardDbId;
		jsonNode["cardID"] = card.GetCardId();
		jsonNode["cardName"] = card.GetName();
		jsonNode["cardText"] = card.GetCardTextInHand();
		jsonNode["cardSet"] = (int)card.GetCardSet();
		JsonNode tagsNode = new JsonNode();
		if (card.GetTags() != null)
		{
			foreach (KeyValuePair<int, int> keyValuePair in card.GetTags().GetMap())
			{
				string key = keyValuePair.Key.ToString();
				tagsNode[key] = (long)keyValuePair.Value;
			}
			jsonNode["tags"] = tagsNode;
		}

		// 添加相关卡牌信息（用预建索引 O(1) 查找）
		List<int> list = new List<int>();
		if (this.m_relatedCardLookup.TryGetValue(cardDbId, out var relatedIds))
		{
			list.AddRange(relatedIds);
		}
		if (this.m_counterpartLookup.TryGetValue(cardDbId, out var counterpartIds))
		{
			list.AddRange(counterpartIds);
		}
		if (list.Count > 0)
		{
			JsonList jsonList = new JsonList();
			foreach (int item in list)
			{
				jsonList.Add(item);
			}
			jsonNode["relatedCards"] = jsonList;
		}
		
		return jsonNode;
	}
	private JsonNode BuildHttpPostJsonData(JsonNode data)
	{
		JsonNode jsonNode = new JsonNode();
		jsonNode["token"] = (this.m_token ?? string.Empty);
		jsonNode["locale"] = (Localization.GetLocaleName() ?? string.Empty);
		jsonNode["data"] = (data ?? new JsonNode());
		return jsonNode;
	}
	private Dictionary<string, string> BuildHttpPostDictionary()
	{
		Dictionary<string, string> dictionary = new Dictionary<string, string>();
		dictionary["Accept"] = "application/json;charset=UTF-8";
		dictionary["Accept-Language"] = Localization.GetBnetLocaleName();
		dictionary["Content-Type"] = "application/json;charset=UTF-8";
		return dictionary;
	}
	private IEnumerator CreatePostRequest(string action, JsonNode cardJson, AlphaTool.HttpPostCompletedCallback httpPostCompletedCallback = null)
	{
		string uri = this.m_baseUrl + "/api/" + action;
		string text = Json.Serialize(this.BuildHttpPostJsonData(cardJson));
		if (this.m_apiThreadCount >= AlphaTool.MaxApiConcurrentRequests)
		{
			this.Debug(string.Format("[{0}] 当前并发请求数达到限制({1})，等待中...", action, AlphaTool.MaxApiConcurrentRequests));
			float waitStart = Time.realtimeSinceStartup;
			while (this.m_apiThreadCount >= AlphaTool.MaxApiConcurrentRequests)
			{
				if (Time.realtimeSinceStartup - waitStart > 120f)
				{
					UnityEngine.Debug.LogError($"[inject] CreatePostRequest [{action}] — API thread count wait timed out after 120s, forcing through");
					break;
				}
				yield return new WaitForSecondsRealtime(2f);
			}
			this.Debug(string.Format("[{0}] 等待结束，准备发送请求", action));
		}
		this.Debug(text);
		this.Debug(string.Format("[{0}] 发送请求 -> {1} (数据大小: {2} 字节)", action, uri, Encoding.UTF8.GetByteCount(text)));
		this.m_apiThreadCount++;
		UnityWebRequest webRequest = null;
		string responseAsString = string.Empty;
		try
		{
			byte[] bodyRaw = Encoding.UTF8.GetBytes(text);
			webRequest = new UnityWebRequest(uri, "POST");
			webRequest.uploadHandler = new UploadHandlerRaw(bodyRaw);
			webRequest.downloadHandler = new DownloadHandlerBuffer();
			Dictionary<string, string> headers = this.BuildHttpPostDictionary();
			foreach (KeyValuePair<string, string> header in headers)
			{
				webRequest.SetRequestHeader(header.Key, header.Value);
			}
			webRequest.timeout = 15;
			yield return webRequest.SendWebRequest();
			responseAsString = (webRequest.downloadHandler.text ?? string.Empty);
			bool isHttpError = webRequest.result == UnityWebRequest.Result.ProtocolError;
			bool isNetworkError = webRequest.result == UnityWebRequest.Result.ConnectionError;
			this.Debug(string.Format("[{0}] 收到响应，HttpError={1} NetworkError={2}", action, isHttpError, isNetworkError));
			if (isHttpError)
			{
				this.Debug(string.Format("[{0}] IsHttpError: {1}", action, webRequest.error));
			}
			if (isNetworkError)
			{
				this.Debug(string.Format("[{0}] IsNetworkError: {1}", action, webRequest.error));
			}
			this.Debug(string.Format("[{0}] Response: {1}", action, responseAsString));
		}
		finally
		{
			if (webRequest != null)
			{
				webRequest.Dispose();
			}
			this.m_apiThreadCount = Mathf.Max(0, this.m_apiThreadCount - 1);
			if (httpPostCompletedCallback != null)
			{
				httpPostCompletedCallback(responseAsString);
			}
		}
		yield break;
	}

	private UnityWebRequest CreatePostForm(string url, byte[] data, string id)
	{
		WWWForm wwwform = new WWWForm();
		wwwform.AddBinaryData("upload", data, id + ".png", "image/png");
		UnityWebRequest unityWebRequest = UnityWebRequest.Post(new Uri(url), wwwform);
		unityWebRequest.useHttpContinue = false;
		return unityWebRequest;
	}
	private List<string> GetFilteredCardIds()
	{
		string filter = this.m_debugBrowserCurrentFilter ?? "";
		bool hasFilter = !string.IsNullOrEmpty(filter);
		bool filterBySet = this.m_debugBrowserCurrentSetId > 0;
		bool filterByType = this.m_debugBrowserCurrentCardType > 0;
		bool filterByClass = this.m_debugBrowserCurrentClass > 0;
		bool filterByRarity = this.m_debugBrowserCurrentRarity > 0;
		bool filterByRace = this.m_debugBrowserCurrentRace > 0;
		bool filterBySpellSchool = this.m_debugBrowserCurrentSpellSchool > 0;
		bool filterByTag = this.m_debugBrowserTagFilterId >= 0;
		List<string> result = new List<string>();
		var allDefs = DefLoader.Get().GetAllEntityDefs();
		if (allDefs == null) { return result; }
		foreach (KeyValuePair<string, EntityDef> kv in allDefs)
		{
			if (kv.Key == "PlaceholderCard" || kv.Value == null || kv.Value.GetCardType() == TAG_CARDTYPE.ENCHANTMENT)
				continue;
			if (filterBySet && kv.Value.GetCardSet() != (TAG_CARD_SET)this.m_debugBrowserCurrentSetId) continue;
			if (filterByType && (int)kv.Value.GetCardType() != this.m_debugBrowserCurrentCardType) continue;
			if (filterByClass && !kv.Value.HasClass((TAG_CLASS)this.m_debugBrowserCurrentClass)) continue;
			if (filterByRarity && (int)kv.Value.GetRarity() != this.m_debugBrowserCurrentRarity) continue;
			if (filterByRace && !kv.Value.GetRaces().Contains((TAG_RACE)this.m_debugBrowserCurrentRace)) continue;
			if (filterBySpellSchool && (int)kv.Value.GetSpellSchool() != this.m_debugBrowserCurrentSpellSchool) continue;
			if (this.m_debugBrowserCurrentCollectible >= 0 && kv.Value.GetTag(GAME_TAG.COLLECTIBLE) != this.m_debugBrowserCurrentCollectible) continue;
			if (filterByTag && kv.Value.GetTag((GAME_TAG)this.m_debugBrowserTagFilterId) != this.m_debugBrowserTagFilterValue) continue;
			if (hasFilter)
			{
				string name = kv.Value.GetName() ?? kv.Key;
				if (name.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0 && kv.Key.IndexOf(filter, StringComparison.OrdinalIgnoreCase) < 0)
					continue;
			}
			result.Add(kv.Key);
		}
		return result;
	}
	private IEnumerator BatchExportFilteredCards()
	{
		List<string> cardIds = this.GetFilteredCardIds();
		int total = cardIds.Count;
		if (total == 0)
		{
			this.Debug("批量导出：没有符合条件的卡牌");
			yield break;
		}
		this.Debug(string.Format("批量导出开始，共 {0} 张卡牌，品质: {1}", total, this.m_debugBrowserPremium));
		int done = 0;
		foreach (string cardId in cardIds)
		{
			this.Debug(string.Concat(new string[] { "(", done.ToString(), "/", total.ToString(), ") 导出: ", cardId }));
			yield return this.RenderAndSaveImpl(cardId, this.m_debugBrowserPremium, this.m_exportWidth, this.m_exportHeight, this.m_debugBrowserCardStyle == 1, this.m_debugBrowserCardStyle == 2);

			done++;
		}
		this.Debug("批量导出完成，共 " + total + " 张");
		yield break;
	}
}
