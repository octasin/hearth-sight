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
	private class DebugUILabelMeta : MonoBehaviour
	{
		public DebugUILabelMeta()
		{
		}

		public string Text;

		public int FontSize;

		public TextAnchor Alignment;

		public bool RichText;
	}

	private class CardListItemMeta : MonoBehaviour
	{
		public CardListItemMeta()
		{
		}

		public string CardId;

		public Image BackgroundImage;
	}

	private struct BatchImageJob
	{
		public BatchImageJob(string cardId, TAG_PREMIUM premium, bool bgs, string type)
		{
			this.CardId = cardId;
			this.Premium = premium;
			this.Bgs = bgs;
			this.Type = type;
		}

		public string CardId;

		public TAG_PREMIUM Premium;

		public bool Bgs;

		public string Type;
	}
}
