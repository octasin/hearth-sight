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
	private void Awake()
	{
		if (AlphaTool.s_instance != null)
		{
			UnityEngine.Debug.LogWarning("[inject] AlphaTool.Awake() — duplicate instance detected, destroying new instance");
			Destroy(gameObject);
			return;
		}
		AlphaTool.InitConsole();
		AlphaTool.s_instance = this;
		base.gameObject.AddComponent<HSDontDestroyOnLoad>();
		this.DebugUI_EnsureDebugTextStyle();
	}
	public static AlphaTool Get()
	{
		if (AlphaTool.s_instance == null)
		{
			AlphaTool.s_instance = new GameObject("AlphaToolObject", new Type[]
			{
				typeof(HSDontDestroyOnLoad)
			}).AddComponent<AlphaTool>();
		}
		AlphaTool.s_instance.DebugUI_EnsureDebugTextStyle();
		return AlphaTool.s_instance;
	}
	private void OnDestroy()
	{
		if (this.m_debugBrowserRenderTexture != null)
		{
			this.m_debugBrowserRenderTexture.Release();
			UnityEngine.Object.Destroy(this.m_debugBrowserRenderTexture);
			this.m_debugBrowserRenderTexture = null;
		}
		if (this.m_customCardFrames != null)
		{
			foreach (Texture2D tex in this.m_customCardFrames.Values)
			{
				if (tex != null)
				{
					UnityEngine.Object.Destroy(tex);
				}
			}
			this.m_customCardFrames.Clear();
		}
		base.StopAllCoroutines();
		if (AlphaTool.s_instance == this)
			AlphaTool.s_instance = null;
	}
	public AlphaTool()
	{
	}
	private void Start()
	{
		string[] cmdArgs = Environment.GetCommandLineArgs();
		this.InitLogger();
		this.Debug("Alpha Tool Start！");
		base.StartCoroutine(this.GetConfig());
		this.ShowPersistentToolbar();
		base.StartCoroutine(this.LoadCustomFrames());

		if (Array.IndexOf(cmdArgs, "-dumpcardids") >= 0)
		{
			this.Debug("-dumpcardids detected, exporting all card IDs");
			base.StartCoroutine(this.DumpAllCardIds());
			return;
		}

		if (Array.IndexOf(cmdArgs, "-autoexport") >= 0)
		{
			UnityEngine.Debug.Log("[inject] Start() -autoexport detected, triggering ImportJsonSelectAndRun");
			base.StartCoroutine(this.ImportJsonSelectAndRun());
		}
	}
	private IEnumerator GetConfig()
	{
		string text = this.ReadJSON("config", "");
		if (text == string.Empty)
		{
			yield break;
		}
		JsonNode jsonNode = Json.Deserialize(text) as JsonNode;
		if (jsonNode == null)
		{
			yield break;
		}
		if (!jsonNode.ContainsKey("baseUrl"))
		{
			yield break;
		}
		if (!jsonNode.ContainsKey("token"))
		{
			yield break;
		}
		this.m_baseUrl = jsonNode["baseUrl"].ToString();
		this.m_token = jsonNode["token"].ToString();
		this.m_isConfigReady = !string.IsNullOrEmpty(this.m_baseUrl) && !string.IsNullOrEmpty(this.m_token);
		yield break;
	}
	public string ReadJSON(string filename = "", string directory = "")
	{
		if (string.IsNullOrEmpty(directory))
		{
			directory = Path.Combine(Application.dataPath, "..");
		}
		if (!Directory.Exists(directory))
		{
			Directory.CreateDirectory(directory);
		}
		filename = (!string.IsNullOrEmpty(filename) ? (this.SanitizeFilename(filename) + ".json") : "config.json");
		string path = Path.Combine(directory, filename);
		if (File.Exists(path))
		{
			return File.ReadAllText(path);
		}
		return string.Empty;
	}
	private static Regex _sanitizeRegex;

	private string SanitizeFilename(string dirty)
	{
		if (_sanitizeRegex == null)
		{
			string arg = Regex.Escape(new string(Path.GetInvalidFileNameChars()));
			_sanitizeRegex = new Regex(string.Format("([{0}]*\\.+$)|([{0}]+)", arg));
		}
		return _sanitizeRegex.Replace(dirty, "_");
	}
	[DllImport("kernel32.dll")]
	private static extern bool AllocConsole();

	[DllImport("kernel32.dll")]
	private static extern bool FreeConsole();

	[DllImport("kernel32.dll")]
	private static extern IntPtr GetStdHandle(int nStdHandle);

	[DllImport("kernel32.dll")]
	private static extern bool GetConsoleMode(IntPtr hConsoleHandle, out uint lpMode);

	[DllImport("kernel32.dll")]
	private static extern bool SetConsoleMode(IntPtr hConsoleHandle, uint dwMode);

	private const int STD_INPUT_HANDLE = -10;
	private const uint ENABLE_QUICK_EDIT_MODE = 0x0040;
	private const uint ENABLE_EXTENDED_FLAGS = 0x0080;

	private static void InitConsole()
	{
		if (AlphaTool.s_consoleAllocated)
		{
			return;
		}
		AlphaTool.s_consoleAllocated = true;
		if (!AlphaTool.AllocConsole())
		{
			return;
		}
		try
		{
			AlphaTool.SetConsoleOutputCP(65001U);
			AlphaTool.SetConsoleCP(65001U);
			IntPtr handle = AlphaTool.GetStdHandle(STD_INPUT_HANDLE);
			if (handle != IntPtr.Zero && handle != new IntPtr(-1))
			{
				if (AlphaTool.GetConsoleMode(handle, out uint mode))
				{
					mode &= ~ENABLE_QUICK_EDIT_MODE;
					mode |= ENABLE_EXTENDED_FLAGS;
					AlphaTool.SetConsoleMode(handle, mode);
				}
			}
			StreamWriter streamWriter = new StreamWriter(Console.OpenStandardOutput(4096));
			streamWriter.AutoFlush = true;
			Console.SetOut(streamWriter);
			Console.SetError(streamWriter);
			Console.WriteLine("===== AlphaTool Console =====");
		}
		catch (Exception ex)
		{
			UnityEngine.Debug.LogWarning("[inject] Console setup failed: " + ex.Message);
		}
	}
	[DllImport("kernel32.dll")]
	private static extern bool SetConsoleOutputCP(uint wCodePageID);

	[DllImport("kernel32.dll")]
	private static extern bool SetConsoleCP(uint wCodePageID);
	private static AlphaTool s_instance;

	private GUIStyle debugTextStyle;

	private Font m_cachedUIFont;

	private Blizzard.T5.Core.ILogger m_logger;

	private Dictionary<int, Texture2D> m_customCardFrames;

	public bool m_offlineMode;
	
	public bool m_isConfigReady;
	
	public string m_baseUrl;
	
	public string m_token;

	private TAG_PREMIUM m_debugBrowserPremium;

	private int m_jsonCnt;

	private JsonNode m_cardJsonNode;

	private int m_debugBrowserCardStyle; // 0=normal, 1=BGS, 2=hero

	private string m_debugBrowserSelectedCardId;

	private int m_debugBrowserCurrentSetId;

	private int m_debugBrowserCurrentCardType;

	private int m_debugBrowserCurrentClass;

	private int m_debugBrowserCurrentRarity;

	private int m_debugBrowserCurrentRace;

	private int m_debugBrowserCurrentSpellSchool;

	private int m_debugBrowserCurrentCollectible;

	private string m_debugBrowserCurrentFilter;

	private int m_debugBrowserPopGen;

	private int m_debugBrowserTagFilterId = -1;

	private int m_debugBrowserTagFilterValue;

	private Text m_debugBrowserTagFilterInfoText;

	private Transform m_debugBrowserCardContent;

	private Transform m_debugBrowserTagContent;

	private GameObject m_toolbarRoot;

	private GameObject m_contentRoot;

	private RenderTexture m_debugBrowserRenderTexture;

	private Dictionary<int, int> m_filterSetCounts;
	private Dictionary<int, int> m_filterTypeCounts;
	private Dictionary<int, int> m_filterClassCounts;
	private Dictionary<int, int> m_filterRarityCounts;
	private Dictionary<int, int> m_filterRaceCounts;
	private Dictionary<int, int> m_filterSpellSchoolCounts;

	private Button m_batchUpdateBtn;

	private List<GameObject> m_exportButtons;
	private List<RectTransform> m_exportButtonRects;

	private float m_exportDynamicDuration = 5f;

	private int m_exportWidth = 512;

	private int m_exportHeight = 707;

	private bool m_isBatchUpdateRunning;

	private int m_pendingBatchDataRequests;

	private int m_batchDataSubmitSeq;

	private int m_activeImageUploadJobs;

	private int m_totalImageUploadJobs;

	private int m_completedImageUploadJobs;

	private float m_imageDispatchIntervalSeconds = 0.08f;

	private static bool s_consoleAllocated;

	private const int MaxApiConcurrentRequests = 5;

	private delegate void HttpPostCompletedCallback(string input);

	private int m_apiThreadCount;
}
