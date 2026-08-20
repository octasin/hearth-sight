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
	private void ShowPersistentToolbar()
	{
		if (this.m_toolbarRoot != null)
		{
			return;
		}
		this.m_toolbarRoot = new GameObject("AlphaToolToolbar");
		this.m_toolbarRoot.AddComponent<HSDontDestroyOnLoad>();
		Canvas canvas = this.m_toolbarRoot.AddComponent<Canvas>();
		canvas.renderMode = RenderMode.ScreenSpaceOverlay;
		canvas.sortingOrder = 10000;
		CanvasScaler canvasScaler = this.m_toolbarRoot.AddComponent<CanvasScaler>();
		canvasScaler.uiScaleMode = CanvasScaler.ScaleMode.ScaleWithScreenSize;
		canvasScaler.referenceResolution = new Vector2(1920f, 1080f);
		canvasScaler.screenMatchMode = CanvasScaler.ScreenMatchMode.MatchWidthOrHeight;
		canvasScaler.matchWidthOrHeight = 0.5f;
		this.m_toolbarRoot.AddComponent<GraphicRaycaster>();
		this.m_contentRoot = new GameObject("AlphaToolContent");
		this.m_contentRoot.transform.SetParent(this.m_toolbarRoot.transform, false);
		RectTransform contentRt = this.m_contentRoot.AddComponent<RectTransform>();
		contentRt.anchorMin = new Vector2(0f, 0f);
		contentRt.anchorMax = new Vector2(1f, 1f);
		contentRt.offsetMin = new Vector2(0f, 0f);
		contentRt.offsetMax = new Vector2(-150f, 0f);
		this.AddToolbarButton("卡牌浏览", 0, delegate { this.ShowDebugScreen(); });
		this.AddToolbarButton("导入JSON", 1, delegate { this.StartCoroutine(this.ImportJsonSelectAndRun()); });
	}

	private void Update()
	{
		if (this.m_batchUpdateBtn != null)
		{
			this.m_batchUpdateBtn.gameObject.SetActive(this.m_isConfigReady);
		}
		
		// 动态调整导出按钮位置，使可见按钮铺满整行
		if (this.m_exportButtons != null && this.m_exportButtons.Count > 0)
		{
			int visibleCount = 0;
			for (int i = 0; i < this.m_exportButtons.Count; i++)
			{
				if (this.m_exportButtons[i] != null && this.m_exportButtons[i].activeSelf)
				{
					visibleCount++;
				}
			}

			if (visibleCount > 0)
			{
				float btnW = 160f;
				float spacing = 6f;
				int visibleIndex = 0;
				for (int i = 0; i < this.m_exportButtons.Count; i++)
				{
					if (this.m_exportButtons[i] != null && this.m_exportButtons[i].activeSelf)
					{
						RectTransform btnRt = (this.m_exportButtonRects != null && i < this.m_exportButtonRects.Count)
							? this.m_exportButtonRects[i]
							: this.m_exportButtons[i].GetComponent<RectTransform>();
						if (btnRt != null)
						{
							float btnX = -(8f + (visibleCount - 1 - visibleIndex) * (btnW + spacing));
							btnRt.anchoredPosition = new Vector2(btnX, 0f);
						}
						visibleIndex++;
					}
				}
			}
		}
	}
	private Button AddToolbarButton(string label, int index, UnityEngine.Events.UnityAction onClick)
	{
		const float btnHeight = 44f;
		const float btnWidth = 120f;
		const float margin = 10f;
		const float gap = 6f;
		GameObject btnObj = new GameObject("AlphaToolBtn_" + label);
		btnObj.transform.SetParent(this.m_toolbarRoot.transform, false);
		Image image = btnObj.AddComponent<Image>();
		image.color = new Color(0.2f, 0.4f, 0.8f, 0.85f);
		Button button = btnObj.AddComponent<Button>();
		button.targetGraphic = image;
		ColorBlock colors = button.colors;
		colors.highlightedColor = new Color(0.35f, 0.55f, 0.95f, 0.9f);
		colors.pressedColor = new Color(0.1f, 0.25f, 0.6f, 0.9f);
		button.colors = colors;
		button.onClick.AddListener(onClick);
		RectTransform rt = btnObj.GetComponent<RectTransform>();
		rt.anchorMin = new Vector2(1f, 1f);
		rt.anchorMax = new Vector2(1f, 1f);
		rt.pivot = new Vector2(1f, 1f);
		rt.anchoredPosition = new Vector2(-margin, -(margin + index * (btnHeight + gap)));
		rt.sizeDelta = new Vector2(btnWidth, btnHeight);
		GameObject labelObj = new GameObject("Label");
		labelObj.transform.SetParent(btnObj.transform, false);
		Text text = labelObj.AddComponent<Text>();
		text.text = label;
		text.font = this.DebugUI_GetUIFont();
		text.fontSize = 20;
		text.color = Color.white;
		text.alignment = TextAnchor.MiddleCenter;
		RectTransform labelRt = labelObj.GetComponent<RectTransform>();
		labelRt.anchorMin = new Vector2(0f, 0f);
		labelRt.anchorMax = new Vector2(1f, 1f);
		labelRt.offsetMin = Vector2.zero;
		labelRt.offsetMax = Vector2.zero;
		return button;
	}
}
