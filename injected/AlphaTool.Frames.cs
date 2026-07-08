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
	private IEnumerator LoadCustomFrames()
	{
		this.m_customCardFrames = new Dictionary<int, Texture2D>();
		string framesPath = Path.Combine(Application.dataPath, "..", "Custom", "Frames");
		if (!Directory.Exists(framesPath))
		{
			this.Debug("Custom\\Frames directory not found: " + framesPath);
			yield break;
		}
		string[] imageFiles = Directory.GetFiles(framesPath, "*.jpg");
		string[] pngFiles = Directory.GetFiles(framesPath, "*.png");
		List<string> allFiles = new List<string>();
		allFiles.AddRange(imageFiles);
		allFiles.AddRange(pngFiles);
		foreach (string file in allFiles)
		{
			string fileName = Path.GetFileNameWithoutExtension(file);
			int classId;
			if (int.TryParse(fileName, out classId))
			{
				this.Debug("Loading custom frame: " + file);
				UnityWebRequest wr = new UnityWebRequest("file://" + file);
				DownloadHandlerTexture texDl = new DownloadHandlerTexture(true);
				wr.downloadHandler = texDl;
				yield return wr.SendWebRequest();
				if (wr.result == UnityWebRequest.Result.Success)
				{
					this.m_customCardFrames[classId] = texDl.texture;
					this.Debug("Loaded custom frame for class: " + classId);
				}
				else
				{
					this.Debug("Failed to load custom frame: " + file + ", Error: " + wr.result.ToString());
				}
				wr.Dispose();
			}
		}
		yield break;
	}
	
	private void ApplyCustomFrame(Actor actor)
	{
		if (this.m_customCardFrames == null || actor == null || actor.GetEntityDef() == null)
		{
			return;
		}
		TAG_CLASS cardClass = actor.GetEntityDef().GetClass();
		int classId = (int)cardClass;
		if (!this.m_customCardFrames.ContainsKey(classId))
		{
			return;
		}
		Texture2D customFrame = this.m_customCardFrames[classId];
		TAG_CARDTYPE cardType = actor.GetEntityDef().GetCardType();
		if (actor.m_cardMesh != null)
		{
			if (actor.m_cardFrontMatIdx > -1)
			{
				actor.m_cardMesh.GetComponent<Renderer>().GetMaterial(actor.m_cardFrontMatIdx).mainTexture = customFrame;
			}
			if ((cardType == TAG_CARDTYPE.SPELL || cardType == TAG_CARDTYPE.BATTLEGROUND_SPELL || (cardType == TAG_CARDTYPE.WEAPON && cardClass == TAG_CLASS.DEATHKNIGHT)) && actor.m_portraitMesh && actor.m_portraitFrameMatIdx > -1)
			{
				actor.m_portraitMesh.GetComponent<Renderer>().GetMaterial(actor.m_portraitFrameMatIdx).mainTexture = customFrame;
			}
		}
		if (cardType == TAG_CARDTYPE.LOCATION && actor.m_rarityNoGemMesh != null)
		{
			actor.m_rarityNoGemMesh.GetComponent<Renderer>().GetMaterial().mainTexture = customFrame;
		}
		this.Debug("Applied custom frame for class: " + classId);
	}
}
