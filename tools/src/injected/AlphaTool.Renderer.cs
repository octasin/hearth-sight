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
	// GAME_TAG 4503 = BACON_TIMEWARPED（酒馆战棋时间扭曲），4408 无命名枚举
	private const int BACON_TIMEWARPED_TAG = 4503;
	private const int BACON_IS_TIMEWARP_TAG = 4408;

	private static void SetLayerRecursive(Transform t, int layer)
	{
		t.gameObject.layer = layer;
		foreach (Transform child in t)
		{
			SetLayerRecursive(child, layer);
		}
	}

	private static DefLoader.DisposableCardDef _GetCardDef(string cardId, TAG_PREMIUM premiumType)
	{
		var defLoader = DefLoader.Get();
		var defLoaderType = defLoader.GetType();

		// 先尝试双参版本 GetCardDef(string, TAG_PREMIUM) — 主游戏
		var method = defLoaderType.GetMethod("GetCardDef",
			new Type[] { typeof(string), typeof(TAG_PREMIUM) });
		if (method != null)
		{
			return (DefLoader.DisposableCardDef)method.Invoke(
				defLoader, new object[] { cardId, premiumType });
		}

		// 回退到单参版本 GetCardDef(string) — Event 1
		method = defLoaderType.GetMethod("GetCardDef",
			new Type[] { typeof(string) });
		if (method != null)
		{
			return (DefLoader.DisposableCardDef)method.Invoke(
				defLoader, new object[] { cardId });
		}

		// 两个都没有 — 不应该发生
		UnityEngine.Debug.Log("[inject] _GetCardDef — no compatible GetCardDef overload found");
		return null;
	}

	private static GameObject CreateActor(string cardId, TAG_PREMIUM premiumType, bool bgs = false, bool isHero = false)
	{
		if (!DefLoader.Get().HasLoadedEntityDefs())
		{
			DefLoader.Get().LoadAllEntityDefs();
		}
		EntityDef entityDef = DefLoader.Get().GetEntityDef(cardId);
		if (entityDef == null)
		{
			AlphaTool.Get().Debug("CreateActor - entityDef is null, CardID = " + cardId);
			UnityEngine.Debug.Log("[inject] CreateActor - entityDef is null, CardID=" + cardId);
			return null;
		}
		if (entityDef.GetTag(GAME_TAG.PREMIUM) == 1)
		{
			premiumType = TAG_PREMIUM.GOLDEN;
		}
		else if (entityDef.GetTag(GAME_TAG.PREMIUM) == 2)
		{
			premiumType = TAG_PREMIUM.DIAMOND;
		}
		else if (entityDef.GetTag(GAME_TAG.PREMIUM) == 3)
		{
			premiumType = TAG_PREMIUM.SIGNATURE;
		}
		DefLoader.DisposableCardDef cardDef = _GetCardDef(cardId, premiumType);
		if (cardDef == null)
		{
			AlphaTool.Get().Debug("CreateActor - cardDef is null, CardID = " + cardId);
			UnityEngine.Debug.Log("[inject] CreateActor - cardDef is null, CardID=" + cardId);
			return null;
		}
		if (cardDef.CardDef != null && !string.IsNullOrEmpty(cardDef.CardDef.m_LegendaryModel))
		{
			cardDef.CardDef.m_LegendaryModel = null;
			cardDef.CardDef.m_CustomHeroFramePrefab = null;
		}
		string input = ActorNames.GetHandActor(entityDef, premiumType);
		if (isHero)
		{
			input = ActorNames.GetPlayActorByTags(entityDef, premiumType);
		}
		if (premiumType == TAG_PREMIUM.SIGNATURE && ActorNames.GetSignatureFrameId(cardId) == 0)
		{
			TAG_CARDTYPE cardType = entityDef.GetCardType();
			if (cardType == TAG_CARDTYPE.MINION || cardType == TAG_CARDTYPE.HERO || cardType == TAG_CARDTYPE.WEAPON || cardType == TAG_CARDTYPE.SPELL)
			{
				if (cardType == TAG_CARDTYPE.MINION)
				{
					var sigRecord = GameDbf.SignatureFrame.GetRecord(9);
					if (sigRecord != null) { input = sigRecord.HandActorPrefab; }
				}
				else if (cardType == TAG_CARDTYPE.HERO)
				{
					var sigRecord = GameDbf.SignatureFrame.GetRecord(11);
					if (sigRecord != null) { input = sigRecord.HandActorPrefab; }
				}
				else if (cardType == TAG_CARDTYPE.SPELL)
				{
					var sigRecord = GameDbf.SignatureFrame.GetRecord(10);
					if (sigRecord != null) { input = sigRecord.HandActorPrefab; }
				}
				else if (cardType == TAG_CARDTYPE.WEAPON)
				{
					var sigRecord = GameDbf.SignatureFrame.GetRecord(12);
					if (sigRecord != null) { input = sigRecord.HandActorPrefab; }
				}
			}
		}
		GameObject gameObject = AssetLoader.Get().InstantiatePrefab(input, AssetLoadingOptions.IgnorePrefabPosition);
		if (gameObject == null)
		{
			cardDef.Dispose();
			AlphaTool.Get().Debug("CreateActor - gameObject is null, CardID = " + cardId);
			UnityEngine.Debug.Log("[inject] CreateActor - gameObject is null, CardID=" + cardId);
			return null;
		}
		try
		{
			Actor component = gameObject.GetComponent<Actor>();
			if (component == null)
			{
				AlphaTool.Get().Debug("CreateActor - Actor component is null, CardID = " + cardId);
				UnityEngine.Debug.Log("[inject] CreateActor - Actor component is null, CardID=" + cardId);
				cardDef.Dispose();
				UnityEngine.Object.Destroy(gameObject);
				return null;
			}
			component.SetEntityDef(entityDef);
			component.SetCardDef(cardDef);
			component.SetPremium(premiumType);
			bool flag = entityDef.GetTag(BACON_IS_TIMEWARP_TAG) == 1 || entityDef.GetTag(BACON_TIMEWARPED_TAG) == 1;
			if (bgs)
			{
				bool flag2 = (entityDef.IsSpell() || entityDef.IsMinion()) && entityDef.GetTechLevel() > 0;
				if (flag2)
				{
					component.EnableAlternateCostTextPosition(true);
					component.ShowTavernTierSpell();
					if (flag)
					{
						Spell spell = component.GetSpell(SpellType.COST_ALT_TAVERN_COIN);
						if (spell != null)
						{
							spell.ActivateState(SpellStateType.DEATH);
							spell.ActivateState(SpellStateType.BIRTH);
						}
					}
					component.HideCoinManaGem();
					if (!flag)
					{
						component.m_costTextMesh.Text = "";
						UberText costTextMesh = component.m_costTextMesh;
						costTextMesh.gameObject.SetActive(false);
						GemObject gemObject = GameObjectUtils.FindComponentInThisOrParents<GemObject>(costTextMesh.gameObject);
						if (gemObject != null)
						{
							if (!gemObject.IsNumberHidden())
							{
								costTextMesh.gameObject.SetActive(false);
								gemObject.ScaleToZero();
							}
							gemObject.Initialize();
							gemObject.SetHideNumberFlag(true);
						}
						costTextMesh.Text = "";
					}
				}
				if ((entityDef.IsSpell() && !flag2) || entityDef.IsHeroPower() || entityDef.IsBattlegroundTrinket() || entityDef.IsBattlegroundQuestReward())
				{
					component.HideCoinManaGem();
					Spell spell2 = component.GetSpell(SpellType.COIN_MANA_GEM);
					if (spell2 != null)
					{
						spell2.ActivateState(SpellStateType.BIRTH);
					}
				}
				if (entityDef.IsBaconSpell())
				{
					component.EnableAlternateCostTextPosition(true);
					component.ShowTavernTierSpell();
					Spell spell3 = component.GetSpell(SpellType.COIN_MANA_GEM_BACON_SPELL);
					if (flag)
					{
						spell3 = component.GetSpell(SpellType.COST_ALT_TAVERN_COIN);
					}
					if (spell3 != null)
					{
						spell3.ActivateState(SpellStateType.DEATH);
						spell3.ActivateState(SpellStateType.BIRTH);
					}
				}
			}
			if (isHero && entityDef.IsMinion())
			{
				if (entityDef.HasTaunt())
				{
					component.ActivateSpellBirthState(SpellType.TAUNT_INSTANT);
				}
				if (entityDef.HasDivineShield())
				{
					component.ActivateSpellBirthState(SpellType.DIVINE_SHIELD);
				}
				if (entityDef.HasWindfury())
				{
					component.ActivateSpellBirthState(SpellType.WINDFURY_IDLE);
				}
				if (entityDef.HasReborn())
				{
					component.ActivateSpellBirthState(SpellType.REBORN);
				}
				if (entityDef.HasDeathrattle())
				{
					component.ActivateSpellBirthState(SpellType.DEATHRATTLE_IDLE);
				}
				if (entityDef.IsPoisonous())
				{
					component.ActivateSpellBirthState(SpellType.POISONOUS);
				}
				if (entityDef.IsVenomous())
				{
					component.ActivateSpellBirthState(SpellType.VENOMOUS);
				}
				if (entityDef.HasBaconRally())
				{
					component.ActivateSpellBirthState(SpellType.BACON_RALLY);
				}
				if (entityDef.HasTriggerVisual())
				{
					component.ActivateSpellBirthState(SpellType.TRIGGER);
				}
				if (entityDef.IsStealthed())
				{
					component.ActivateSpellBirthState(SpellType.STEALTH);
				}
			}
			if (entityDef.GetMercenaryRole() > TAG_ROLE.INVALID && entityDef.GetCardType() == TAG_CARDTYPE.MINION && entityDef.GetCardTextInHand() != null && entityDef.GetCardTextInHand() != string.Empty)
			{
				component.SetupUICardText(true, entityDef.GetCardTextInHand());
			}
			if (premiumType == TAG_PREMIUM.SIGNATURE)
			{
				GameObject rootObj = component.GetRootObject();
				PlayMakerFSM component2 = (rootObj != null) ? rootObj.GetComponent<PlayMakerFSM>() : null;
				if (component2)
				{
					if (cardId == "FB_LK_BossSetup001c")
					{
						if (entityDef.GetCardTextInHand() == "")
						{
							component2.SendEvent("Text_Off");
						}
						else
						{
							component2.SendEvent("Text_On");
						}
					}
					else
					{
						component2.SendEvent("Text_Off");
					}
				}
			}
			component.UpdateAllComponents(true);
			component.SetUnlit();
			int uiLayer = LayerMask.NameToLayer("UI");
			if (uiLayer < 0)
			{
				UnityEngine.Debug.LogWarning($"[inject] CreateActor — LayerMask.NameToLayer('UI') returned {uiLayer}, falling back to layer 5");
				uiLayer = 5;
			}
			gameObject.layer = uiLayer;
			SetLayerRecursive(gameObject.transform, uiLayer);
			return gameObject;
		}
		catch
		{
			cardDef.Dispose();
			UnityEngine.Object.Destroy(gameObject);
			throw;
		}
	}
	public void RenderAndSave(string cardId)
	{
		this.RenderAndSave(cardId, TAG_PREMIUM.NORMAL, this.m_exportWidth, this.m_exportHeight, false);
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType)
	{
		this.RenderAndSave(cardId, premiumType, this.m_exportWidth, this.m_exportHeight, false);
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType, int width)
	{
		this.RenderAndSave(cardId, premiumType, width, 707, false);
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType, int width, int height)
	{
		this.RenderAndSave(cardId, premiumType, width, height, false);
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs)
	{
		this.RenderAndSave(cardId, premiumType, width, height, bgs, false);
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs, bool isHero)
	{
		this.RenderAndSave(cardId, premiumType, width, height, bgs, isHero, "");
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs, bool isHero, string outName)
	{
		this.RenderAndSave(cardId, premiumType, width, height, bgs, isHero, outName, "");
	}

	public void RenderAndSave(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs, bool isHero, string outName, string folder, string checkpointPath = null)
	{
		base.StartCoroutine(this.RenderAndSaveImpl(cardId, premiumType, width, height, bgs, isHero, outName, folder, checkpointPath));
	}

	private static void _CleanupCheckpoint(string checkpointPath)
	{
		if (!string.IsNullOrEmpty(checkpointPath))
		{
			try { if (File.Exists(checkpointPath)) File.Delete(checkpointPath); }
			catch (Exception ex) { UnityEngine.Debug.LogWarning("[inject] _CleanupCheckpoint - failed to delete " + checkpointPath + ": " + ex.Message); }
		}
	}

	private IEnumerator RenderAndSaveImpl(string cardId, TAG_PREMIUM premiumType, int width = 512, int height = 707, bool bgs = false, bool isHero = false, string outName = "", string folder = "", string checkpointPath = null)
	{
		UnityEngine.Debug.Log("[inject] RenderAndSaveImpl entry, cardID=" + cardId + " premium=" + premiumType + " bgs=" + bgs + " isHero=" + isHero);
		float actorWait = isHero ? 0.3f : 0.1f;
		for (int attempt = 0; attempt < 2; attempt++)
		{
			if (attempt > 0)
			{
				UnityEngine.Debug.Log("[inject] RenderAndSaveImpl - retry attempt " + (attempt + 1) + " for cardID=" + cardId);
				yield return new WaitForSecondsRealtime(1f);
			}
			SnapshotCamera snapshotCamera = SnapshotCamera.MakeSnapshotCamera(5, "Snapshot Camera");
			GameObject gameObject = null;
			try
			{
				gameObject = AlphaTool.CreateActor(cardId, premiumType, bgs, isHero);
			}
			catch (Exception ex)
			{
				UnityEngine.Debug.Log("[inject] RenderAndSaveImpl - CreateActor EXCEPTION for cardID=" + cardId + " (attempt " + (attempt+1) + "/2): " + ex.Message + "\n" + ex.StackTrace);
				UnityEngine.Object.Destroy(snapshotCamera.gameObject);
				continue;
			}
			if (gameObject == null)
			{
				UnityEngine.Debug.Log("[inject] RenderAndSaveImpl - CreateActor returned null for cardID=" + cardId);
				UnityEngine.Object.Destroy(snapshotCamera.gameObject);
				continue;
			}
			yield return null;
			yield return new WaitForSecondsRealtime(actorWait);
			Actor actor = gameObject.GetComponent<Actor>();
			if (actor != null)
			{
				this.ApplyCustomFrame(actor);
			}
			yield return new WaitForSecondsRealtime(actorWait);
			Texture2D texture2D = null;
			try
			{
				texture2D = snapshotCamera.TakeObjectSnapshot(gameObject, width, height);
			}
			catch (Exception ex)
			{
				UnityEngine.Debug.Log("[inject] RenderAndSaveImpl - TakeObjectSnapshot EXCEPTION for cardID=" + cardId + " (attempt " + (attempt+1) + "/2): " + ex.Message + "\n" + ex.StackTrace);
				UnityEngine.Object.Destroy(gameObject);
				continue;
			}
			if (texture2D != null)
			{
				try { SnapshotCamera.SaveWebP(texture2D, (outName != "") ? outName : cardId, folder); }
				finally { UnityEngine.Object.Destroy(texture2D); }
				_CleanupCheckpoint(checkpointPath);
				UnityEngine.Object.Destroy(gameObject);
				UnityEngine.Object.Destroy(snapshotCamera.gameObject);
				yield break;
			}
			UnityEngine.Debug.Log("[inject] RenderAndSaveImpl - TakeObjectSnapshot returned null for cardID=" + cardId);
			UnityEngine.Object.Destroy(gameObject);
			UnityEngine.Object.Destroy(snapshotCamera.gameObject);
		}
		_CleanupCheckpoint(checkpointPath);
	}

	private void RenderDynamicAndSave(string cardId, TAG_PREMIUM premiumType, int width, int height, bool bgs, bool isHero, string outName, float sec = 0.8f, float duration = 0f)
	{
		base.StartCoroutine(this.RenderDynamicAndSaveImpl(cardId, premiumType, 60, width, height, bgs, isHero, outName, sec, duration));
	}

	private IEnumerator RenderDynamicAndSaveImpl(string cardId, TAG_PREMIUM premium, int fps = 60, int width = 512, int height = 707, bool bgs = false, bool isHero = false, string outName = "", float sec = 0.8f, float duration = 0f)
	{
		SnapshotCamera camera = SnapshotCamera.MakeSnapshotCamera(5, "Snapshot Camera");
		camera.GetCamera().enabled = true;
		yield return new WaitForEndOfFrame();
		GameObject cameraTarget = null;
		try
		{
			cameraTarget = AlphaTool.CreateActor(cardId, premium, bgs, isHero);
		}
		catch (Exception ex)
		{
			UnityEngine.Debug.Log("[inject] RenderDynamicAndSaveImpl - CreateActor EXCEPTION for cardID=" + cardId + ": " + ex.Message);
			camera.GetCamera().enabled = false;
			UnityEngine.Object.Destroy(camera.gameObject);
			yield break;
		}
		if (cameraTarget == null)
		{
			UnityEngine.Debug.Log("[inject] RenderDynamicAndSaveImpl - CreateActor returned null for cardID=" + cardId);
			camera.GetCamera().enabled = false;
			UnityEngine.Object.Destroy(camera.gameObject);
			yield break;
		}
		yield return new WaitForSeconds(sec);
		// Apply custom frame after initialization
		Actor actorComponent = cameraTarget.GetComponent<Actor>();
		if (actorComponent != null)
		{
			this.ApplyCustomFrame(actorComponent);
		}
		Actor component = cameraTarget.GetComponent<Actor>();
		if (component == null)
		{
			UnityEngine.Debug.Log("[inject] RenderDynamicAndSaveImpl - no Actor component for cardID=" + cardId);
			camera.GetCamera().enabled = false;
			UnityEngine.Object.Destroy(camera.gameObject);
			yield break;
		}
		Animation animation = component.GetComponent<Animation>();
		if (animation == null)
		{
			UnityEngine.Debug.Log("[inject] RenderDynamicAndSaveImpl - no Animation component for cardID=" + cardId);
			Texture2D texture2D = camera.TakeObjectSnapshot(cameraTarget, width, height);
			if (texture2D != null)
			{
				try { SnapshotCamera.SaveWebP(texture2D, "_0000", cardId); }
				finally { UnityEngine.Object.Destroy(texture2D); }
			}
			yield return new WaitForEndOfFrame();
			UnityEngine.Object.Destroy(cameraTarget);
			camera.GetCamera().enabled = false;
			UnityEngine.Object.Destroy(camera.gameObject);
			yield break;
		}
		animation.wrapMode = WrapMode.Loop;
		float num = 0f;
		List<AnimationState> states = new List<AnimationState>();
		List<float> originalSpeeds = new List<float>();
		foreach (object obj in animation)
		{
			AnimationState animationState = (AnimationState)obj;
			float num2 = (animationState.speed > 0f) ? animationState.speed : 1f;
			originalSpeeds.Add(num2);
			float num3 = animationState.length / num2;
			if (num3 > num)
			{
				num = num3;
			}
			animationState.enabled = true;
			animationState.weight = 1f;
			animationState.speed = 0f;
			animationState.time = 0f;
			states.Add(animationState);
		}
		if (num <= 0f || fps <= 0)
		{
			animation.Sample();
			Texture2D texture2D = camera.TakeObjectSnapshot(cameraTarget, width, height);
			SnapshotCamera.SaveWebP(texture2D, "_0000", cardId);
			UnityEngine.Object.Destroy(texture2D);
			yield return new WaitForEndOfFrame();
			UnityEngine.Object.Destroy(cameraTarget);
			camera.GetCamera().enabled = false;
			UnityEngine.Object.Destroy(camera.gameObject);
			yield break;
		}
		int totalFrames = (duration > 0f) ? Mathf.RoundToInt((float)fps * duration) : fps;
		float totalDuration = (duration > 0f) ? duration : num;
		int num5;
		for (int frameIndex = 0; frameIndex < totalFrames; frameIndex = num5 + 1)
		{
			float num4 = totalDuration * (float)frameIndex / (float)totalFrames;
			for (int i = 0; i < states.Count; i++)
			{
				AnimationState animationState2 = states[i];
				animationState2.time = num4 * originalSpeeds[i] % animationState2.length;
			}
			animation.Sample();
			Texture2D texture2D2 = camera.TakeObjectSnapshot(cameraTarget, width, height);
			try { SnapshotCamera.SaveWebP(texture2D2, frameIndex.ToString("D4"), "signature_frame/" + cardId); }
			finally { UnityEngine.Object.Destroy(texture2D2); }
			yield return new WaitForEndOfFrame();
			num5 = frameIndex;
		}
		UnityEngine.Object.Destroy(cameraTarget);
		camera.GetCamera().enabled = false;
		UnityEngine.Object.Destroy(camera.gameObject);
		yield break;
	}
}
