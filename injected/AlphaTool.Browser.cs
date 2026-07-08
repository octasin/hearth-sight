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
	private const float CARD_ASPECT_RATIO = 512f / 707f;  // 卡牌默认宽高比

	private void DebugUI_EnsureDebugTextStyle()
	{
		if (this.debugTextStyle == null)
		{
			this.debugTextStyle = new GUIStyle("box");
			this.debugTextStyle.fontSize = 12;
			this.debugTextStyle.fontStyle = FontStyle.Bold;
			this.debugTextStyle.normal.textColor = Color.white;
			this.debugTextStyle.alignment = TextAnchor.MiddleCenter;
		}
	}
	private void ShowDebugScreen()
	{
		GameObject gameObject = GameObject.Find("DebugScreenRoot");
		if (gameObject != null)
		{
			if (this.m_debugBrowserRenderTexture != null)
			{
				this.m_debugBrowserRenderTexture.Release();
				this.m_debugBrowserRenderTexture = null;
			}
			UnityEngine.Object.Destroy(gameObject);
			return;
		}
		this.ShowDebugBrowser();
	}

	private GameObject DebugUI_MakeImage(Transform parent, string name, Color color)
	{
		GameObject gameObject = new GameObject(name);
		gameObject.transform.SetParent(parent, false);
		gameObject.AddComponent<Image>().color = color;
		return gameObject;
	}

	private void DebugUI_StretchFull(RectTransform rt)
	{
		rt.anchorMin = new Vector2(0f, 0f);
		rt.anchorMax = new Vector2(1f, 1f);
		rt.offsetMin = new Vector2(0f, 0f);
		rt.offsetMax = new Vector2(0f, 0f);
	}

	private GameObject DebugUI_MakePanel(Transform parent, string name, Vector2 anchorMin, Vector2 anchorMax, Vector2 offsetMin, Vector2 offsetMax)
	{
		GameObject gameObject = new GameObject(name);
		gameObject.transform.SetParent(parent, false);
		gameObject.AddComponent<Image>().color = new Color(0.08f, 0.08f, 0.08f, 0.9f);
		RectTransform component = gameObject.GetComponent<RectTransform>();
		component.anchorMin = anchorMin;
		component.anchorMax = anchorMax;
		component.offsetMin = offsetMin;
		component.offsetMax = offsetMax;
		return gameObject;
	}

	private GameObject DebugUI_MakeScrollRect(Transform parent, string name)
	{
		GameObject gameObject = new GameObject(name);
		gameObject.transform.SetParent(parent, false);
		ScrollRect scrollRect = gameObject.AddComponent<ScrollRect>();
		RectTransform component3 = gameObject.GetComponent<RectTransform>();
		component3.anchorMin = new Vector2(0f, 0f);
		component3.anchorMax = new Vector2(1f, 1f);
		component3.offsetMin = new Vector2(0f, 0f);
		component3.offsetMax = new Vector2(0f, 0f);
		GameObject gameObject2 = new GameObject("Viewport");
		gameObject2.transform.SetParent(gameObject.transform, false);
		gameObject2.AddComponent<RectMask2D>();
		RectTransform component2 = gameObject2.GetComponent<RectTransform>();
		component2.anchorMin = new Vector2(0f, 0f);
		component2.anchorMax = new Vector2(1f, 1f);
		component2.offsetMin = new Vector2(0f, 0f);
		component2.offsetMax = new Vector2(0f, 0f);
		// 添加透明背景图片捕获所有鼠标滚轮事件
		Image viewportBg = gameObject2.AddComponent<Image>();
		viewportBg.color = new Color(0f, 0f, 0f, 0f);
		viewportBg.raycastTarget = true;
		GameObject gameObject3 = new GameObject("Content");
		gameObject3.transform.SetParent(gameObject2.transform, false);
		RectTransform rectTransform = gameObject3.AddComponent<RectTransform>();
		rectTransform.anchorMin = new Vector2(0f, 1f);
		rectTransform.anchorMax = new Vector2(1f, 1f);
		rectTransform.pivot = new Vector2(0f, 1f);
		rectTransform.offsetMin = new Vector2(0f, 0f);
		rectTransform.offsetMax = new Vector2(0f, 0f);
		rectTransform.sizeDelta = new Vector2(0f, 0f);
		scrollRect.viewport = component2;
		scrollRect.content = rectTransform;
		scrollRect.horizontal = false;
		scrollRect.vertical = true;
		scrollRect.movementType = ScrollRect.MovementType.Clamped;
		scrollRect.scrollSensitivity = 40f;
		return gameObject;
	}

	private Font DebugUI_GetUIFont()
	{
		if (this.m_cachedUIFont != null)
		{
			return this.m_cachedUIFont;
		}
		if (this.debugTextStyle != null && this.debugTextStyle.font != null)
		{
			this.m_cachedUIFont = this.debugTextStyle.font;
			return this.m_cachedUIFont;
		}
		Text[] array = UnityEngine.Object.FindObjectsOfType(typeof(Text)) as Text[];
		if (array != null)
		{
			for (int i = 0; i < array.Length; i++)
			{
				if (array[i] != null && array[i].font != null)
				{
					this.m_cachedUIFont = array[i].font;
					return this.m_cachedUIFont;
				}
			}
		}
		Font[] array2 = UnityEngine.Object.FindObjectsOfType(typeof(Font)) as Font[];
		if (array2 != null)
		{
			for (int j = 0; j < array2.Length; j++)
			{
				if (array2[j] != null)
				{
					this.m_cachedUIFont = array2[j];
					return this.m_cachedUIFont;
				}
			}
		}
		this.m_cachedUIFont = Resources.GetBuiltinResource<Font>("Arial.ttf");
		return this.m_cachedUIFont;
	}

	private void DebugUI_MakePremiumButton(Transform parent, string text, int index, TAG_PREMIUM premium, GameObject actorHolder, Camera cam)
	{
		float num = 0.25f;
		float x = num * (float)index;
		float x2 = num * (float)(index + 1);
		GameObject gameObject = new GameObject("PremiumBtn_" + text);
		gameObject.transform.SetParent(parent, false);
		Image image = gameObject.AddComponent<Image>();
		image.color = new Color(0.22f, 0.22f, 0.22f, 1f);
		Button button = gameObject.AddComponent<Button>();
		button.targetGraphic = image;
		ColorBlock colors = button.colors;
		colors.highlightedColor = new Color(0.35f, 0.35f, 0.35f, 1f);
		colors.pressedColor = new Color(0.15f, 0.15f, 0.15f, 1f);
		button.colors = colors;
		button.onClick.AddListener(delegate
		{
			this.m_debugBrowserPremium = premium;
			if (!string.IsNullOrEmpty(this.m_debugBrowserSelectedCardId))
			{
				this.StartCoroutine(this.ShowDebugScreenCardImpl(this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
			}
		});
		RectTransform component = gameObject.GetComponent<RectTransform>();
		component.anchorMin = new Vector2(x, 0f);
		component.anchorMax = new Vector2(x2, 1f);
		component.offsetMin = new Vector2(2f, 0f);
		component.offsetMax = new Vector2(-2f, 0f);
		GameObject gameObject2 = new GameObject("Label");
		gameObject2.transform.SetParent(gameObject.transform, false);
		Text text2 = gameObject2.AddComponent<Text>();
		text2.text = text;
		text2.font = this.DebugUI_GetUIFont();
		text2.fontSize = 20;
		text2.color = Color.white;
		text2.alignment = TextAnchor.MiddleCenter;
		RectTransform component2 = gameObject2.GetComponent<RectTransform>();
		component2.anchorMin = new Vector2(0f, 0f);
		component2.anchorMax = new Vector2(1f, 1f);
		component2.offsetMin = new Vector2(2f, 2f);
		component2.offsetMax = new Vector2(-2f, -2f);
		AlphaTool.DebugUILabelMeta debugUILabelMeta = gameObject2.AddComponent<AlphaTool.DebugUILabelMeta>();
		debugUILabelMeta.Text = text;
		debugUILabelMeta.FontSize = 20;
		debugUILabelMeta.Alignment = TextAnchor.MiddleCenter;
		debugUILabelMeta.RichText = false;
	}

	private void DebugUI_MakeCtrlButton(Transform parent, string text, int index, int total, UnityAction onClick)
	{
		float num = 1f / (float)total;
		float x = num * (float)index;
		float x2 = num * (float)(index + 1);
		GameObject gameObject = new GameObject("CtrlBtn_" + text);
		gameObject.transform.SetParent(parent, false);
		Image image = gameObject.AddComponent<Image>();
		image.color = new Color(0.2f, 0.2f, 0.35f, 1f);
		Button button = gameObject.AddComponent<Button>();
		button.targetGraphic = image;
		ColorBlock colors = button.colors;
		colors.highlightedColor = new Color(0.35f, 0.35f, 0.6f, 1f);
		colors.pressedColor = new Color(0.1f, 0.1f, 0.25f, 1f);
		button.colors = colors;
		button.onClick.AddListener(onClick);
		RectTransform component = gameObject.GetComponent<RectTransform>();
		component.anchorMin = new Vector2(x, 0f);
		component.anchorMax = new Vector2(x2, 1f);
		component.offsetMin = new Vector2(2f, 2f);
		component.offsetMax = new Vector2(-2f, -2f);
		GameObject gameObject2 = new GameObject("Label");
		gameObject2.transform.SetParent(gameObject.transform, false);
		Text text2 = gameObject2.AddComponent<Text>();
		text2.text = text;
		text2.font = this.DebugUI_GetUIFont();
		text2.fontSize = 19;
		text2.color = Color.white;
		text2.alignment = TextAnchor.MiddleCenter;
		RectTransform component2 = gameObject2.GetComponent<RectTransform>();
		component2.anchorMin = new Vector2(0f, 0f);
		component2.anchorMax = new Vector2(1f, 1f);
		component2.offsetMin = new Vector2(2f, 2f);
		component2.offsetMax = new Vector2(-2f, -2f);
		AlphaTool.DebugUILabelMeta debugUILabelMeta = gameObject2.AddComponent<AlphaTool.DebugUILabelMeta>();
		debugUILabelMeta.Text = text;
		debugUILabelMeta.FontSize = 19;
		debugUILabelMeta.Alignment = TextAnchor.MiddleCenter;
		debugUILabelMeta.RichText = false;
	}

	private GameObject DebugUI_MakeListButton(Transform parent, string text, float yPos, string cardId, UnityAction onClick)
	{
		GameObject gameObject = new GameObject("ListBtn");
		gameObject.transform.SetParent(parent, false);
		Image image = gameObject.AddComponent<Image>();
		image.color = new Color(0.15f, 0.15f, 0.15f, 1f);
		Button button = gameObject.AddComponent<Button>();
		button.targetGraphic = image;
		ColorBlock colors = button.colors;
		colors.highlightedColor = new Color(0.3f, 0.5f, 0.8f, 1f);
		colors.pressedColor = new Color(0.2f, 0.3f, 0.6f, 1f);
		button.colors = colors;
		button.onClick.AddListener(onClick);
		// 存储卡牌ID用于高亮判断
		AlphaTool.CardListItemMeta itemMeta = gameObject.AddComponent<AlphaTool.CardListItemMeta>();
		itemMeta.CardId = cardId;
		itemMeta.BackgroundImage = image;
		RectTransform component = gameObject.GetComponent<RectTransform>();
		component.anchorMin = new Vector2(0f, 1f);
		component.anchorMax = new Vector2(1f, 1f);
		component.pivot = new Vector2(0.5f, 1f);
		component.anchoredPosition = new Vector2(0f, yPos - 2f);
		component.sizeDelta = new Vector2(-4f, 34f);
		GameObject gameObject2 = new GameObject("Label");
		gameObject2.transform.SetParent(gameObject.transform, false);
		Text text2 = gameObject2.AddComponent<Text>();
		text2.text = text;
		text2.font = this.DebugUI_GetUIFont();
		text2.fontSize = 17;
		text2.color = Color.white;
		text2.alignment = TextAnchor.MiddleLeft;
		text2.supportRichText = true;
		RectTransform component2 = gameObject2.GetComponent<RectTransform>();
		component2.anchorMin = new Vector2(0f, 0f);
		component2.anchorMax = new Vector2(1f, 1f);
		component2.offsetMin = new Vector2(8f, 1f);
		component2.offsetMax = new Vector2(-4f, -1f);
		AlphaTool.DebugUILabelMeta debugUILabelMeta = gameObject2.AddComponent<AlphaTool.DebugUILabelMeta>();
		debugUILabelMeta.Text = text;
		debugUILabelMeta.FontSize = 17;
		debugUILabelMeta.Alignment = TextAnchor.MiddleLeft;
		debugUILabelMeta.RichText = true;
		return gameObject;
	}

	private IEnumerator ShowDebugScreenCardImpl(string cardId, GameObject actorHolder, Camera cam, TAG_PREMIUM premium)
	{
		for (int i = actorHolder.transform.childCount - 1; i >= 0; i--)
		{
			UnityEngine.Object.Destroy(actorHolder.transform.GetChild(i).gameObject);
		}
		GameObject gameObject = AlphaTool.CreateActor(cardId, premium,
			this.m_debugBrowserCardStyle == 1,
			this.m_debugBrowserCardStyle == 2);
		if (gameObject == null)
		{
			UIStatus.Get().AddError("卡牌加载失败: " + cardId, 3f * Time.timeScale);
			yield break;
		}
		gameObject.transform.SetParent(actorHolder.transform, false);
		gameObject.transform.position = new Vector3(9000f, 9000f, 9000f);
		gameObject.transform.rotation = Quaternion.identity;
		gameObject.transform.localScale = new Vector3(1f, 1f, 1f);
		yield return null;
		yield return new WaitForSecondsRealtime(0.3f);
		// Apply custom frame after initialization
		Actor actor = gameObject.GetComponent<Actor>();
		if (actor != null)
		{
			this.ApplyCustomFrame(actor);
		}
		if (cam != null)
		{
			cam.Render();
		}
		yield break;
	}
	private IEnumerator DebugBrowser_PopulateCardsAsync(Transform content, GameObject actorHolder, Camera cam)
	{
		int myGen = this.m_debugBrowserPopGen;
		for (int i = content.childCount - 1; i >= 0; i--)
		{
			UnityEngine.Object.Destroy(content.GetChild(i).gameObject);
		}
		RectTransform contentRT = content.GetComponent<RectTransform>();
		contentRT.sizeDelta = new Vector2(contentRT.sizeDelta.x, 0f);
		yield return null;
		if (myGen != this.m_debugBrowserPopGen)
		{
			yield break;
		}
		string filter = this.m_debugBrowserCurrentFilter ?? "";
		bool hasFilter = !string.IsNullOrEmpty(filter);
		bool filterBySet = this.m_debugBrowserCurrentSetId > 0;
		bool filterByType = this.m_debugBrowserCurrentCardType > 0;
		bool filterByClass = this.m_debugBrowserCurrentClass > 0;
		bool filterByRarity = this.m_debugBrowserCurrentRarity > 0;
		bool filterByRace = this.m_debugBrowserCurrentRace > 0;
		bool filterBySpellSchool = this.m_debugBrowserCurrentSpellSchool > 0;
		bool filterByTag = this.m_debugBrowserTagFilterId >= 0;
		List<KeyValuePair<string, string>> list = new List<KeyValuePair<string, string>>();
		var allDefs = DefLoader.Get().GetAllEntityDefs();
		if (allDefs == null) { yield break; }
		foreach (KeyValuePair<string, EntityDef> keyValuePair in allDefs)
		{
			if (!(keyValuePair.Key == "PlaceholderCard") && keyValuePair.Value != null && keyValuePair.Value.GetCardType() != TAG_CARDTYPE.ENCHANTMENT)
			{
				if (filterBySet && keyValuePair.Value.GetCardSet() != (TAG_CARD_SET)this.m_debugBrowserCurrentSetId)
					continue;
				if (filterByType && (int)keyValuePair.Value.GetCardType() != this.m_debugBrowserCurrentCardType)
					continue;
				if (filterByClass && !keyValuePair.Value.HasClass((TAG_CLASS)this.m_debugBrowserCurrentClass))
					continue;
				if (filterByRarity && (int)keyValuePair.Value.GetRarity() != this.m_debugBrowserCurrentRarity)
					continue;
				if (filterByRace && !keyValuePair.Value.GetRaces().Contains((TAG_RACE)this.m_debugBrowserCurrentRace))
					continue;
		if (filterBySpellSchool && (int)keyValuePair.Value.GetSpellSchool() != this.m_debugBrowserCurrentSpellSchool)
					continue;
				if (this.m_debugBrowserCurrentCollectible >= 0 && keyValuePair.Value.GetTag(GAME_TAG.COLLECTIBLE) != this.m_debugBrowserCurrentCollectible)
					continue;
				if (filterByTag && keyValuePair.Value.GetTag((GAME_TAG)this.m_debugBrowserTagFilterId) != this.m_debugBrowserTagFilterValue)
					continue;
				string text = keyValuePair.Value.GetName();
				if (string.IsNullOrEmpty(text))
				{
					text = keyValuePair.Key;
				}
				if (!hasFilter || text.IndexOf(filter, StringComparison.OrdinalIgnoreCase) >= 0 || keyValuePair.Key.IndexOf(filter, StringComparison.OrdinalIgnoreCase) >= 0)
				{
					list.Add(new KeyValuePair<string, string>(keyValuePair.Key, text));
				}
			}
		}
		list.Sort((KeyValuePair<string, string> a, KeyValuePair<string, string> b) => string.Compare(b.Key, a.Key, StringComparison.OrdinalIgnoreCase));
		int totalCount = list.Count;
		if (list.Count > 500) list = list.GetRange(0, 500);
		this.Debug(string.Format("共找到 {0} 张卡牌{1}", totalCount, totalCount > 500 ? "，显示前500张" : ""));
		Font font = this.DebugUI_GetUIFont();
		float yPos = 0f;
		int batchCount = 0;
		foreach (KeyValuePair<string, string> keyValuePair2 in list)
		{
			if (myGen != this.m_debugBrowserPopGen)
			{
				yield break;
			}
			string capturedCardId = keyValuePair2.Key;
			this.DebugUI_MakeListButton(content, keyValuePair2.Value + " - <size=18>" + keyValuePair2.Key + "</size>", yPos, capturedCardId, delegate
			{
				this.m_debugBrowserSelectedCardId = capturedCardId;
				this.StartCoroutine(this.ShowDebugScreenCardImpl(capturedCardId, actorHolder, cam, this.m_debugBrowserPremium));
				this.DebugBrowser_RefreshTagPanel(capturedCardId, actorHolder, cam);
				// 更新卡牌列表的选中高亮
				this.UpdateCardListSelection(content);
			});
			int j;
			if (font != null)
			{
				Text[] componentsInChildren = content.GetChild(content.childCount - 1).GetComponentsInChildren<Text>(true);
				for (j = 0; j < componentsInChildren.Length; j++)
				{
					componentsInChildren[j].font = font;
				}
			}
			yPos -= 42f;
			j = batchCount;
			batchCount = j + 1;
			if (batchCount % 30 == 0)
			{
				contentRT.sizeDelta = new Vector2(contentRT.sizeDelta.x, Mathf.Abs(yPos) + 10f);
				yield return null;
			}
		}
		contentRT.sizeDelta = new Vector2(contentRT.sizeDelta.x, Mathf.Abs(yPos) + 10f);
		yield break;
	}
	private void DebugBrowser_RefreshTagPanel(string cardId, GameObject actorHolder, Camera cam)
	{
		Transform content = this.m_debugBrowserTagContent;
		if (content == null) return;
		for (int i = content.childCount - 1; i >= 0; i--)
			UnityEngine.Object.Destroy(content.GetChild(i).gameObject);
		RectTransform contentRt = content.GetComponent<RectTransform>();
		contentRt.sizeDelta = Vector2.zero;
		if (string.IsNullOrEmpty(cardId)) return;
		EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
		if (entityDef == null) return;

		Font font = this.DebugUI_GetUIFont();
		float yPos = 0f;
		int rowIdx = 0;

		// === 特殊行：卡牌名称 ===
		{
			string curVal = entityDef.GetName();
			EntityDef capDef = entityDef;
			GameObject row = new GameObject("SpecialRow_Name");
			row.transform.SetParent(content, false);
			row.AddComponent<Image>().color = new Color(0.1f, 0.22f, 0.12f, 1f);
			RectTransform rowRt = row.GetComponent<RectTransform>();
			rowRt.anchorMin = new Vector2(0f, 1f); rowRt.anchorMax = new Vector2(1f, 1f);
			rowRt.pivot = new Vector2(0.5f, 1f);
			rowRt.anchoredPosition = new Vector2(0f, yPos);
			rowRt.sizeDelta = new Vector2(0f, 34f);
			GameObject lbObj = new GameObject("Label");
			lbObj.transform.SetParent(row.transform, false);
			Text lbText = lbObj.AddComponent<Text>();
			lbText.text = "CardName"; lbText.font = font; lbText.fontSize = 15;
			lbText.color = new Color(0.6f, 1f, 0.65f, 1f); lbText.alignment = TextAnchor.MiddleLeft;
			RectTransform lbRt = lbObj.GetComponent<RectTransform>();
			lbRt.anchorMin = new Vector2(0f, 0f); lbRt.anchorMax = new Vector2(0.38f, 1f);
			lbRt.offsetMin = new Vector2(8f, 1f); lbRt.offsetMax = new Vector2(-2f, -1f);
			GameObject inBg = new GameObject("Input");
			inBg.transform.SetParent(row.transform, false);
			inBg.AddComponent<Image>().color = new Color(0.18f, 0.28f, 0.2f, 1f);
			RectTransform inRt = inBg.GetComponent<RectTransform>();
			inRt.anchorMin = new Vector2(0.38f, 0f); inRt.anchorMax = new Vector2(1f, 1f);
			inRt.offsetMin = new Vector2(2f, 2f); inRt.offsetMax = new Vector2(-4f, -2f);
			GameObject inTxtObj = new GameObject("Text");
			inTxtObj.transform.SetParent(inBg.transform, false);
			Text inTxtComp = inTxtObj.AddComponent<Text>();
			inTxtComp.font = font; inTxtComp.fontSize = 16; inTxtComp.color = Color.white;
			inTxtComp.alignment = TextAnchor.MiddleLeft; inTxtComp.supportRichText = false;
			RectTransform inTxtRt = inTxtObj.GetComponent<RectTransform>();
			inTxtRt.anchorMin = Vector2.zero; inTxtRt.anchorMax = Vector2.one;
			inTxtRt.offsetMin = new Vector2(4f, 1f); inTxtRt.offsetMax = new Vector2(-4f, -1f);
			InputField inField = inBg.AddComponent<InputField>();
			inField.textComponent = inTxtComp; inField.text = curVal;
			inField.onEndEdit.AddListener(delegate(string nv)
			{
				CardDbfRecord rec = GameDbf.GetIndex().GetCardRecord(capDef.GetCardId());
				if (rec != null && rec.Name != null)
				{
					AlphaTool.DebugBrowser_SetDbfLocString(rec.Name, nv);
					AlphaTool.DebugBrowser_InvalidateEntityNameCache(capDef);
					this.StartCoroutine(this.ShowDebugScreenCardImpl(
						this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
				}
			});
			yPos -= 42f; rowIdx++;
		}

		// === 特殊行：卡牌描述 ===
		{
			string curVal = CardTextBuilder.GetRawCardTextInHand(cardId);
			if (!string.IsNullOrEmpty(curVal) && curVal.Contains("</b><b>"))
			{
				string suggested = curVal.Replace("</b><b>", "</b>\\n<b>");
				this.Debug("CardText Suggested(with \\n): " + AlphaTool.DebugBrowser_MakeDebugPreview(suggested, 120));
			}
			EntityDef capDef = entityDef;
			GameObject row = new GameObject("SpecialRow_Desc");
			row.transform.SetParent(content, false);
			row.AddComponent<Image>().color = new Color(0.1f, 0.18f, 0.22f, 1f);
			RectTransform rowRt = row.GetComponent<RectTransform>();
			rowRt.anchorMin = new Vector2(0f, 1f); rowRt.anchorMax = new Vector2(1f, 1f);
			rowRt.pivot = new Vector2(0.5f, 1f);
			rowRt.anchoredPosition = new Vector2(0f, yPos);
			rowRt.sizeDelta = new Vector2(0f, 110f);
			GameObject lbObj = new GameObject("Label");
			lbObj.transform.SetParent(row.transform, false);
			Text lbText = lbObj.AddComponent<Text>();
			lbText.text = "CardText"; lbText.font = font; lbText.fontSize = 15;
			lbText.color = new Color(0.6f, 0.85f, 1f, 1f); lbText.alignment = TextAnchor.UpperLeft;
			RectTransform lbRt = lbObj.GetComponent<RectTransform>();
			lbRt.anchorMin = new Vector2(0f, 0f); lbRt.anchorMax = new Vector2(0.38f, 1f);
			lbRt.offsetMin = new Vector2(8f, 1f); lbRt.offsetMax = new Vector2(-2f, -1f);
			GameObject inBg = new GameObject("Input");
			inBg.transform.SetParent(row.transform, false);
			inBg.AddComponent<Image>().color = new Color(0.18f, 0.2f, 0.28f, 1f);
			RectTransform inRt = inBg.GetComponent<RectTransform>();
			inRt.anchorMin = new Vector2(0.38f, 0f); inRt.anchorMax = new Vector2(1f, 1f);
			inRt.offsetMin = new Vector2(2f, 2f); inRt.offsetMax = new Vector2(-4f, -2f);
			GameObject inTxtObj = new GameObject("Text");
			inTxtObj.transform.SetParent(inBg.transform, false);
			Text inTxtComp = inTxtObj.AddComponent<Text>();
			inTxtComp.font = font; inTxtComp.fontSize = 16; inTxtComp.color = Color.white;
			inTxtComp.alignment = TextAnchor.UpperLeft; inTxtComp.supportRichText = false;
			inTxtComp.horizontalOverflow = HorizontalWrapMode.Wrap;
			inTxtComp.verticalOverflow = VerticalWrapMode.Overflow;
			RectTransform inTxtRt = inTxtObj.GetComponent<RectTransform>();
			inTxtRt.anchorMin = Vector2.zero; inTxtRt.anchorMax = Vector2.one;
			inTxtRt.offsetMin = new Vector2(4f, 1f); inTxtRt.offsetMax = new Vector2(-4f, -1f);
			InputField inField = inBg.AddComponent<InputField>();
			inField.textComponent = inTxtComp;
			inField.lineType = InputField.LineType.MultiLineNewline;
			inField.text = curVal;
			inField.onEndEdit.AddListener(delegate(string nv)
			{
				CardDbfRecord rec = GameDbf.GetIndex().GetCardRecord(capDef.GetCardId());
				if (rec != null && rec.TextInHand != null)
				{
					AlphaTool.DebugBrowser_SetDbfLocString(rec.TextInHand, nv);
					this.StartCoroutine(this.ShowDebugScreenCardImpl(
						this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
				}
			});
			yPos -= 118f; rowIdx++;
		}

		// === 特殊行：扩展包 (CardSet) ===
		{
			TAG_CARD_SET curCardSet = entityDef.GetCardSet();
			string setName = GameStrings.GetCardSetName(curCardSet);
			string capturedCardId2 = cardId;
			GameObject row = new GameObject("SpecialRow_CardSet");
			row.transform.SetParent(content, false);
			row.AddComponent<Image>().color = new Color(0.1f, 0.2f, 0.15f, 1f);
			RectTransform rowRt = row.GetComponent<RectTransform>();
			rowRt.anchorMin = new Vector2(0f, 1f); rowRt.anchorMax = new Vector2(1f, 1f);
			rowRt.pivot = new Vector2(0.5f, 1f);
			rowRt.anchoredPosition = new Vector2(0f, yPos);
			rowRt.sizeDelta = new Vector2(0f, 34f);
			GameObject lbObj = new GameObject("Label");
			lbObj.transform.SetParent(row.transform, false);
			Text lbText = lbObj.AddComponent<Text>();
			lbText.text = "CardSet"; lbText.font = font; lbText.fontSize = 15;
			lbText.color = new Color(0.7f, 0.9f, 0.7f, 1f); lbText.alignment = TextAnchor.MiddleLeft;
			RectTransform lbRt = lbObj.GetComponent<RectTransform>();
			lbRt.anchorMin = new Vector2(0f, 0f); lbRt.anchorMax = new Vector2(0.38f, 1f);
			lbRt.offsetMin = new Vector2(8f, 1f); lbRt.offsetMax = new Vector2(-2f, -1f);
			
			// 输入框（显示数值ID）
			GameObject inBg = new GameObject("Input");
			inBg.transform.SetParent(row.transform, false);
			inBg.AddComponent<Image>().color = new Color(0.18f, 0.25f, 0.2f, 1f);
			RectTransform inRt = inBg.GetComponent<RectTransform>();
			inRt.anchorMin = new Vector2(0.38f, 0f); inRt.anchorMax = new Vector2(0.6f, 1f);
			inRt.offsetMin = new Vector2(2f, 2f); inRt.offsetMax = new Vector2(-2f, -2f);
			GameObject inTxtObj = new GameObject("Text");
			inTxtObj.transform.SetParent(inBg.transform, false);
			Text inTxtComp = inTxtObj.AddComponent<Text>();
			inTxtComp.font = font; inTxtComp.fontSize = 16; inTxtComp.color = Color.white;
			inTxtComp.alignment = TextAnchor.MiddleCenter; inTxtComp.supportRichText = false;
			RectTransform inTxtRt = inTxtObj.GetComponent<RectTransform>();
			inTxtRt.anchorMin = Vector2.zero; inTxtRt.anchorMax = Vector2.one;
			inTxtRt.offsetMin = new Vector2(4f, 1f); inTxtRt.offsetMax = new Vector2(-4f, -1f);
			InputField inField = inBg.AddComponent<InputField>();
			inField.textComponent = inTxtComp; inField.text = ((int)curCardSet).ToString();
			inField.contentType = InputField.ContentType.IntegerNumber;
			inField.onEndEdit.AddListener(delegate(string nv)
			{
				int newSetId;
				if (!int.TryParse(nv, out newSetId)) return;
				
				// 修改 CardSetTimingDbfRecord
				CardDbfRecord cardRec = GameDbf.GetIndex().GetCardRecord(capturedCardId2);
				if (cardRec != null)
				{
					List<CardSetTimingDbfRecord> timingList = GameUtils.GetCardSetTimingsForCard(cardRec.ID);
					if (timingList != null && timingList.Count > 0)
					{
						foreach (CardSetTimingDbfRecord timing in timingList)
						{
							timing.SetVar("CARD_SET_ID", newSetId);
						}
					}
					
					// 清除 CardDbfRecord 的 WatermarkTextureOverride
					cardRec.SetVar("WATERMARK_TEXTURE_OVERRIDE", null);
				}
				
				// 重新创建 Actor 以刷新水印
				this.StartCoroutine(this.ShowDebugScreenCardImpl(
					this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
			});
			
			// 名称显示（右侧 40%）
			GameObject nameDisplayObj = new GameObject("SetNameDisplay");
			nameDisplayObj.transform.SetParent(row.transform, false);
			Text nameDisplayText = nameDisplayObj.AddComponent<Text>();
			nameDisplayText.text = setName;
			nameDisplayText.font = font;
			nameDisplayText.fontSize = 15;
			nameDisplayText.color = new Color(0.8f, 1f, 0.8f, 1f);
			nameDisplayText.alignment = TextAnchor.MiddleLeft;
			RectTransform nameDisplayRt = nameDisplayObj.GetComponent<RectTransform>();
			nameDisplayRt.anchorMin = new Vector2(0.6f, 0f); nameDisplayRt.anchorMax = new Vector2(1f, 1f);
			nameDisplayRt.offsetMin = new Vector2(4f, 1f); nameDisplayRt.offsetMax = new Vector2(-4f, -1f);
			
			yPos -= 42f; rowIdx++;
		}

		System.Collections.Generic.HashSet<int> enumTagIds = new System.Collections.Generic.HashSet<int>();
		foreach (GAME_TAG t2 in (GAME_TAG[])System.Enum.GetValues(typeof(GAME_TAG)))
			enumTagIds.Add((int)t2);

		System.Collections.Generic.List<System.Collections.Generic.KeyValuePair<int, int>> tagList =
			new System.Collections.Generic.List<System.Collections.Generic.KeyValuePair<int, int>>(
				entityDef.GetTags().GetMap());
		tagList.Sort((a, b) => a.Key.CompareTo(b.Key));

		foreach (System.Collections.Generic.KeyValuePair<int, int> tagKV in tagList)
		{
			int val = tagKV.Value;
			if (val == 0) continue;

			int capturedTagIntId = tagKV.Key;
			string tagName = enumTagIds.Contains(capturedTagIntId)
				? ((GAME_TAG)capturedTagIntId).ToString()
				: capturedTagIntId.ToString();
			EntityDef capturedDef = entityDef;

			GameObject row = new GameObject("TagRow_" + tagName);
			row.transform.SetParent(content, false);
			Image rowBg = row.AddComponent<Image>();
			rowBg.color = (rowIdx % 2 == 0) ? new Color(0.12f, 0.12f, 0.18f, 1f) : new Color(0.09f, 0.09f, 0.14f, 1f);
			RectTransform rowRt = row.GetComponent<RectTransform>();
			rowRt.anchorMin = new Vector2(0f, 1f); rowRt.anchorMax = new Vector2(1f, 1f);
			rowRt.pivot = new Vector2(0.5f, 1f);
			rowRt.anchoredPosition = new Vector2(0f, yPos);
			rowRt.sizeDelta = new Vector2(-4f, 34f);

			// Tag 名称标签（左 55%）
			GameObject nameObj = new GameObject("TagName");
			nameObj.transform.SetParent(row.transform, false);
			Text nameText = nameObj.AddComponent<Text>();
			nameText.text = tagName;
			nameText.font = font;
			nameText.fontSize = 17;
			nameText.color = new Color(0.85f, 0.85f, 0.85f, 1f);
			nameText.alignment = TextAnchor.MiddleLeft;
			RectTransform nameRt = nameObj.GetComponent<RectTransform>();
			nameRt.anchorMin = new Vector2(0f, 0f); nameRt.anchorMax = new Vector2(0.55f, 1f);
			nameRt.offsetMin = new Vector2(8f, 1f); nameRt.offsetMax = new Vector2(-2f, -1f);

			// 数值输入框（中间 27%）
			GameObject inputBg = new GameObject("ValInput");
			inputBg.transform.SetParent(row.transform, false);
			Image inputImg = inputBg.AddComponent<Image>();
			inputImg.color = new Color(0.2f, 0.2f, 0.3f, 1f);
			RectTransform inputBgRt = inputBg.GetComponent<RectTransform>();
			inputBgRt.anchorMin = new Vector2(0.55f, 0f); inputBgRt.anchorMax = new Vector2(0.82f, 1f);
			inputBgRt.offsetMin = new Vector2(2f, 2f); inputBgRt.offsetMax = new Vector2(-2f, -2f);

			GameObject inputTextObj = new GameObject("Text");
			inputTextObj.transform.SetParent(inputBg.transform, false);
			Text inputTextComp = inputTextObj.AddComponent<Text>();
			inputTextComp.font = font;
			inputTextComp.fontSize = 17;
			inputTextComp.color = Color.white;
			inputTextComp.alignment = TextAnchor.MiddleCenter;
			inputTextComp.supportRichText = false;
			RectTransform inputTextRt = inputTextObj.GetComponent<RectTransform>();
			inputTextRt.anchorMin = Vector2.zero; inputTextRt.anchorMax = Vector2.one;
			inputTextRt.offsetMin = new Vector2(2f, 1f); inputTextRt.offsetMax = new Vector2(-2f, -1f);

			InputField inputField = inputBg.AddComponent<InputField>();
			inputField.textComponent = inputTextComp;
			inputField.text = val.ToString();
			inputField.contentType = InputField.ContentType.IntegerNumber;

			inputField.onEndEdit.AddListener(delegate(string newValStr)
			{
				int newVal;
				if (!int.TryParse(newValStr, out newVal)) return;
				capturedDef.SetTag(capturedTagIntId, newVal);
				capturedDef.RemoveCachedEntityRaces();
				this.StartCoroutine(this.ShowDebugScreenCardImpl(
					this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
			});

			// 应用按钮（右 18%）
			InputField capturedInputField = inputField;
			string capturedTagName = tagName;
			GameObject applyBtnObj = new GameObject("ApplyBtn");
			applyBtnObj.transform.SetParent(row.transform, false);
			Image applyBtnImg = applyBtnObj.AddComponent<Image>();
			applyBtnImg.color = new Color(0.18f, 0.38f, 0.22f, 1f);
			Button applyBtn = applyBtnObj.AddComponent<Button>();
			applyBtn.targetGraphic = applyBtnImg;
			ColorBlock applyColors = applyBtn.colors;
			applyColors.highlightedColor = new Color(0.28f, 0.55f, 0.32f, 1f);
			applyColors.pressedColor = new Color(0.1f, 0.25f, 0.14f, 1f);
			applyBtn.colors = applyColors;
			RectTransform applyRt = applyBtnObj.GetComponent<RectTransform>();
			applyRt.anchorMin = new Vector2(0.82f, 0f); applyRt.anchorMax = new Vector2(1f, 1f);
			applyRt.offsetMin = new Vector2(2f, 2f); applyRt.offsetMax = new Vector2(-2f, -2f);
			GameObject applyLblObj = new GameObject("Label");
			applyLblObj.transform.SetParent(applyBtnObj.transform, false);
			Text applyLblText = applyLblObj.AddComponent<Text>();
			applyLblText.text = "筛选";
			applyLblText.font = font;
			applyLblText.fontSize = 14;
			applyLblText.color = Color.white;
			applyLblText.alignment = TextAnchor.MiddleCenter;
			RectTransform applyLblRt = applyLblObj.GetComponent<RectTransform>();
			applyLblRt.anchorMin = Vector2.zero; applyLblRt.anchorMax = Vector2.one;
			applyLblRt.offsetMin = Vector2.zero; applyLblRt.offsetMax = Vector2.zero;
			applyBtn.onClick.AddListener(delegate
			{
				int applyVal;
				if (!int.TryParse(capturedInputField.text, out applyVal)) return;
				this.m_debugBrowserTagFilterId = capturedTagIntId;
				this.m_debugBrowserTagFilterValue = applyVal;
				if (this.m_debugBrowserTagFilterInfoText != null)
					this.m_debugBrowserTagFilterInfoText.text = "Tag: " + capturedTagName + " = " + applyVal;
				if (this.m_debugBrowserCardContent != null)
				{
					this.m_debugBrowserPopGen++;
					this.StartCoroutine(this.DebugBrowser_PopulateCardsAsync(this.m_debugBrowserCardContent, actorHolder, cam));
				}
			});
			yPos -= 42f;
			rowIdx++;
		}

		contentRt.sizeDelta = new Vector2(0f, Mathf.Abs(yPos) + 10f);
	}
	private void UpdateCardListSelection(Transform cardContent)
	{
		if (cardContent == null) return;
		for (int i = 0; i < cardContent.childCount; i++)
		{
			Transform child = cardContent.GetChild(i);
			AlphaTool.CardListItemMeta itemMeta = child.GetComponent<AlphaTool.CardListItemMeta>();
			if (itemMeta != null && itemMeta.BackgroundImage != null)
			{
				if (itemMeta.CardId == this.m_debugBrowserSelectedCardId)
				{
					// 选中状态：使用橙黄色
					itemMeta.BackgroundImage.color = new Color(0.8f, 0.5f, 0.1f, 1f);
				}
				else
				{
					// 未选中状态：使用默认深灰色
					itemMeta.BackgroundImage.color = new Color(0.15f, 0.15f, 0.15f, 1f);
				}
			}
		}
	}
	private static void DebugBrowser_SetDbfLocString(DbfLocValue locVal, string value)
	{
		System.Type t = typeof(DbfLocValue);
		System.Reflection.FieldInfo strippedFi = t.GetField("m_stripped",
			System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
		bool stripped = strippedFi != null && (bool)strippedFi.GetValue(locVal);
		if (stripped)
		{
			System.Reflection.FieldInfo cvFi = t.GetField("m_currentLocaleValue",
				System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
			if (cvFi != null)
			{
				cvFi.SetValue(locVal, value);
			}
			else
			{
				UnityEngine.Debug.LogWarning("[inject] DebugBrowser_SetDbfLocString — DbfLocValue.m_currentLocaleValue field not found, falling back to SetString");
			}
			locVal.SetString(value);
		}
		else
		{
			locVal.SetString(value);
		}
	}
	private static void DebugBrowser_InvalidateEntityNameCache(EntityDef def)
	{
		System.Type defType = typeof(EntityDef);
		System.Reflection.FieldInfo cacheFi = defType.GetField("m_cachedEntityName",
			System.Reflection.BindingFlags.NonPublic | System.Reflection.BindingFlags.Instance);
		if (cacheFi == null)
		{
			UnityEngine.Debug.LogWarning("[inject] InvalidateEntityNameCache — EntityDef.m_cachedEntityName field not found, may have been renamed");
			return;
		}
		object cached = cacheFi.GetValue(def);
		if (cached == null) return;
		System.Reflection.FieldInfo nameFi = cached.GetType().GetField("Name",
			System.Reflection.BindingFlags.Public | System.Reflection.BindingFlags.Instance);
		if (nameFi == null)
		{
			UnityEngine.Debug.LogWarning("[inject] InvalidateEntityNameCache — cached entity name 'Name' field not found, type may have changed");
			return;
		}
		nameFi.SetValue(cached, null);
		cacheFi.SetValue(def, cached);
	}
	private static string DebugBrowser_MakeDebugPreview(string value, int maxLen)
	{
		if (value == null)
		{
			return "<null>";
		}
		string normalized = value.Replace("\r", "\\r").Replace("\n", "\\n");
		if (normalized.Length <= maxLen)
		{
			return normalized;
		}
		return normalized.Substring(0, maxLen) + "...";
	}
	private void ShowDebugBrowser()
	{
		GameObject root = new GameObject("DebugScreenRoot");
		root.transform.SetParent(this.m_contentRoot.transform, false);
		RectTransform rootRt = root.AddComponent<RectTransform>();
		rootRt.anchorMin = Vector2.zero;
		rootRt.anchorMax = Vector2.one;
		rootRt.offsetMin = Vector2.zero;
		rootRt.offsetMax = Vector2.zero;
		this.m_debugBrowserPremium = TAG_PREMIUM.NORMAL;
		this.m_debugBrowserSelectedCardId = null;

		// 背景
		GameObject bg = this.DebugUI_MakeImage(root.transform, "BG", new Color(0f, 0f, 0f, 0.95f));
		this.DebugUI_StretchFull(bg.GetComponent<RectTransform>());

		// ===== 主体区域 (顶部50px以下) =====
		// 左栏 25%：搜索框 + 卡牌列表
		GameObject leftPanel = this.DebugUI_MakePanel(root.transform, "LeftPanel",
			new Vector2(0f, 0f), new Vector2(0.25f, 1f),
			new Vector2(5f, 5f), new Vector2(-5f, -105f));

		// 卡牌列表 ScrollRect (全高)
		GameObject cardScroll = this.DebugUI_MakeScrollRect(leftPanel.transform, "CardScroll");

		// 中栏 25%：Tag 查看 / 编辑区
		GameObject midPanel = this.DebugUI_MakePanel(root.transform, "MidPanel",
			new Vector2(0.25f, 0f), new Vector2(0.5f, 1f),
			new Vector2(5f, 5f), new Vector2(-5f, -105f));

		// 右栏 50%：预览区
		GameObject rightPanel = this.DebugUI_MakePanel(root.transform, "RightPanel",
			new Vector2(0.5f, 0f), new Vector2(1f, 1f),
			new Vector2(5f, 5f), new Vector2(-5f, -105f));

		GameObject actorHolder;
		Camera camera = this.ShowDebugBrowser_SetupPreview(root.transform, rightPanel.transform, out actorHolder);

		// 初始化中栏 Tag 面板（actorHolder/camera 已就绪）
		this.ShowDebugBrowser_SetupMidPanel(midPanel.transform, actorHolder, camera);

		Transform cardContent = cardScroll.transform.Find("Viewport/Content");

		Transform filterBar2 = this.ShowDebugBrowser_SetupFilterBar(root.transform, cardContent, actorHolder, camera);

		// 导出按钮（第二排靠右）
		this.ShowDebugBrowser_SetupExportButtons(filterBar2);

		// 初始加载全部
		this.m_debugBrowserCurrentSetId = 0;
		this.m_debugBrowserCurrentCardType = 0;
		this.m_debugBrowserCurrentClass = 0;
		this.m_debugBrowserCurrentRarity = 0;
		this.m_debugBrowserCurrentRace = 0;
		this.m_debugBrowserCurrentSpellSchool = 0;
		this.m_debugBrowserCurrentCollectible = -1;
		this.m_debugBrowserCurrentFilter = "";
		this.m_debugBrowserTagFilterId = -1;
		this.m_debugBrowserCardContent = cardContent;
		this.m_debugBrowserPopGen++;
		base.StartCoroutine(this.DebugBrowser_PopulateCardsAsync(cardContent, actorHolder, camera));
	}
	private Camera ShowDebugBrowser_SetupPreview(Transform rootTransform, Transform rightPanelTransform, out GameObject actorHolder)
	{
		// 预览背景
		GameObject previewBgObj = new GameObject("PreviewBG");
		previewBgObj.transform.SetParent(rightPanelTransform, false);
		Image previewBGImage = previewBgObj.AddComponent<Image>();
		previewBGImage.color = Color.black;
		previewBGImage.raycastTarget = false;
		RectTransform previewBgRt = previewBgObj.GetComponent<RectTransform>();
		previewBgRt.anchorMin = Vector2.zero; previewBgRt.anchorMax = Vector2.one;
		previewBgRt.offsetMin = new Vector2(10f, 10f);
		previewBgRt.offsetMax = new Vector2(-10f, -10f);

		// 相机渲染纹理
		int texH = Mathf.Clamp(Screen.height - 120, 512, 2160);
		RenderTexture renderTexture = new RenderTexture(
			Mathf.Clamp(Mathf.RoundToInt((float)texH * CARD_ASPECT_RATIO), 320, 1566), texH, 16);
		renderTexture.Create();
		this.m_debugBrowserRenderTexture = renderTexture;

		GameObject camObj = new GameObject("DebugCardCamera");
		camObj.transform.SetParent(rootTransform, false);
		Camera camera = camObj.AddComponent<Camera>();
		camera.clearFlags = CameraClearFlags.Depth;
		camera.depth = 99f;
		camera.orthographic = true;
		camera.orthographicSize = 2.5f;
		camera.nearClipPlane = 0.1f;
		camera.farClipPlane = 50f;
		camera.cullingMask = -1;
		camera.targetTexture = renderTexture;
		camObj.transform.position = new Vector3(9000f, 9010f, 9000f);
		camObj.transform.rotation = Quaternion.Euler(90f, 0f, 0f);

		// 预览图
		GameObject previewObj = new GameObject("CardPreview");
		previewObj.transform.SetParent(rightPanelTransform, false);
		RawImage rawImage = previewObj.AddComponent<RawImage>();
		rawImage.texture = renderTexture;
		rawImage.raycastTarget = false;
		AspectRatioFitter arf = previewObj.AddComponent<AspectRatioFitter>();
		arf.aspectMode = AspectRatioFitter.AspectMode.FitInParent;
		arf.aspectRatio = CARD_ASPECT_RATIO;
		RectTransform previewRt = previewObj.GetComponent<RectTransform>();
		previewRt.anchorMin = Vector2.zero; previewRt.anchorMax = Vector2.one;
		previewRt.pivot = new Vector2(0.5f, 0.5f);
		previewRt.offsetMin = new Vector2(10f, 10f);
		previewRt.offsetMax = new Vector2(-10f, -10f);

		actorHolder = new GameObject("ActorHolder");
		actorHolder.transform.SetParent(rootTransform, false);

		return camera;
	}
	private void ShowDebugBrowser_SetupMidPanel(Transform midPanelTransform, GameObject actorHolder, Camera cam)
	{
		// tagScroll 上方占满，底部留 50px 给新增行
		GameObject tagScroll = this.DebugUI_MakeScrollRect(midPanelTransform, "TagScroll");
		tagScroll.GetComponent<RectTransform>().offsetMin = new Vector2(0f, 50f);
		this.m_debugBrowserTagContent = tagScroll.transform.Find("Viewport/Content");

		// 新增 tag 行（固定底部 50px）
		GameObject addTagBar = new GameObject("AddTagBar");
		addTagBar.transform.SetParent(midPanelTransform, false);
		addTagBar.AddComponent<Image>().color = new Color(0.1f, 0.15f, 0.22f, 1f);
		RectTransform addTagRt = addTagBar.GetComponent<RectTransform>();
		addTagRt.anchorMin = new Vector2(0f, 0f); addTagRt.anchorMax = new Vector2(1f, 0f);
		addTagRt.pivot = new Vector2(0.5f, 0f);
		addTagRt.anchoredPosition = new Vector2(0f, 0f);
		addTagRt.sizeDelta = new Vector2(0f, 50f);

		// tag 名称输入框（左 50%）
		GameObject tagNameInputBg = new GameObject("AddTagName");
		tagNameInputBg.transform.SetParent(addTagBar.transform, false);
		tagNameInputBg.AddComponent<Image>().color = new Color(0.18f, 0.18f, 0.28f, 1f);
		RectTransform tagNameRt = tagNameInputBg.GetComponent<RectTransform>();
		tagNameRt.anchorMin = new Vector2(0f, 0f); tagNameRt.anchorMax = new Vector2(0.5f, 1f);
		tagNameRt.offsetMin = new Vector2(4f, 4f); tagNameRt.offsetMax = new Vector2(-2f, -4f);
		GameObject tagNamePH = new GameObject("Placeholder");
		tagNamePH.transform.SetParent(tagNameInputBg.transform, false);
		Text tagNamePHText = tagNamePH.AddComponent<Text>();
		tagNamePHText.text = "Tag名/ID";
		tagNamePHText.font = this.DebugUI_GetUIFont();
		tagNamePHText.fontSize = 14; tagNamePHText.color = new Color(0.45f, 0.45f, 0.45f, 1f);
		tagNamePHText.alignment = TextAnchor.MiddleCenter;
		RectTransform tagNamePHRt = tagNamePH.GetComponent<RectTransform>();
		tagNamePHRt.anchorMin = Vector2.zero; tagNamePHRt.anchorMax = Vector2.one;
		tagNamePHRt.offsetMin = new Vector2(4f, 1f); tagNamePHRt.offsetMax = new Vector2(-4f, -1f);
		GameObject tagNameTextObj = new GameObject("Text");
		tagNameTextObj.transform.SetParent(tagNameInputBg.transform, false);
		Text tagNameTextComp = tagNameTextObj.AddComponent<Text>();
		tagNameTextComp.font = this.DebugUI_GetUIFont();
		tagNameTextComp.fontSize = 14; tagNameTextComp.color = Color.white;
		tagNameTextComp.alignment = TextAnchor.MiddleCenter;
		tagNameTextComp.supportRichText = false;
		RectTransform tagNameTextRt = tagNameTextObj.GetComponent<RectTransform>();
		tagNameTextRt.anchorMin = Vector2.zero; tagNameTextRt.anchorMax = Vector2.one;
		tagNameTextRt.offsetMin = new Vector2(4f, 1f); tagNameTextRt.offsetMax = new Vector2(-4f, -1f);
		InputField addTagNameInput = tagNameInputBg.AddComponent<InputField>();
		addTagNameInput.textComponent = tagNameTextComp;
		addTagNameInput.placeholder = tagNamePHText;

		// 数値输入框（中 28%）
		GameObject tagValInputBg = new GameObject("AddTagVal");
		tagValInputBg.transform.SetParent(addTagBar.transform, false);
		tagValInputBg.AddComponent<Image>().color = new Color(0.18f, 0.18f, 0.28f, 1f);
		RectTransform tagValRt = tagValInputBg.GetComponent<RectTransform>();
		tagValRt.anchorMin = new Vector2(0.5f, 0f); tagValRt.anchorMax = new Vector2(0.78f, 1f);
		tagValRt.offsetMin = new Vector2(2f, 4f); tagValRt.offsetMax = new Vector2(-2f, -4f);
		GameObject tagValPH = new GameObject("Placeholder");
		tagValPH.transform.SetParent(tagValInputBg.transform, false);
		Text tagValPHText = tagValPH.AddComponent<Text>();
		tagValPHText.text = "0";
		tagValPHText.font = this.DebugUI_GetUIFont();
		tagValPHText.fontSize = 14; tagValPHText.color = new Color(0.45f, 0.45f, 0.45f, 1f);
		tagValPHText.alignment = TextAnchor.MiddleCenter;
		RectTransform tagValPHRt = tagValPH.GetComponent<RectTransform>();
		tagValPHRt.anchorMin = Vector2.zero; tagValPHRt.anchorMax = Vector2.one;
		tagValPHRt.offsetMin = new Vector2(4f, 1f); tagValPHRt.offsetMax = new Vector2(-4f, -1f);
		GameObject tagValTextObj = new GameObject("Text");
		tagValTextObj.transform.SetParent(tagValInputBg.transform, false);
		Text tagValTextComp = tagValTextObj.AddComponent<Text>();
		tagValTextComp.font = this.DebugUI_GetUIFont();
		tagValTextComp.fontSize = 14; tagValTextComp.color = Color.white;
		tagValTextComp.alignment = TextAnchor.MiddleCenter;
		tagValTextComp.supportRichText = false;
		RectTransform tagValTextRt = tagValTextObj.GetComponent<RectTransform>();
		tagValTextRt.anchorMin = Vector2.zero; tagValTextRt.anchorMax = Vector2.one;
		tagValTextRt.offsetMin = new Vector2(4f, 1f); tagValTextRt.offsetMax = new Vector2(-4f, -1f);
		InputField addTagValInput = tagValInputBg.AddComponent<InputField>();
		addTagValInput.textComponent = tagValTextComp;
		addTagValInput.placeholder = tagValPHText;
		addTagValInput.contentType = InputField.ContentType.IntegerNumber;
		addTagValInput.text = "1";

		// 确认按钮（右 22%）
		GameObject addBtnObj = new GameObject("AddTagBtn");
		addBtnObj.transform.SetParent(addTagBar.transform, false);
		Image addBtnImg = addBtnObj.AddComponent<Image>();
		addBtnImg.color = new Color(0.2f, 0.4f, 0.6f, 1f);
		Button addBtn = addBtnObj.AddComponent<Button>();
		addBtn.targetGraphic = addBtnImg;
		ColorBlock addCB = addBtn.colors;
		addCB.highlightedColor = new Color(0.3f, 0.55f, 0.8f, 1f);
		addCB.pressedColor = new Color(0.1f, 0.25f, 0.45f, 1f);
		addBtn.colors = addCB;
		RectTransform addBtnRt = addBtnObj.GetComponent<RectTransform>();
		addBtnRt.anchorMin = new Vector2(0.78f, 0f); addBtnRt.anchorMax = new Vector2(1f, 1f);
		addBtnRt.offsetMin = new Vector2(2f, 4f); addBtnRt.offsetMax = new Vector2(-4f, -4f);
		GameObject addBtnLbl = new GameObject("Label");
		addBtnLbl.transform.SetParent(addBtnObj.transform, false);
		Text addBtnText = addBtnLbl.AddComponent<Text>();
		addBtnText.text = "确认";
		addBtnText.font = this.DebugUI_GetUIFont();
		addBtnText.fontSize = 15; addBtnText.color = Color.white;
		addBtnText.alignment = TextAnchor.MiddleCenter;
		RectTransform addBtnLblRt = addBtnLbl.GetComponent<RectTransform>();
		addBtnLblRt.anchorMin = Vector2.zero; addBtnLblRt.anchorMax = Vector2.one;
		addBtnLblRt.offsetMin = Vector2.zero; addBtnLblRt.offsetMax = Vector2.zero;
		addBtn.onClick.AddListener(delegate
		{
			if (string.IsNullOrEmpty(this.m_debugBrowserSelectedCardId)) return;
			EntityDef def = DefLoader.Get().GetEntityDef(this.m_debugBrowserSelectedCardId);
			if (def == null) return;
			string tagStr = addTagNameInput.text.Trim();
			if (string.IsNullOrEmpty(tagStr)) return;
			int tagId;
			GAME_TAG parsedTag;
			if (int.TryParse(tagStr, out tagId))
			{
				parsedTag = (GAME_TAG)tagId;
			}
			else if (!System.Enum.TryParse<GAME_TAG>(tagStr, true, out parsedTag))
			{
				// 非法字符串且不是整数，跳过
				this.Debug("无效 Tag: " + tagStr);
				return;
			}
			int newVal = 1;
			int.TryParse(addTagValInput.text, out newVal);
			def.SetTag(parsedTag, newVal);
			def.RemoveCachedEntityRaces();
			this.DebugBrowser_RefreshTagPanel(this.m_debugBrowserSelectedCardId, actorHolder, cam);
			this.StartCoroutine(this.ShowDebugScreenCardImpl(
				this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
		});
	}
	private void ShowDebugBrowser_SetupExportButtons(Transform filterBar2)
	{
		// 五个导出按钮，靠右对齐放在第二排
		this.m_exportButtons = new List<GameObject>();
		this.m_exportButtonRects = new List<RectTransform>();
		string[] btnLabels = new string[] { "导出", "导出动态", "导出设置", "批量导出", "批量更新" };
		for (int bi = 0; bi < btnLabels.Length; bi++)
		{
			int captured = bi;
			string capturedLabel = btnLabels[bi];
			float btnW = 160f;
			float btnX = -(8f + (btnLabels.Length - 1 - captured) * (btnW + 6f));
			GameObject btnObj = new GameObject("ExportBtn_" + captured);
			btnObj.transform.SetParent(filterBar2, false);
			this.m_exportButtons.Add(btnObj);
			Image btnImg = btnObj.AddComponent<Image>();
			btnImg.color = new Color(0.2f, 0.2f, 0.35f, 1f);
			Button btn = btnObj.AddComponent<Button>();
			btn.targetGraphic = btnImg;
			ColorBlock cb = btn.colors;
			cb.highlightedColor = new Color(0.35f, 0.35f, 0.6f, 1f);
			cb.pressedColor = new Color(0.1f, 0.1f, 0.25f, 1f);
			btn.colors = cb;
			RectTransform btnRt = btnObj.GetComponent<RectTransform>();
			this.m_exportButtonRects.Add(btnRt);
			btnRt.anchorMin = new Vector2(1f, 0f); btnRt.anchorMax = new Vector2(1f, 1f);
			btnRt.pivot = new Vector2(1f, 0.5f);
			btnRt.anchoredPosition = new Vector2(btnX, 0f);
			btnRt.sizeDelta = new Vector2(btnW, -8f);
			GameObject lblObj = new GameObject("Label");
			lblObj.transform.SetParent(btnObj.transform, false);
			Text lblText = lblObj.AddComponent<Text>();
			lblText.text = capturedLabel;
			lblText.font = this.DebugUI_GetUIFont();
			lblText.fontSize = 17;
			lblText.color = Color.white;
			lblText.alignment = TextAnchor.MiddleCenter;
			RectTransform lblRt = lblObj.GetComponent<RectTransform>();
			lblRt.anchorMin = Vector2.zero; lblRt.anchorMax = Vector2.one;
			lblRt.offsetMin = new Vector2(4f, 2f); lblRt.offsetMax = new Vector2(-4f, -2f);
			if (captured == 0)
			{
				btn.onClick.AddListener(delegate
				{
					if (string.IsNullOrEmpty(this.m_debugBrowserSelectedCardId)) { this.Debug("请先选择一张卡牌"); return; }
					this.RenderAndSave(this.m_debugBrowserSelectedCardId, this.m_debugBrowserPremium, this.m_exportWidth, this.m_exportHeight, this.m_debugBrowserCardStyle == 1, this.m_debugBrowserCardStyle == 2);
					this.Debug("已导出: " + this.m_debugBrowserSelectedCardId);
				});
			}
			else if (captured == 1)
			{
				btn.onClick.AddListener(delegate
				{
					if (string.IsNullOrEmpty(this.m_debugBrowserSelectedCardId)) { this.Debug("请先选择一张卡牌"); return; }
					int totalFrames = Mathf.RoundToInt(this.m_exportDynamicDuration * 60f);
					this.RenderDynamicAndSave(this.m_debugBrowserSelectedCardId, this.m_debugBrowserPremium, this.m_exportWidth, this.m_exportHeight, this.m_debugBrowserCardStyle == 1, this.m_debugBrowserCardStyle == 2, "", 0.8f, this.m_exportDynamicDuration);
					this.Debug(string.Format("正在导出动态帧 ({0}s/{1}帧): {2}", this.m_exportDynamicDuration, totalFrames, this.m_debugBrowserSelectedCardId));
				});
			}
			else if (captured == 2)
			{
				btn.onClick.AddListener(delegate
				{
					this.ShowExportSettingsDialog();
				});
			}
			else if (captured == 3)
			{
				btn.onClick.AddListener(delegate
				{
					this.StartCoroutine(this.BatchExportFilteredCards());
				});
			}
			else
			{
				this.m_batchUpdateBtn = btn;
				btn.gameObject.SetActive(this.m_isConfigReady);
				btn.onClick.AddListener(delegate
				{
					this.BatchUpdate();
				});
			}
		}
	}
	private Transform ShowDebugBrowser_SetupFilterBar(Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		// ===== 顶部筛选栏 (50px) =====
		GameObject filterBar = new GameObject("FilterBar");
		filterBar.transform.SetParent(rootTransform, false);
		filterBar.AddComponent<Image>().color = new Color(0.1f, 0.1f, 0.1f, 1f);
		RectTransform filterBarRt = filterBar.GetComponent<RectTransform>();
		filterBarRt.anchorMin = new Vector2(0f, 1f);
		filterBarRt.anchorMax = new Vector2(1f, 1f);
		filterBarRt.pivot = new Vector2(0.5f, 1f);
		filterBarRt.anchoredPosition = new Vector2(0f, 0f);
		filterBarRt.sizeDelta = new Vector2(0f, 50f);


		// === 单次遍历全量卡牌，预计算所有筛选维度计数 ===
		var _allDefs = DefLoader.Get().GetAllEntityDefs();
		if (_allDefs == null) { return null; }
		this.m_filterSetCounts = new Dictionary<int, int>();
		this.m_filterTypeCounts = new Dictionary<int, int>();
		this.m_filterClassCounts = new Dictionary<int, int>();
		this.m_filterRarityCounts = new Dictionary<int, int>();
		this.m_filterRaceCounts = new Dictionary<int, int>();
		this.m_filterSpellSchoolCounts = new Dictionary<int, int>();
		foreach (var _kv in _allDefs)
		{
			if (_kv.Key == "PlaceholderCard" || _kv.Value == null) continue;
			var _def = _kv.Value;
			int _sid = (int)_def.GetCardSet();
			this.m_filterSetCounts.TryGetValue(_sid, out int _sc); this.m_filterSetCounts[_sid] = _sc + 1;
			int _tid = (int)_def.GetCardType();
			this.m_filterTypeCounts.TryGetValue(_tid, out int _tc); this.m_filterTypeCounts[_tid] = _tc + 1;
			if (_def.GetCardType() == TAG_CARDTYPE.ENCHANTMENT) continue;
			int _rid = (int)_def.GetRarity();
			this.m_filterRarityCounts.TryGetValue(_rid, out int _rc); this.m_filterRarityCounts[_rid] = _rc + 1;
			int _ssid = (int)_def.GetSpellSchool();
			this.m_filterSpellSchoolCounts.TryGetValue(_ssid, out int _ssc); this.m_filterSpellSchoolCounts[_ssid] = _ssc + 1;
			foreach (TAG_CLASS _c in (TAG_CLASS[])System.Enum.GetValues(typeof(TAG_CLASS)))
			{
				if (_c == TAG_CLASS.INVALID) continue;
				if (_def.HasClass(_c))
				{
					int _cid = (int)_c;
					this.m_filterClassCounts.TryGetValue(_cid, out int _cc); this.m_filterClassCounts[_cid] = _cc + 1;
				}
			}
			var _races = _def.GetRaces();
			if (_races != null)
			{
				foreach (var _r in _races)
				{
					int _raceId = (int)_r;
					this.m_filterRaceCounts.TryGetValue(_raceId, out int _rac); this.m_filterRaceCounts[_raceId] = _rac + 1;
				}
			}
		}
		this.InitCardSearch(filterBar.transform, cardContent, actorHolder, cam);
		this.InitCardSetFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);
		this.InitCardTypeFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);
		this.InitCardClassFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);
		this.InitCardRarityFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);
		this.InitCardRaceFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);
		this.InitCardSpellSchoolFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);
		this.InitCardCollectibleFilter(filterBar.transform, rootTransform, cardContent, actorHolder, cam);

		// ===== 第二排筛选栏 (50px) =====
		GameObject filterBar2 = new GameObject("FilterBar2");
		filterBar2.transform.SetParent(rootTransform, false);
		filterBar2.AddComponent<Image>().color = new Color(0.1f, 0.1f, 0.1f, 1f);
		RectTransform filterBar2Rt = filterBar2.GetComponent<RectTransform>();
		filterBar2Rt.anchorMin = new Vector2(0f, 1f);
		filterBar2Rt.anchorMax = new Vector2(1f, 1f);
		filterBar2Rt.pivot = new Vector2(0.5f, 1f);
		filterBar2Rt.anchoredPosition = new Vector2(0f, -50f);
		filterBar2Rt.sizeDelta = new Vector2(0f, 50f);

		this.InitCardPremiumFilter(filterBar2.transform, rootTransform, actorHolder, cam);
		this.InitCardStyleFilter(filterBar2.transform, rootTransform, actorHolder, cam);
		this.InitCardTagFilterInfo(filterBar2.transform, cardContent, actorHolder, cam);
		return filterBar2.transform;
	}
	private void ShowExportSettingsDialog()
	{
		GameObject dialogRoot = new GameObject("ExportSettingsDialog");
		dialogRoot.transform.SetParent(this.m_contentRoot.transform, false);
		RectTransform dialogRootRect = dialogRoot.AddComponent<RectTransform>();
		dialogRootRect.anchorMin = Vector2.zero;
		dialogRootRect.anchorMax = Vector2.one;
		dialogRootRect.offsetMin = Vector2.zero;
		dialogRootRect.offsetMax = Vector2.zero;
		
		GameObject bgOverlay = new GameObject("BGOverlay");
		bgOverlay.transform.SetParent(dialogRoot.transform, false);
		Image bgImage = bgOverlay.AddComponent<Image>();
		bgImage.color = new Color(0f, 0f, 0f, 0.8f);
		RectTransform bgRect = bgOverlay.GetComponent<RectTransform>();
		bgRect.anchorMin = Vector2.zero;
		bgRect.anchorMax = Vector2.one;
		bgRect.offsetMin = Vector2.zero;
		bgRect.offsetMax = Vector2.zero;
		Button bgButton = bgOverlay.AddComponent<Button>();
		bgButton.onClick.AddListener(delegate
		{
			UnityEngine.Object.Destroy(dialogRoot);
		});
		
		GameObject dialogPanel = new GameObject("DialogPanel");
		dialogPanel.transform.SetParent(dialogRoot.transform, false);
		Image panelImage = dialogPanel.AddComponent<Image>();
		panelImage.color = new Color(0.15f, 0.15f, 0.2f, 1f);
		RectTransform panelRect = dialogPanel.GetComponent<RectTransform>();
		panelRect.anchorMin = new Vector2(0.5f, 0.5f);
		panelRect.anchorMax = new Vector2(0.5f, 0.5f);
		panelRect.pivot = new Vector2(0.5f, 0.5f);
		panelRect.anchoredPosition = Vector2.zero;
		panelRect.sizeDelta = new Vector2(560f, 300f);
		
		GameObject titleObj = new GameObject("Title");
		titleObj.transform.SetParent(dialogPanel.transform, false);
		Text titleText = titleObj.AddComponent<Text>();
		titleText.text = "导出设置";
		titleText.font = this.DebugUI_GetUIFont();
		titleText.fontSize = 22;
		titleText.color = Color.white;
		titleText.alignment = TextAnchor.MiddleCenter;
		RectTransform titleRect = titleObj.GetComponent<RectTransform>();
		titleRect.anchorMin = new Vector2(0f, 1f);
		titleRect.anchorMax = new Vector2(1f, 1f);
		titleRect.pivot = new Vector2(0.5f, 1f);
		titleRect.anchoredPosition = new Vector2(0f, -18f);
		titleRect.sizeDelta = new Vector2(-48f, 36f);
		
		InputField durationInput = this.CreateSettingInputField(dialogPanel.transform, "动态时长(秒)", this.m_exportDynamicDuration.ToString(), new Vector2(0f, 48f));
		InputField widthInput = this.CreateSettingInputField(dialogPanel.transform, "导出宽度", this.m_exportWidth.ToString(), new Vector2(0f, -2f));
		InputField heightInput = this.CreateSettingInputField(dialogPanel.transform, "导出高度", this.m_exportHeight.ToString(), new Vector2(0f, -52f));
		
		GameObject confirmBtn = this.CreateDialogButton(dialogPanel.transform, "确认", new Vector2(-110f, -112f), new Color(0.2f, 0.5f, 0.3f, 1f));
		confirmBtn.GetComponent<Button>().onClick.AddListener(delegate
		{
			float newDuration;
			if (float.TryParse(durationInput.text, out newDuration) && newDuration > 0f)
			{
				this.m_exportDynamicDuration = newDuration;
			}
			int newWidth;
			if (int.TryParse(widthInput.text, out newWidth) && newWidth > 0)
			{
				this.m_exportWidth = newWidth;
			}
			int newHeight;
			if (int.TryParse(heightInput.text, out newHeight) && newHeight > 0)
			{
				this.m_exportHeight = newHeight;
			}
			this.Debug(string.Format("导出设置已更新: 时长={0}秒, 尺寸={1}x{2}", this.m_exportDynamicDuration, this.m_exportWidth, this.m_exportHeight));
			UnityEngine.Object.Destroy(dialogRoot);
		});
		
		GameObject cancelBtn = this.CreateDialogButton(dialogPanel.transform, "取消", new Vector2(110f, -112f), new Color(0.4f, 0.2f, 0.2f, 1f));
		cancelBtn.GetComponent<Button>().onClick.AddListener(delegate
		{
			UnityEngine.Object.Destroy(dialogRoot);
		});
	}
	private InputField CreateSettingInputField(Transform parent, string labelText, string defaultValue, Vector2 position)
	{
		GameObject rowObj = new GameObject("Row_" + labelText);
		rowObj.transform.SetParent(parent, false);
		RectTransform rowRect = rowObj.AddComponent<RectTransform>();
		rowRect.anchorMin = new Vector2(0.5f, 0.5f);
		rowRect.anchorMax = new Vector2(0.5f, 0.5f);
		rowRect.pivot = new Vector2(0.5f, 0.5f);
		rowRect.anchoredPosition = position;
		rowRect.sizeDelta = new Vector2(440f, 40f);

		GameObject labelObj = new GameObject("Label_" + labelText);
		labelObj.transform.SetParent(rowObj.transform, false);
		Text label = labelObj.AddComponent<Text>();
		label.text = labelText + ":";
		label.font = this.DebugUI_GetUIFont();
		label.fontSize = 18;
		label.color = new Color(0.9f, 0.9f, 0.9f, 1f);
		label.alignment = TextAnchor.MiddleRight;
		RectTransform labelRect = labelObj.GetComponent<RectTransform>();
		labelRect.anchorMin = new Vector2(0f, 0.5f);
		labelRect.anchorMax = new Vector2(0f, 0.5f);
		labelRect.pivot = new Vector2(0f, 0.5f);
		labelRect.anchoredPosition = new Vector2(0f, 0f);
		labelRect.sizeDelta = new Vector2(140f, 32f);
		
		GameObject inputObj = new GameObject("Input_" + labelText);
		inputObj.transform.SetParent(rowObj.transform, false);
		Image inputBg = inputObj.AddComponent<Image>();
		inputBg.color = new Color(0.25f, 0.25f, 0.35f, 1f);
		RectTransform inputRect = inputObj.GetComponent<RectTransform>();
		inputRect.anchorMin = new Vector2(0f, 0.5f);
		inputRect.anchorMax = new Vector2(0f, 0.5f);
		inputRect.pivot = new Vector2(0f, 0.5f);
		inputRect.anchoredPosition = new Vector2(160f, 0f);
		inputRect.sizeDelta = new Vector2(280f, 36f);
		
		GameObject placeholderObj = new GameObject("Placeholder");
		placeholderObj.transform.SetParent(inputObj.transform, false);
		Text placeholder = placeholderObj.AddComponent<Text>();
		placeholder.text = defaultValue;
		placeholder.font = this.DebugUI_GetUIFont();
		placeholder.fontSize = 16;
		placeholder.color = new Color(0.5f, 0.5f, 0.5f, 1f);
		placeholder.alignment = TextAnchor.MiddleLeft;
		RectTransform placeholderRect = placeholderObj.GetComponent<RectTransform>();
		placeholderRect.anchorMin = Vector2.zero;
		placeholderRect.anchorMax = Vector2.one;
		placeholderRect.offsetMin = new Vector2(8f, 2f);
		placeholderRect.offsetMax = new Vector2(-8f, -2f);
		
		GameObject textObj = new GameObject("Text");
		textObj.transform.SetParent(inputObj.transform, false);
		Text text = textObj.AddComponent<Text>();
		text.font = this.DebugUI_GetUIFont();
		text.fontSize = 16;
		text.color = Color.white;
		text.alignment = TextAnchor.MiddleLeft;
		text.supportRichText = false;
		RectTransform textRect = textObj.GetComponent<RectTransform>();
		textRect.anchorMin = Vector2.zero;
		textRect.anchorMax = Vector2.one;
		textRect.offsetMin = new Vector2(8f, 2f);
		textRect.offsetMax = new Vector2(-8f, -2f);
		
		InputField inputField = inputObj.AddComponent<InputField>();
		inputField.textComponent = text;
		inputField.placeholder = placeholder;
		inputField.text = defaultValue;
		
		return inputField;
	}
	private GameObject CreateDialogButton(Transform parent, string buttonText, Vector2 position, Color bgColor)
	{
		GameObject btnObj = new GameObject("Btn_" + buttonText);
		btnObj.transform.SetParent(parent, false);
		Image btnImage = btnObj.AddComponent<Image>();
		btnImage.color = bgColor;
		Button button = btnObj.AddComponent<Button>();
		button.targetGraphic = btnImage;
		ColorBlock colors = button.colors;
		colors.highlightedColor = new Color(bgColor.r + 0.15f, bgColor.g + 0.15f, bgColor.b + 0.15f, 1f);
		colors.pressedColor = new Color(bgColor.r - 0.1f, bgColor.g - 0.1f, bgColor.b - 0.1f, 1f);
		button.colors = colors;
		RectTransform btnRect = btnObj.GetComponent<RectTransform>();
		btnRect.anchorMin = new Vector2(0.5f, 0.5f);
		btnRect.anchorMax = new Vector2(0.5f, 0.5f);
		btnRect.pivot = new Vector2(0.5f, 0.5f);
		btnRect.anchoredPosition = position;
		btnRect.sizeDelta = new Vector2(120f, 40f);
		
		GameObject labelObj = new GameObject("Label");
		labelObj.transform.SetParent(btnObj.transform, false);
		Text labelText = labelObj.AddComponent<Text>();
		labelText.text = buttonText;
		labelText.font = this.DebugUI_GetUIFont();
		labelText.fontSize = 18;
		labelText.color = Color.white;
		labelText.alignment = TextAnchor.MiddleCenter;
		RectTransform labelRect = labelObj.GetComponent<RectTransform>();
		labelRect.anchorMin = Vector2.zero;
		labelRect.anchorMax = Vector2.one;
		labelRect.offsetMin = Vector2.zero;
		labelRect.offsetMax = Vector2.zero;
		
		return btnObj;
	}
	private void InitCardTagFilterInfo(Transform filterBarTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		Font font = this.DebugUI_GetUIFont();

		// Tag 筛选信息 label
		GameObject infoLblObj = new GameObject("TagFilterInfo");
		infoLblObj.transform.SetParent(filterBarTransform, false);
		Text infoText = infoLblObj.AddComponent<Text>();
		infoText.text = "Tag筛选: 无";
		infoText.font = font;
		infoText.fontSize = 16;
		infoText.color = new Color(0.75f, 0.75f, 0.75f, 1f);
		infoText.alignment = TextAnchor.MiddleLeft;
		RectTransform infoRt = infoLblObj.GetComponent<RectTransform>();
		infoRt.anchorMin = new Vector2(0f, 0.5f);
		infoRt.anchorMax = new Vector2(0f, 0.5f);
		infoRt.pivot = new Vector2(0f, 0.5f);
		infoRt.anchoredPosition = new Vector2(420f, 0f);
		infoRt.sizeDelta = new Vector2(220f, 36f);
		this.m_debugBrowserTagFilterInfoText = infoText;

		// 清除 [✕] 按钮
		GameObject clearBtnObj = new GameObject("TagFilterClearBtn");
		clearBtnObj.transform.SetParent(filterBarTransform, false);
		Image clearBtnImg = clearBtnObj.AddComponent<Image>();
		clearBtnImg.color = new Color(0.45f, 0.18f, 0.18f, 1f);
		Button clearBtn = clearBtnObj.AddComponent<Button>();
		clearBtn.targetGraphic = clearBtnImg;
		ColorBlock ccb = clearBtn.colors;
		ccb.highlightedColor = new Color(0.65f, 0.28f, 0.28f, 1f);
		ccb.pressedColor = new Color(0.3f, 0.1f, 0.1f, 1f);
		clearBtn.colors = ccb;
		RectTransform clearRt = clearBtnObj.GetComponent<RectTransform>();
		clearRt.anchorMin = new Vector2(0f, 0.5f);
		clearRt.anchorMax = new Vector2(0f, 0.5f);
		clearRt.pivot = new Vector2(0f, 0.5f);
		clearRt.anchoredPosition = new Vector2(644f, 0f);
		clearRt.sizeDelta = new Vector2(38f, 36f);
		GameObject clearLblObj = new GameObject("Label");
		clearLblObj.transform.SetParent(clearBtnObj.transform, false);
		Text clearLblText = clearLblObj.AddComponent<Text>();
		clearLblText.text = "\u2715";
		clearLblText.font = font;
		clearLblText.fontSize = 18;
		clearLblText.color = Color.white;
		clearLblText.alignment = TextAnchor.MiddleCenter;
		RectTransform clearLblRt = clearLblObj.GetComponent<RectTransform>();
		clearLblRt.anchorMin = Vector2.zero; clearLblRt.anchorMax = Vector2.one;
		clearLblRt.offsetMin = Vector2.zero; clearLblRt.offsetMax = Vector2.zero;
		clearBtn.onClick.AddListener(delegate
		{
			this.m_debugBrowserTagFilterId = -1;
			if (this.m_debugBrowserTagFilterInfoText != null)
				this.m_debugBrowserTagFilterInfoText.text = "Tag筛选: 无";
			this.m_debugBrowserPopGen++;
			this.StartCoroutine(this.DebugBrowser_PopulateCardsAsync(cardContent, actorHolder, cam));
		});
	}
	private void InitCardPremiumFilter(Transform filterBarTransform, Transform rootTransform, GameObject actorHolder, Camera cam)
	{
		Vector2 anchoredPos = new Vector2(8f, 0f);
		GameObject pickerBtnObj = new GameObject("PremiumPickerBtn");
		pickerBtnObj.transform.SetParent(filterBarTransform, false);
		Image pickerBtnImg = pickerBtnObj.AddComponent<Image>();
		pickerBtnImg.color = new Color(0.18f, 0.18f, 0.28f, 1f);
		Button pickerBtn = pickerBtnObj.AddComponent<Button>();
		pickerBtn.targetGraphic = pickerBtnImg;
		ColorBlock pickerCB = pickerBtn.colors;
		pickerCB.highlightedColor = new Color(0.3f, 0.3f, 0.5f, 1f);
		pickerCB.pressedColor = new Color(0.1f, 0.1f, 0.2f, 1f);
		pickerBtn.colors = pickerCB;
		RectTransform pickerBtnRt = pickerBtnObj.GetComponent<RectTransform>();
		pickerBtnRt.anchorMin = new Vector2(0f, 0f);
		pickerBtnRt.anchorMax = new Vector2(0f, 1f);
		pickerBtnRt.pivot = new Vector2(0f, 0.5f);
		pickerBtnRt.anchoredPosition = anchoredPos;
		pickerBtnRt.sizeDelta = new Vector2(198f, -8f);

		GameObject pickerLabelObj = new GameObject("Label");
		pickerLabelObj.transform.SetParent(pickerBtnObj.transform, false);
		Text pickerLabelText = pickerLabelObj.AddComponent<Text>();
		pickerLabelText.text = "品质: 普通";
		pickerLabelText.font = this.DebugUI_GetUIFont();
		pickerLabelText.fontSize = 18;
		pickerLabelText.color = Color.white;
		pickerLabelText.alignment = TextAnchor.MiddleLeft;
		RectTransform pickerLabelRt = pickerLabelObj.GetComponent<RectTransform>();
		pickerLabelRt.anchorMin = Vector2.zero; pickerLabelRt.anchorMax = Vector2.one;
		pickerLabelRt.offsetMin = new Vector2(10f, 2f); pickerLabelRt.offsetMax = new Vector2(-28f, -2f);
		AlphaTool.DebugUILabelMeta pickerLM = pickerLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
		pickerLM.Text = "品质: 普通"; pickerLM.FontSize = 18; pickerLM.Alignment = TextAnchor.MiddleLeft; pickerLM.RichText = false;

		GameObject pickerArrowObj = new GameObject("Arrow");
		pickerArrowObj.transform.SetParent(pickerBtnObj.transform, false);
		Text pickerArrowText = pickerArrowObj.AddComponent<Text>();
		pickerArrowText.text = "\u25bc";
		pickerArrowText.font = this.DebugUI_GetUIFont();
		pickerArrowText.fontSize = 14;
		pickerArrowText.color = new Color(0.8f, 0.8f, 0.8f, 1f);
		pickerArrowText.alignment = TextAnchor.MiddleCenter;
		RectTransform pickerArrowRt = pickerArrowObj.GetComponent<RectTransform>();
		pickerArrowRt.anchorMin = new Vector2(1f, 0f); pickerArrowRt.anchorMax = new Vector2(1f, 1f);
		pickerArrowRt.pivot = new Vector2(1f, 0.5f);
		pickerArrowRt.anchoredPosition = new Vector2(-4f, 0f);
		pickerArrowRt.sizeDelta = new Vector2(24f, 0f);
		{ AlphaTool.DebugUILabelMeta lm = pickerArrowObj.AddComponent<AlphaTool.DebugUILabelMeta>(); lm.Text = "\u25bc"; lm.FontSize = 14; lm.Alignment = TextAnchor.MiddleCenter; lm.RichText = false; }

		GameObject popup = new GameObject("PremiumPickerPopup");
		popup.transform.SetParent(rootTransform, false);
		Image popupMaskImg = popup.AddComponent<Image>();
		popupMaskImg.color = new Color(0f, 0f, 0f, 0.01f);
		Button popupMaskBtn = popup.AddComponent<Button>();
		popupMaskBtn.targetGraphic = popupMaskImg;
		ColorBlock mcb = popupMaskBtn.colors;
		mcb.normalColor = new Color(0f, 0f, 0f, 0.01f);
		mcb.highlightedColor = new Color(0f, 0f, 0f, 0.01f);
		mcb.pressedColor = new Color(0f, 0f, 0f, 0.01f);
		popupMaskBtn.colors = mcb;
		RectTransform popupRt = popup.GetComponent<RectTransform>();
		popupRt.anchorMin = Vector2.zero; popupRt.anchorMax = Vector2.one;
		popupRt.offsetMin = Vector2.zero; popupRt.offsetMax = Vector2.zero;
		popup.SetActive(false);

		GameObject popupPanel = new GameObject("PopupPanel");
		popupPanel.transform.SetParent(popup.transform, false);
		RectTransform popupPanelRt = popupPanel.AddComponent<RectTransform>();
		popupPanelRt.anchorMin = new Vector2(0f, 0f);
		popupPanelRt.anchorMax = new Vector2(0f, 1f);
		popupPanelRt.pivot = new Vector2(0f, 1f);
		popupPanelRt.anchoredPosition = new Vector2(anchoredPos.x, -100f);
		popupPanelRt.sizeDelta = new Vector2(198f, -100f);

		GameObject popupScroll = new GameObject("PopupScroll");
		popupScroll.transform.SetParent(popupPanel.transform, false);
		ScrollRect popupSR = popupScroll.AddComponent<ScrollRect>();
		RectTransform popupScrollRt = popupScroll.GetComponent<RectTransform>();
		popupScrollRt.anchorMin = Vector2.zero; popupScrollRt.anchorMax = Vector2.one;
		popupScrollRt.offsetMin = Vector2.zero; popupScrollRt.offsetMax = Vector2.zero;

		GameObject popupVP = new GameObject("Viewport");
		popupVP.transform.SetParent(popupScroll.transform, false);
		popupVP.AddComponent<RectMask2D>();
		RectTransform popupVPRt = popupVP.GetComponent<RectTransform>();
		popupVPRt.anchorMin = Vector2.zero; popupVPRt.anchorMax = Vector2.one;
		popupVPRt.offsetMin = Vector2.zero; popupVPRt.offsetMax = Vector2.zero;

		GameObject popupContentGO = new GameObject("Content");
		popupContentGO.transform.SetParent(popupVP.transform, false);
		RectTransform popupContentRt = popupContentGO.AddComponent<RectTransform>();
		popupContentRt.anchorMin = new Vector2(0f, 1f); popupContentRt.anchorMax = new Vector2(1f, 1f);
		popupContentRt.pivot = new Vector2(0.5f, 1f);
		popupContentRt.anchoredPosition = Vector2.zero;
		popupContentRt.sizeDelta = new Vector2(0f, 4 * 34f);

		popupSR.viewport = popupVPRt;
		popupSR.content = popupContentRt;
		popupSR.horizontal = false; popupSR.vertical = true;
		popupSR.movementType = ScrollRect.MovementType.Clamped;
		popupSR.scrollSensitivity = 20f;

		Transform popupContent = popupContentGO.transform;

		popupMaskBtn.onClick.AddListener(delegate { popup.SetActive(false); });
		pickerBtn.onClick.AddListener(delegate
		{
			bool opening = !popup.activeSelf;
			popup.SetActive(opening);
			popup.transform.SetAsLastSibling();
		});

		List<KeyValuePair<TAG_PREMIUM, string>> premiumItems = new List<KeyValuePair<TAG_PREMIUM, string>>
		{
			new KeyValuePair<TAG_PREMIUM, string>(TAG_PREMIUM.NORMAL, "普通"),
			new KeyValuePair<TAG_PREMIUM, string>(TAG_PREMIUM.GOLDEN, "金卡"),
			new KeyValuePair<TAG_PREMIUM, string>(TAG_PREMIUM.DIAMOND, "钻石"),
			new KeyValuePair<TAG_PREMIUM, string>(TAG_PREMIUM.SIGNATURE, "异画"),
		};
		Font popupFont = this.DebugUI_GetUIFont();
		for (int i = 0; i < premiumItems.Count; i++)
		{
			TAG_PREMIUM capturedPremium = premiumItems[i].Key;
			string capturedName = premiumItems[i].Value;
			float itemY = -(i * 34f);
			GameObject itemObj = new GameObject("PremiumItem_" + capturedName);
			itemObj.transform.SetParent(popupContent, false);
			Image itemImg = itemObj.AddComponent<Image>();
			itemImg.color = (i == 0) ? new Color(0.25f, 0.45f, 0.75f, 1f) : new Color(0.15f, 0.15f, 0.22f, 1f);
			Button itemBtn = itemObj.AddComponent<Button>();
			itemBtn.targetGraphic = itemImg;
			ColorBlock icb = itemBtn.colors;
			icb.highlightedColor = new Color(0.35f, 0.55f, 0.85f, 1f);
			icb.pressedColor = new Color(0.1f, 0.25f, 0.55f, 1f);
			itemBtn.colors = icb;
			RectTransform itemRt = itemObj.GetComponent<RectTransform>();
			itemRt.anchorMin = new Vector2(0f, 1f); itemRt.anchorMax = new Vector2(1f, 1f);
			itemRt.pivot = new Vector2(0.5f, 1f);
			itemRt.anchoredPosition = new Vector2(0f, itemY);
			itemRt.sizeDelta = new Vector2(0f, 34f);
			GameObject itemLabelObj = new GameObject("Label");
			itemLabelObj.transform.SetParent(itemObj.transform, false);
			Text itemLabelText = itemLabelObj.AddComponent<Text>();
			itemLabelText.text = capturedName;
			itemLabelText.font = popupFont;
			itemLabelText.fontSize = 17;
			itemLabelText.color = Color.white;
			itemLabelText.alignment = TextAnchor.MiddleLeft;
			RectTransform itemLabelRt = itemLabelObj.GetComponent<RectTransform>();
			itemLabelRt.anchorMin = Vector2.zero; itemLabelRt.anchorMax = Vector2.one;
			itemLabelRt.offsetMin = new Vector2(8f, 1f); itemLabelRt.offsetMax = new Vector2(-4f, -1f);
			AlphaTool.DebugUILabelMeta itemLM = itemLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
			itemLM.Text = capturedName; itemLM.FontSize = 17; itemLM.Alignment = TextAnchor.MiddleLeft; itemLM.RichText = false;
			Image capturedItemImg = itemImg;
			itemBtn.onClick.AddListener(delegate
			{
				this.m_debugBrowserPremium = capturedPremium;
				pickerLabelText.text = "品质: " + capturedName;
				pickerLM.Text = "品质: " + capturedName;
				foreach (Transform child in popupContent)
				{
					Image img = child.GetComponent<Image>();
					if (img != null) img.color = new Color(0.15f, 0.15f, 0.22f, 1f);
				}
				capturedItemImg.color = new Color(0.25f, 0.45f, 0.75f, 1f);
				popup.SetActive(false);
				if (!string.IsNullOrEmpty(this.m_debugBrowserSelectedCardId))
					this.StartCoroutine(this.ShowDebugScreenCardImpl(
						this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
			});
		}
	}
	private void InitCardStyleFilter(Transform filterBarTransform, Transform rootTransform, GameObject actorHolder, Camera cam)
	{
		Vector2 anchoredPos = new Vector2(214f, 0f);
		GameObject pickerBtnObj = new GameObject("StylePickerBtn");
		pickerBtnObj.transform.SetParent(filterBarTransform, false);
		Image pickerBtnImg = pickerBtnObj.AddComponent<Image>();
		pickerBtnImg.color = new Color(0.18f, 0.18f, 0.28f, 1f);
		Button pickerBtn = pickerBtnObj.AddComponent<Button>();
		pickerBtn.targetGraphic = pickerBtnImg;
		ColorBlock pickerCB = pickerBtn.colors;
		pickerCB.highlightedColor = new Color(0.3f, 0.3f, 0.5f, 1f);
		pickerCB.pressedColor = new Color(0.1f, 0.1f, 0.2f, 1f);
		pickerBtn.colors = pickerCB;
		RectTransform pickerBtnRt = pickerBtnObj.GetComponent<RectTransform>();
		pickerBtnRt.anchorMin = new Vector2(0f, 0f);
		pickerBtnRt.anchorMax = new Vector2(0f, 1f);
		pickerBtnRt.pivot = new Vector2(0f, 0.5f);
		pickerBtnRt.anchoredPosition = anchoredPos;
		pickerBtnRt.sizeDelta = new Vector2(198f, -8f);

		GameObject pickerLabelObj = new GameObject("Label");
		pickerLabelObj.transform.SetParent(pickerBtnObj.transform, false);
		Text pickerLabelText = pickerLabelObj.AddComponent<Text>();
		pickerLabelText.text = "样式: 普通";
		pickerLabelText.font = this.DebugUI_GetUIFont();
		pickerLabelText.fontSize = 18;
		pickerLabelText.color = Color.white;
		pickerLabelText.alignment = TextAnchor.MiddleLeft;
		RectTransform pickerLabelRt = pickerLabelObj.GetComponent<RectTransform>();
		pickerLabelRt.anchorMin = Vector2.zero; pickerLabelRt.anchorMax = Vector2.one;
		pickerLabelRt.offsetMin = new Vector2(10f, 2f); pickerLabelRt.offsetMax = new Vector2(-28f, -2f);
		AlphaTool.DebugUILabelMeta pickerLM = pickerLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
		pickerLM.Text = "样式: 普通"; pickerLM.FontSize = 18; pickerLM.Alignment = TextAnchor.MiddleLeft; pickerLM.RichText = false;

		GameObject pickerArrowObj = new GameObject("Arrow");
		pickerArrowObj.transform.SetParent(pickerBtnObj.transform, false);
		Text pickerArrowText = pickerArrowObj.AddComponent<Text>();
		pickerArrowText.text = "\u25bc";
		pickerArrowText.font = this.DebugUI_GetUIFont();
		pickerArrowText.fontSize = 14;
		pickerArrowText.color = new Color(0.8f, 0.8f, 0.8f, 1f);
		pickerArrowText.alignment = TextAnchor.MiddleCenter;
		RectTransform pickerArrowRt = pickerArrowObj.GetComponent<RectTransform>();
		pickerArrowRt.anchorMin = new Vector2(1f, 0f); pickerArrowRt.anchorMax = new Vector2(1f, 1f);
		pickerArrowRt.pivot = new Vector2(1f, 0.5f);
		pickerArrowRt.anchoredPosition = new Vector2(-4f, 0f);
		pickerArrowRt.sizeDelta = new Vector2(24f, 0f);
		{ AlphaTool.DebugUILabelMeta lm = pickerArrowObj.AddComponent<AlphaTool.DebugUILabelMeta>(); lm.Text = "\u25bc"; lm.FontSize = 14; lm.Alignment = TextAnchor.MiddleCenter; lm.RichText = false; }

		GameObject popup = new GameObject("StylePickerPopup");
		popup.transform.SetParent(rootTransform, false);
		Image popupMaskImg = popup.AddComponent<Image>();
		popupMaskImg.color = new Color(0f, 0f, 0f, 0.01f);
		Button popupMaskBtn = popup.AddComponent<Button>();
		popupMaskBtn.targetGraphic = popupMaskImg;
		ColorBlock mcb = popupMaskBtn.colors;
		mcb.normalColor = new Color(0f, 0f, 0f, 0.01f);
		mcb.highlightedColor = new Color(0f, 0f, 0f, 0.01f);
		mcb.pressedColor = new Color(0f, 0f, 0f, 0.01f);
		popupMaskBtn.colors = mcb;
		RectTransform popupRt = popup.GetComponent<RectTransform>();
		popupRt.anchorMin = Vector2.zero; popupRt.anchorMax = Vector2.one;
		popupRt.offsetMin = Vector2.zero; popupRt.offsetMax = Vector2.zero;
		popup.SetActive(false);

		GameObject popupPanel = new GameObject("PopupPanel");
		popupPanel.transform.SetParent(popup.transform, false);
		RectTransform popupPanelRt = popupPanel.AddComponent<RectTransform>();
		popupPanelRt.anchorMin = new Vector2(0f, 0f);
		popupPanelRt.anchorMax = new Vector2(0f, 1f);
		popupPanelRt.pivot = new Vector2(0f, 1f);
		popupPanelRt.anchoredPosition = new Vector2(anchoredPos.x, -100f);
		popupPanelRt.sizeDelta = new Vector2(198f, -100f);

		GameObject popupScroll = new GameObject("PopupScroll");
		popupScroll.transform.SetParent(popupPanel.transform, false);
		ScrollRect popupSR = popupScroll.AddComponent<ScrollRect>();
		RectTransform popupScrollRt = popupScroll.GetComponent<RectTransform>();
		popupScrollRt.anchorMin = Vector2.zero; popupScrollRt.anchorMax = Vector2.one;
		popupScrollRt.offsetMin = Vector2.zero; popupScrollRt.offsetMax = Vector2.zero;

		GameObject popupVP = new GameObject("Viewport");
		popupVP.transform.SetParent(popupScroll.transform, false);
		popupVP.AddComponent<RectMask2D>();
		RectTransform popupVPRt = popupVP.GetComponent<RectTransform>();
		popupVPRt.anchorMin = Vector2.zero; popupVPRt.anchorMax = Vector2.one;
		popupVPRt.offsetMin = Vector2.zero; popupVPRt.offsetMax = Vector2.zero;

		GameObject popupContentGO = new GameObject("Content");
		popupContentGO.transform.SetParent(popupVP.transform, false);
		RectTransform popupContentRt = popupContentGO.AddComponent<RectTransform>();
		popupContentRt.anchorMin = new Vector2(0f, 1f); popupContentRt.anchorMax = new Vector2(1f, 1f);
		popupContentRt.pivot = new Vector2(0.5f, 1f);
		popupContentRt.anchoredPosition = Vector2.zero;
		popupContentRt.sizeDelta = new Vector2(0f, 3 * 34f);

		popupSR.viewport = popupVPRt;
		popupSR.content = popupContentRt;
		popupSR.horizontal = false; popupSR.vertical = true;
		popupSR.movementType = ScrollRect.MovementType.Clamped;
		popupSR.scrollSensitivity = 20f;

		Transform popupContent = popupContentGO.transform;

		popupMaskBtn.onClick.AddListener(delegate { popup.SetActive(false); });
		pickerBtn.onClick.AddListener(delegate
		{
			bool opening = !popup.activeSelf;
			popup.SetActive(opening);
			popup.transform.SetAsLastSibling();
		});

		List<KeyValuePair<int, string>> styleItems = new List<KeyValuePair<int, string>>
		{
			new KeyValuePair<int, string>(0, "普通"),
			new KeyValuePair<int, string>(1, "战棋"),
			new KeyValuePair<int, string>(2, "英雄"),
		};
		Font popupFont = this.DebugUI_GetUIFont();
		for (int i = 0; i < styleItems.Count; i++)
		{
			int capturedStyle = styleItems[i].Key;
			string capturedName = styleItems[i].Value;
			float itemY = -(i * 34f);
			GameObject itemObj = new GameObject("StyleItem_" + capturedName);
			itemObj.transform.SetParent(popupContent, false);
			Image itemImg = itemObj.AddComponent<Image>();
			itemImg.color = (i == 0) ? new Color(0.25f, 0.45f, 0.75f, 1f) : new Color(0.15f, 0.15f, 0.22f, 1f);
			Button itemBtn = itemObj.AddComponent<Button>();
			itemBtn.targetGraphic = itemImg;
			ColorBlock icb = itemBtn.colors;
			icb.highlightedColor = new Color(0.35f, 0.55f, 0.85f, 1f);
			icb.pressedColor = new Color(0.1f, 0.25f, 0.55f, 1f);
			itemBtn.colors = icb;
			RectTransform itemRt = itemObj.GetComponent<RectTransform>();
			itemRt.anchorMin = new Vector2(0f, 1f); itemRt.anchorMax = new Vector2(1f, 1f);
			itemRt.pivot = new Vector2(0.5f, 1f);
			itemRt.anchoredPosition = new Vector2(0f, itemY);
			itemRt.sizeDelta = new Vector2(0f, 34f);
			GameObject itemLabelObj = new GameObject("Label");
			itemLabelObj.transform.SetParent(itemObj.transform, false);
			Text itemLabelText = itemLabelObj.AddComponent<Text>();
			itemLabelText.text = capturedName;
			itemLabelText.font = popupFont;
			itemLabelText.fontSize = 17;
			itemLabelText.color = Color.white;
			itemLabelText.alignment = TextAnchor.MiddleLeft;
			RectTransform itemLabelRt = itemLabelObj.GetComponent<RectTransform>();
			itemLabelRt.anchorMin = Vector2.zero; itemLabelRt.anchorMax = Vector2.one;
			itemLabelRt.offsetMin = new Vector2(8f, 1f); itemLabelRt.offsetMax = new Vector2(-4f, -1f);
			AlphaTool.DebugUILabelMeta itemLM = itemLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
			itemLM.Text = capturedName; itemLM.FontSize = 17; itemLM.Alignment = TextAnchor.MiddleLeft; itemLM.RichText = false;
			Image capturedItemImg = itemImg;
			itemBtn.onClick.AddListener(delegate
			{
				this.m_debugBrowserCardStyle = capturedStyle;
				pickerLabelText.text = "样式: " + capturedName;
				pickerLM.Text = "样式: " + capturedName;
				foreach (Transform child in popupContent)
				{
					Image img = child.GetComponent<Image>();
					if (img != null) img.color = new Color(0.15f, 0.15f, 0.22f, 1f);
				}
				capturedItemImg.color = new Color(0.25f, 0.45f, 0.75f, 1f);
				popup.SetActive(false);
				if (!string.IsNullOrEmpty(this.m_debugBrowserSelectedCardId))
					this.StartCoroutine(this.ShowDebugScreenCardImpl(
						this.m_debugBrowserSelectedCardId, actorHolder, cam, this.m_debugBrowserPremium));
			});
		}
	}
	private void InitCardSearch(Transform filterBarTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		GameObject searchBox = new GameObject("CardSearchBox");
		searchBox.transform.SetParent(filterBarTransform, false);
		searchBox.AddComponent<Image>().color = new Color(0.14f, 0.14f, 0.14f, 1f);
		RectTransform searchRt = searchBox.GetComponent<RectTransform>();
		searchRt.anchorMin = new Vector2(1f, 0f);
		searchRt.anchorMax = new Vector2(1f, 1f);
		searchRt.pivot = new Vector2(1f, 0.5f);
		searchRt.anchoredPosition = new Vector2(-8f, 0f);
		searchRt.sizeDelta = new Vector2(220f, -8f);

		GameObject phObj = new GameObject("Placeholder");
		phObj.transform.SetParent(searchBox.transform, false);
		Text phText = phObj.AddComponent<Text>();
		phText.text = "搜索卡牌名称或ID...";
		phText.font = this.DebugUI_GetUIFont();
		phText.fontSize = 18;
		phText.color = new Color(0.5f, 0.5f, 0.5f, 1f);
		phText.alignment = TextAnchor.MiddleLeft;
		RectTransform phRt = phObj.GetComponent<RectTransform>();
		phRt.anchorMin = Vector2.zero; phRt.anchorMax = Vector2.one;
		phRt.offsetMin = new Vector2(8f, 2f); phRt.offsetMax = new Vector2(-4f, -2f);

		GameObject inputTextObj = new GameObject("Text");
		inputTextObj.transform.SetParent(searchBox.transform, false);
		Text inputTextComp = inputTextObj.AddComponent<Text>();
		inputTextComp.font = this.DebugUI_GetUIFont();
		inputTextComp.fontSize = 18;
		inputTextComp.color = Color.white;
		inputTextComp.alignment = TextAnchor.MiddleLeft;
		inputTextComp.supportRichText = false;
		RectTransform inputTextRt = inputTextObj.GetComponent<RectTransform>();
		inputTextRt.anchorMin = Vector2.zero; inputTextRt.anchorMax = Vector2.one;
		inputTextRt.offsetMin = new Vector2(8f, 2f); inputTextRt.offsetMax = new Vector2(-4f, -2f);

		InputField searchInput = searchBox.AddComponent<InputField>();
		searchInput.textComponent = inputTextComp;
		searchInput.placeholder = phText;

		searchInput.onValueChanged.AddListener(delegate(string val)
		{
			this.m_debugBrowserCurrentFilter = val;
			this.m_debugBrowserPopGen++;
			this.StartCoroutine(this.DebugBrowser_PopulateCardsAsync(
				cardContent, actorHolder, cam));
		});
	}
	private void InitCardSetFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		// 构建扩展包列表
		List<CardSetDbfRecord> records = GameDbf.CardSet.GetRecords();
		records.Sort((CardSetDbfRecord a, CardSetDbfRecord b) => b.ID.CompareTo(a.ID));

		List<KeyValuePair<int, string>> setItems = new List<KeyValuePair<int, string>>();
		setItems.Add(new KeyValuePair<int, string>(0, "全部"));
		foreach (CardSetDbfRecord rec in records)
		{
			int id = rec.ID;
			string setName = GameStrings.GetCardSetName((TAG_CARD_SET)id);
			if (string.IsNullOrEmpty(setName)) setName = id.ToString();
			this.m_filterSetCounts.TryGetValue(id, out int cnt);
			if (cnt > 0)
				setItems.Add(new KeyValuePair<int, string>(id, setName + "-" + cnt + "-" + id.ToString()));
		}

		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "扩展包: 全部",
			0, "SetPickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, setItems.Count * 34f);

		this.PopulatePickerItems(setItems, "SetItem_", popupContent, pickerLabelText, pickerLM, popup, cardContent, actorHolder, cam,
			id => this.m_debugBrowserCurrentSetId = id);
	}
	private GameObject CreatePickerDropdown(
		Transform filterBarTransform, Transform rootTransform,
		string defaultLabel, int pickerIndex, string popupName,
		Transform cardContent,
		out Text pickerLabelText, out AlphaTool.DebugUILabelMeta pickerLM, out Transform popupContent)
	{
		Vector2 anchoredPos = new Vector2(8f + pickerIndex * 206f, 0f);
		GameObject pickerBtnObj = new GameObject("SetPickerBtn");
		pickerBtnObj.transform.SetParent(filterBarTransform, false);
		Image pickerBtnImg = pickerBtnObj.AddComponent<Image>();
		pickerBtnImg.color = new Color(0.18f, 0.18f, 0.28f, 1f);
		Button pickerBtn = pickerBtnObj.AddComponent<Button>();
		pickerBtn.targetGraphic = pickerBtnImg;
		ColorBlock pickerCB = pickerBtn.colors;
		pickerCB.highlightedColor = new Color(0.3f, 0.3f, 0.5f, 1f);
		pickerCB.pressedColor = new Color(0.1f, 0.1f, 0.2f, 1f);
		pickerBtn.colors = pickerCB;
		RectTransform pickerBtnRt = pickerBtnObj.GetComponent<RectTransform>();
		pickerBtnRt.anchorMin = new Vector2(0f, 0f);
		pickerBtnRt.anchorMax = new Vector2(0f, 1f);
		pickerBtnRt.pivot = new Vector2(0f, 0.5f);
		pickerBtnRt.anchoredPosition = anchoredPos;
		pickerBtnRt.sizeDelta = new Vector2(198f, -8f);

		GameObject pickerLabelObj = new GameObject("Label");
		pickerLabelObj.transform.SetParent(pickerBtnObj.transform, false);
		pickerLabelText = pickerLabelObj.AddComponent<Text>();
		pickerLabelText.text = defaultLabel;
		pickerLabelText.font = this.DebugUI_GetUIFont();
		pickerLabelText.fontSize = 18;
		pickerLabelText.color = Color.white;
		pickerLabelText.alignment = TextAnchor.MiddleLeft;
		RectTransform pickerLabelRt = pickerLabelObj.GetComponent<RectTransform>();
		pickerLabelRt.anchorMin = Vector2.zero; pickerLabelRt.anchorMax = Vector2.one;
		pickerLabelRt.offsetMin = new Vector2(10f, 2f); pickerLabelRt.offsetMax = new Vector2(-28f, -2f);
		pickerLM = pickerLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
		pickerLM.Text = defaultLabel; pickerLM.FontSize = 18; pickerLM.Alignment = TextAnchor.MiddleLeft; pickerLM.RichText = false;

		GameObject pickerArrowObj = new GameObject("Arrow");
		pickerArrowObj.transform.SetParent(pickerBtnObj.transform, false);
		Text pickerArrowText = pickerArrowObj.AddComponent<Text>();
		pickerArrowText.text = "▼";
		pickerArrowText.font = this.DebugUI_GetUIFont();
		pickerArrowText.fontSize = 14;
		pickerArrowText.color = new Color(0.8f, 0.8f, 0.8f, 1f);
		pickerArrowText.alignment = TextAnchor.MiddleCenter;
		RectTransform pickerArrowRt = pickerArrowObj.GetComponent<RectTransform>();
		pickerArrowRt.anchorMin = new Vector2(1f, 0f); pickerArrowRt.anchorMax = new Vector2(1f, 1f);
		pickerArrowRt.pivot = new Vector2(1f, 0.5f);
		pickerArrowRt.anchoredPosition = new Vector2(-4f, 0f);
		pickerArrowRt.sizeDelta = new Vector2(24f, 0f);
		{ AlphaTool.DebugUILabelMeta lm = pickerArrowObj.AddComponent<AlphaTool.DebugUILabelMeta>(); lm.Text = "▼"; lm.FontSize = 14; lm.Alignment = TextAnchor.MiddleCenter; lm.RichText = false; }

		GameObject popup = new GameObject(popupName);
		popup.transform.SetParent(rootTransform, false);
		Image popupMaskImg = popup.AddComponent<Image>();
		popupMaskImg.color = new Color(0f, 0f, 0f, 0.01f);
		Button popupMaskBtn = popup.AddComponent<Button>();
		popupMaskBtn.targetGraphic = popupMaskImg;
		ColorBlock mcb = popupMaskBtn.colors;
		mcb.normalColor = new Color(0f, 0f, 0f, 0.01f);
		mcb.highlightedColor = new Color(0f, 0f, 0f, 0.01f);
		mcb.pressedColor = new Color(0f, 0f, 0f, 0.01f);
		popupMaskBtn.colors = mcb;
		RectTransform popupRt = popup.GetComponent<RectTransform>();
		popupRt.anchorMin = Vector2.zero; popupRt.anchorMax = Vector2.one;
		popupRt.offsetMin = Vector2.zero; popupRt.offsetMax = Vector2.zero;
		popup.SetActive(false);

		GameObject popupPanel = new GameObject("PopupPanel");
		popupPanel.transform.SetParent(popup.transform, false);
		RectTransform popupPanelRt = popupPanel.AddComponent<RectTransform>();
		popupPanelRt.anchorMin = new Vector2(0f, 0f);
		popupPanelRt.anchorMax = new Vector2(0f, 1f);
		popupPanelRt.pivot = new Vector2(0f, 1f);
		popupPanelRt.anchoredPosition = new Vector2(anchoredPos.x, -50f);
		popupPanelRt.sizeDelta = new Vector2(198f, -50f);

		GameObject popupScroll = new GameObject("PopupScroll");
		popupScroll.transform.SetParent(popupPanel.transform, false);
		ScrollRect popupSR = popupScroll.AddComponent<ScrollRect>();
		RectTransform popupScrollRt = popupScroll.GetComponent<RectTransform>();
		popupScrollRt.anchorMin = Vector2.zero; popupScrollRt.anchorMax = Vector2.one;
		popupScrollRt.offsetMin = Vector2.zero; popupScrollRt.offsetMax = Vector2.zero;

		GameObject popupVP = new GameObject("Viewport");
		popupVP.transform.SetParent(popupScroll.transform, false);
		popupVP.AddComponent<RectMask2D>();
		RectTransform popupVPRt = popupVP.GetComponent<RectTransform>();
		popupVPRt.anchorMin = Vector2.zero; popupVPRt.anchorMax = Vector2.one;
		popupVPRt.offsetMin = Vector2.zero; popupVPRt.offsetMax = Vector2.zero;

		GameObject popupContentGO = new GameObject("Content");
		popupContentGO.transform.SetParent(popupVP.transform, false);
		RectTransform popupContentRt = popupContentGO.AddComponent<RectTransform>();
		popupContentRt.anchorMin = new Vector2(0f, 1f); popupContentRt.anchorMax = new Vector2(1f, 1f);
		popupContentRt.pivot = new Vector2(0.5f, 1f);
		popupContentRt.anchoredPosition = Vector2.zero;
		popupContentRt.sizeDelta = Vector2.zero;

		popupSR.viewport = popupVPRt;
		popupSR.content = popupContentRt;
		popupSR.horizontal = false; popupSR.vertical = true;
		popupSR.movementType = ScrollRect.MovementType.Clamped;
		popupSR.scrollSensitivity = 20f;

		popupContent = popupContentGO.transform;

		popupMaskBtn.onClick.AddListener(delegate { popup.SetActive(false); });
		pickerBtn.onClick.AddListener(delegate
		{
			bool opening = !popup.activeSelf;
			popup.SetActive(opening);
			popup.transform.SetAsLastSibling();
			if (opening)
			{
				this.m_debugBrowserPopGen++;
			}
		});

		return popup;
	}
	private void InitCardTypeFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		List<KeyValuePair<int, string>> typeItems = new List<KeyValuePair<int, string>>();
		typeItems.Add(new KeyValuePair<int, string>(0, "全部"));
		foreach (TAG_CARDTYPE t in (TAG_CARDTYPE[])System.Enum.GetValues(typeof(TAG_CARDTYPE)))
		{
			if (t == TAG_CARDTYPE.INVALID || t == TAG_CARDTYPE.ENCHANTMENT) continue;
			this.m_filterTypeCounts.TryGetValue((int)t, out int cnt);
			if (cnt == 0) continue;
			string typeName;
			typeName = GameStrings.GetCardTypeName(t);
		
			typeItems.Add(new KeyValuePair<int, string>((int)t, typeName));
		}

		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "类型: 全部",
			1, "TypePickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, typeItems.Count * 34f);

		this.PopulatePickerItems(typeItems, "TypeItem_", popupContent, pickerLabelText, pickerLM, popup, cardContent, actorHolder, cam,
			id => this.m_debugBrowserCurrentCardType = id);
	}
	private void InitCardClassFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		List<KeyValuePair<int, string>> items = new List<KeyValuePair<int, string>>();
		items.Add(new KeyValuePair<int, string>(0, "全部"));
		foreach (TAG_CLASS t in (TAG_CLASS[])System.Enum.GetValues(typeof(TAG_CLASS)))
		{
			if (t == TAG_CLASS.INVALID) continue;
			this.m_filterClassCounts.TryGetValue((int)t, out int cnt);
			if (cnt == 0) continue;
			string name = GameStrings.GetClassName(t);
			if (string.IsNullOrEmpty(name)) name = t.ToString();
			items.Add(new KeyValuePair<int, string>((int)t, name));
		}
		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "职业: 全部",
			2, "ClassPickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, items.Count * 34f);
		this.PopulatePickerItems(items, "ClassItem_", popupContent, pickerLabelText, pickerLM, popup, cardContent, actorHolder, cam,
			id => this.m_debugBrowserCurrentClass = id);
	}
	private void InitCardRarityFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		List<KeyValuePair<int, string>> items = new List<KeyValuePair<int, string>>();
		items.Add(new KeyValuePair<int, string>(0, "全部"));
		foreach (TAG_RARITY t in (TAG_RARITY[])System.Enum.GetValues(typeof(TAG_RARITY)))
		{
			if (t == TAG_RARITY.INVALID) continue;
			this.m_filterRarityCounts.TryGetValue((int)t, out int cnt);
			if (cnt == 0) continue;
			string name = GameStrings.GetRarityText(t);
			if (string.IsNullOrEmpty(name)) name = t.ToString();
			items.Add(new KeyValuePair<int, string>((int)t, name));
		}
		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "稀有度: 全部",
			3, "RarityPickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, items.Count * 34f);
		this.PopulatePickerItems(items, "RarityItem_", popupContent, pickerLabelText, pickerLM, popup, cardContent, actorHolder, cam,
			id => this.m_debugBrowserCurrentRarity = id);
	}
	private void InitCardRaceFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		List<KeyValuePair<int, string>> items = new List<KeyValuePair<int, string>>();
		items.Add(new KeyValuePair<int, string>(0, "全部"));
		foreach (TAG_RACE t in (TAG_RACE[])System.Enum.GetValues(typeof(TAG_RACE)))
		{
			if (t == TAG_RACE.INVALID || t == TAG_RACE.BLANK || t == TAG_RACE.ALL) continue;
			this.m_filterRaceCounts.TryGetValue((int)t, out int cnt);
			if (cnt == 0) continue;
			string name = GameStrings.GetRaceName(t);
			if (string.IsNullOrEmpty(name)) name = t.ToString();
			items.Add(new KeyValuePair<int, string>((int)t, name));
		}
		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "种族: 全部",
			4, "RacePickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, items.Count * 34f);
		this.PopulatePickerItems(items, "RaceItem_", popupContent, pickerLabelText, pickerLM, popup, cardContent, actorHolder, cam,
			id => this.m_debugBrowserCurrentRace = id);
	}
	private void InitCardSpellSchoolFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		List<KeyValuePair<int, string>> items = new List<KeyValuePair<int, string>>();
		items.Add(new KeyValuePair<int, string>(0, "全部"));
		foreach (TAG_SPELL_SCHOOL t in (TAG_SPELL_SCHOOL[])System.Enum.GetValues(typeof(TAG_SPELL_SCHOOL)))
		{
			if (t == TAG_SPELL_SCHOOL.NONE) continue;
						this.m_filterSpellSchoolCounts.TryGetValue((int)t, out int cnt);
			if (cnt == 0) continue;
			string name = GameStrings.GetSpellSchoolName(t);
			if (string.IsNullOrEmpty(name)) name = t.ToString();
			items.Add(new KeyValuePair<int, string>((int)t, name));
		}
		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "法术派系: 全部",
			5, "SpellSchoolPickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, items.Count * 34f);
		this.PopulatePickerItems(items, "SpellSchoolItem_", popupContent, pickerLabelText, pickerLM, popup, cardContent, actorHolder, cam,
			id => this.m_debugBrowserCurrentSpellSchool = id);
	}
	private void InitCardCollectibleFilter(Transform filterBarTransform, Transform rootTransform, Transform cardContent, GameObject actorHolder, Camera cam)
	{
		List<KeyValuePair<int, string>> items = new List<KeyValuePair<int, string>>
		{
			new KeyValuePair<int, string>(-1, "全部"),
			new KeyValuePair<int, string>(1, "可收藏"),
			new KeyValuePair<int, string>(0, "不可收藏"),
		};
		Text pickerLabelText; AlphaTool.DebugUILabelMeta pickerLM; Transform popupContent;
		GameObject popup = this.CreatePickerDropdown(filterBarTransform, rootTransform, "收藏: 全部",
			6, "CollectiblePickerPopup", cardContent,
			out pickerLabelText, out pickerLM, out popupContent);
		popupContent.GetComponent<RectTransform>().sizeDelta = new Vector2(0f, items.Count * 34f);

		Font popupFont = this.DebugUI_GetUIFont();
		for (int i = 0; i < items.Count; i++)
		{
			int capturedId = items[i].Key;
			string capturedName = items[i].Value;
			float itemY = -(i * 34f);

			GameObject itemObj = new GameObject("CollectibleItem_" + capturedName);
			itemObj.transform.SetParent(popupContent, false);
			Image itemImg = itemObj.AddComponent<Image>();
			itemImg.color = (capturedId == -1) ? new Color(0.25f, 0.45f, 0.75f, 1f) : new Color(0.15f, 0.15f, 0.22f, 1f);
			Button itemBtn = itemObj.AddComponent<Button>();
			itemBtn.targetGraphic = itemImg;
			ColorBlock icb = itemBtn.colors;
			icb.highlightedColor = new Color(0.35f, 0.55f, 0.85f, 1f);
			icb.pressedColor = new Color(0.1f, 0.25f, 0.55f, 1f);
			itemBtn.colors = icb;
			RectTransform itemRt = itemObj.GetComponent<RectTransform>();
			itemRt.anchorMin = new Vector2(0f, 1f); itemRt.anchorMax = new Vector2(1f, 1f);
			itemRt.pivot = new Vector2(0.5f, 1f);
			itemRt.anchoredPosition = new Vector2(0f, itemY);
			itemRt.sizeDelta = new Vector2(0f, 34f);

			GameObject itemLabelObj = new GameObject("Label");
			itemLabelObj.transform.SetParent(itemObj.transform, false);
			Text itemLabelText = itemLabelObj.AddComponent<Text>();
			itemLabelText.text = capturedName;
			itemLabelText.font = popupFont;
			itemLabelText.fontSize = 17;
			itemLabelText.color = Color.white;
			itemLabelText.alignment = TextAnchor.MiddleLeft;
			RectTransform itemLabelRt = itemLabelObj.GetComponent<RectTransform>();
			itemLabelRt.anchorMin = Vector2.zero; itemLabelRt.anchorMax = Vector2.one;
			itemLabelRt.offsetMin = new Vector2(8f, 1f); itemLabelRt.offsetMax = new Vector2(-4f, -1f);
			AlphaTool.DebugUILabelMeta itemLM = itemLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
			itemLM.Text = capturedName; itemLM.FontSize = 17; itemLM.Alignment = TextAnchor.MiddleLeft; itemLM.RichText = false;

			Image capturedItemImg = itemImg;
			itemBtn.onClick.AddListener(delegate
			{
				this.m_debugBrowserCurrentCollectible = capturedId;
				pickerLabelText.text = capturedName;
				pickerLM.Text = capturedName;
				foreach (Transform child in popupContent)
				{
					Image img = child.GetComponent<Image>();
					if (img != null) img.color = new Color(0.15f, 0.15f, 0.22f, 1f);
				}
				capturedItemImg.color = new Color(0.25f, 0.45f, 0.75f, 1f);
				popup.SetActive(false);
				this.m_debugBrowserPopGen++;
				this.StartCoroutine(this.DebugBrowser_PopulateCardsAsync(
					cardContent, actorHolder, cam));
			});
		}
	}
	private void PopulatePickerItems(
		List<KeyValuePair<int, string>> items,
		string itemNamePrefix,
		Transform popupContent,
		Text pickerLabelText,
		AlphaTool.DebugUILabelMeta pickerLM,
		GameObject popup,
		Transform cardContent,
		GameObject actorHolder,
		Camera cam,
		System.Action<int> onSelect)
	{
		Font popupFont = this.DebugUI_GetUIFont();
		for (int i = 0; i < items.Count; i++)
		{
			int capturedId = items[i].Key;
			string capturedName = items[i].Value;
			float itemY = -(i * 34f);

			GameObject itemObj = new GameObject(itemNamePrefix + capturedName);
			itemObj.transform.SetParent(popupContent, false);
			Image itemImg = itemObj.AddComponent<Image>();
			itemImg.color = (capturedId == 0) ? new Color(0.25f, 0.45f, 0.75f, 1f) : new Color(0.15f, 0.15f, 0.22f, 1f);
			Button itemBtn = itemObj.AddComponent<Button>();
			itemBtn.targetGraphic = itemImg;
			ColorBlock icb = itemBtn.colors;
			icb.highlightedColor = new Color(0.35f, 0.55f, 0.85f, 1f);
			icb.pressedColor = new Color(0.1f, 0.25f, 0.55f, 1f);
			itemBtn.colors = icb;
			RectTransform itemRt = itemObj.GetComponent<RectTransform>();
			itemRt.anchorMin = new Vector2(0f, 1f); itemRt.anchorMax = new Vector2(1f, 1f);
			itemRt.pivot = new Vector2(0.5f, 1f);
			itemRt.anchoredPosition = new Vector2(0f, itemY);
			itemRt.sizeDelta = new Vector2(0f, 34f);

			GameObject itemLabelObj = new GameObject("Label");
			itemLabelObj.transform.SetParent(itemObj.transform, false);
			Text itemLabelText = itemLabelObj.AddComponent<Text>();
			itemLabelText.text = capturedName;
			itemLabelText.font = popupFont;
			itemLabelText.fontSize = 17;
			itemLabelText.color = Color.white;
			itemLabelText.alignment = TextAnchor.MiddleLeft;
			RectTransform itemLabelRt = itemLabelObj.GetComponent<RectTransform>();
			itemLabelRt.anchorMin = Vector2.zero; itemLabelRt.anchorMax = Vector2.one;
			itemLabelRt.offsetMin = new Vector2(8f, 1f); itemLabelRt.offsetMax = new Vector2(-4f, -1f);
			AlphaTool.DebugUILabelMeta itemLM = itemLabelObj.AddComponent<AlphaTool.DebugUILabelMeta>();
			itemLM.Text = capturedName; itemLM.FontSize = 17; itemLM.Alignment = TextAnchor.MiddleLeft; itemLM.RichText = false;

			Image capturedItemImg = itemImg;
			itemBtn.onClick.AddListener(delegate
			{
				onSelect(capturedId);
				pickerLabelText.text = capturedName;
				pickerLM.Text = capturedName;
				foreach (Transform child in popupContent)
				{
					Image img = child.GetComponent<Image>();
					if (img != null) img.color = new Color(0.15f, 0.15f, 0.22f, 1f);
				}
				capturedItemImg.color = new Color(0.25f, 0.45f, 0.75f, 1f);
				popup.SetActive(false);
				this.m_debugBrowserPopGen++;
				this.StartCoroutine(this.DebugBrowser_PopulateCardsAsync(
					cardContent, actorHolder, cam));
			});
		}
	}
}
