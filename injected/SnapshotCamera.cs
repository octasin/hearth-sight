using System;
using System.Collections.Generic;
using System.IO;
using System.Runtime.InteropServices;
using System.Text.RegularExpressions;
using UnityEngine;

public class SnapshotCamera : MonoBehaviour
{
	private static Regex InvalidFileNameRegex
	{
		get
		{
			if (SnapshotCamera._invalidFileNameRegex == null)
			{
				string text = Regex.Escape(new string(Path.GetInvalidFileNameChars()));
				SnapshotCamera._invalidFileNameRegex = new Regex(string.Concat(new string[]
				{
					"([",
					text,
					"]*\\.+$)|([",
					text,
					"]+)"
				}), RegexOptions.Compiled);
			}
			return SnapshotCamera._invalidFileNameRegex;
		}
	}

	public Camera GetCamera()
	{
		return this.cam;
	}

	public static SnapshotCamera MakeSnapshotCamera(string layer, string name = "Snapshot Camera")
	{
		return SnapshotCamera.MakeSnapshotCamera(LayerMask.NameToLayer(layer), name);
	}

	public static SnapshotCamera MakeSnapshotCamera(int layer = 5, string name = "Snapshot Camera")
	{
		if (layer < 0 || layer > 31)
		{
			throw new ArgumentOutOfRangeException("layer", "layer argument must specify a valid layer between 0 and 31");
		}
		GameObject gameObject = new GameObject(name);
		Camera camera = gameObject.AddComponent<Camera>();
		camera.cullingMask = 1 << layer;
		camera.orthographic = true;
		camera.orthographicSize = 2f;
		camera.clearFlags = CameraClearFlags.Color;
		camera.backgroundColor = Color.clear;
		camera.nearClipPlane = 0f;
		camera.farClipPlane = 100f;
		camera.enabled = false;
		SnapshotCamera snapshotCamera = gameObject.AddComponent<SnapshotCamera>();
		snapshotCamera.cam = camera;
		snapshotCamera.layer = layer;
		return snapshotCamera;
	}

	private static string SanitizeFilename(string dirty)
	{
		return SnapshotCamera.InvalidFileNameRegex.Replace(dirty, "_");
	}

	public static FileInfo SavePNG(byte[] bytes, string filename = "", string directory = "")
	{
		return SnapshotCamera.SaveImage(bytes, filename, directory, ".png");
	}

	private static FileInfo SaveImage(byte[] bytes, string filename, string directory, string extension)
	{
		string targetPath;
		string defaultPath = Path.Combine(Application.dataPath, "..", "Snapshots");

		// 1. 确定初始目标路径
		if (string.IsNullOrEmpty(directory))
		{
			targetPath = defaultPath;
		}
		else if (Path.IsPathRooted(directory))
		{
			targetPath = directory; // 绝对路径
		}
		else
		{
			targetPath = Path.Combine(Application.dataPath, "..", directory); // 相对路径
		}

		// 2. 尝试创建目录，如果失败则回退
		try
		{
			if (!Directory.Exists(targetPath))
			{
				Directory.CreateDirectory(targetPath);
			}
		}
		catch (Exception ex)
		{
			Debug.LogWarning($"无法在路径 {targetPath} 创建目录，原因: {ex.Message}。将回退至默认路径。");
			targetPath = defaultPath;

			// 确保默认路径存在
			if (!Directory.Exists(targetPath))
			{
				Directory.CreateDirectory(targetPath);
			}
		}

		// 3. 处理文件名（保留原版清洗逻辑）
		if (string.IsNullOrEmpty(filename))
		{
			filename = DateTime.Now.ToString("yyyy-MM-dd-HH-mm-ss-ffff");
		}
		else
		{
			filename = SnapshotCamera.SanitizeFilename(filename);
		}

		// 4. 最终保存
		string finalFilePath = Path.Combine(targetPath, filename + extension);
		File.WriteAllBytes(finalFilePath, bytes);

		return new FileInfo(finalFilePath);
	}

	public static FileInfo SavePNG(Texture2D tex, string filename = "", string directory = "")
	{
		byte[] png = tex.EncodeToPNG();
		if (png == null)
		{
			return null;
		}
		return SnapshotCamera.SavePNG(png, filename, directory);
	}

	// ── WebP encoding via libwebp P/Invoke ──────────────────────────────

	[DllImport("libwebp", CallingConvention = CallingConvention.Cdecl)]
	private static extern UIntPtr WebPEncodeLosslessRGBA(
		IntPtr rgba, int width, int height, int stride, out IntPtr output);

	[DllImport("libwebp", CallingConvention = CallingConvention.Cdecl)]
	private static extern void WebPFree(IntPtr ptr);

	public static FileInfo SaveWebP(Texture2D tex, string filename = "", string directory = "")
	{
		// Unity GetPixels32 returns bottom-to-top; libwebp expects top-to-bottom — flip rows.
		Color32[] src = tex.GetPixels32();
		int w = tex.width;
		int h = tex.height;
		Color32[] flipped = new Color32[src.Length];
		for (int y = 0; y < h; y++)
			Array.Copy(src, (h - 1 - y) * w, flipped, y * w, w);

		GCHandle handle = GCHandle.Alloc(flipped, GCHandleType.Pinned);
		try
		{
			IntPtr output;
			UIntPtr size = WebPEncodeLosslessRGBA(
				handle.AddrOfPinnedObject(), w, h, w * 4, out output);

			int actualSize = (int)size;
			if (actualSize == 0 || output == IntPtr.Zero)
			{
				Debug.LogWarning($"[inject] SaveWebP — encoding failed for '{filename}', size={actualSize}");
				return null;
			}

			byte[] webp = new byte[actualSize];
			Marshal.Copy(output, webp, 0, actualSize);
			WebPFree(output);

			return SnapshotCamera.SaveImage(webp, filename, directory, ".webp");
		}
		catch (DllNotFoundException ex)
		{
			Debug.LogWarning($"[inject] SaveWebP — libwebp.dll not found, falling back to PNG: {ex.Message}");
			return SnapshotCamera.SavePNG(tex, filename, directory);
		}
		finally
		{
			if (handle.IsAllocated)
				handle.Free();
		}
	}

	private void SetLayersRecursively(GameObject gameObject)
	{
		Transform[] componentsInChildren = gameObject.GetComponentsInChildren<Transform>(true);
		for (int i = 0; i < componentsInChildren.Length; i++)
		{
			componentsInChildren[i].gameObject.layer = this.layer;
		}
	}

	private SnapshotCamera.GameObjectStateSnapshot PrepareObject(GameObject gameObject, Vector3 positionOffset, Quaternion rotation, Vector3 scale)
	{
		SnapshotCamera.GameObjectStateSnapshot result = new SnapshotCamera.GameObjectStateSnapshot(gameObject);
		gameObject.transform.position = base.transform.position + positionOffset;
		gameObject.transform.rotation = rotation;
		gameObject.transform.localScale = scale;
		this.SetLayersRecursively(gameObject);
		return result;
	}

	private GameObject PreparePrefab(GameObject prefab, Vector3 positionOffset, Quaternion rotation, Vector3 scale)
	{
		GameObject gameObject = UnityEngine.Object.Instantiate<GameObject>(prefab, base.transform.position + positionOffset, rotation);
		gameObject.transform.localScale = scale;
		this.SetLayersRecursively(gameObject);
		return gameObject;
	}

	public Texture2D TakeObjectSnapshot(GameObject gameObject, int width = 128, int height = 128)
	{
		return this.TakeObjectSnapshot(gameObject, Color.clear, this.defaultPositionOffset, Quaternion.Euler(this.defaultRotation), this.defaultScale, width, height);
	}

	public Texture2D TakeObjectSnapshot(GameObject gameObject, Color backgroundColor, int width = 128, int height = 128)
	{
		return this.TakeObjectSnapshot(gameObject, backgroundColor, this.defaultPositionOffset, Quaternion.Euler(this.defaultRotation), this.defaultScale, width, height);
	}

	public Texture2D TakeObjectSnapshot(GameObject gameObject, Vector3 positionOffset, Quaternion rotation, Vector3 scale, int width = 128, int height = 128)
	{
		return this.TakeObjectSnapshot(gameObject, Color.clear, positionOffset, rotation, scale, width, height);
	}

	public Texture2D TakeObjectSnapshot(GameObject gameObject, Color backgroundColor, Vector3 positionOffset, Quaternion rotation, Vector3 scale, int width = 128, int height = 128)
	{
		if (gameObject == null)
		{
			throw new ArgumentNullException("gameObject");
		}
		if (gameObject.scene.name == null)
		{
			throw new ArgumentException("gameObject parameter must be an instantiated GameObject! If you want to use a prefab directly, use TakePrefabSnapshot instead.", "gameObject");
		}
		SnapshotCamera.GameObjectStateSnapshot gameObjectStateSnapshot = this.PrepareObject(gameObject, positionOffset, rotation, scale);
		Texture2D result;
		try
		{
			result = this.TakeSnapshot(backgroundColor, width, height);
		}
		finally
		{
			gameObjectStateSnapshot.Restore();
		}
		return result;
	}

	public Texture2D TakePrefabSnapshot(GameObject prefab, int width = 128, int height = 128)
	{
		return this.TakePrefabSnapshot(prefab, Color.clear, this.defaultPositionOffset, Quaternion.Euler(this.defaultRotation), this.defaultScale, width, height);
	}

	public Texture2D TakePrefabSnapshot(GameObject prefab, Color backgroundColor, int width = 128, int height = 128)
	{
		return this.TakePrefabSnapshot(prefab, backgroundColor, this.defaultPositionOffset, Quaternion.Euler(this.defaultRotation), this.defaultScale, width, height);
	}

	public Texture2D TakePrefabSnapshot(GameObject prefab, Vector3 positionOffset, Quaternion rotation, Vector3 scale, int width = 128, int height = 128)
	{
		return this.TakePrefabSnapshot(prefab, Color.clear, positionOffset, rotation, scale, width, height);
	}

	public Texture2D TakePrefabSnapshot(GameObject prefab, Color backgroundColor, Vector3 positionOffset, Quaternion rotation, Vector3 scale, int width = 128, int height = 128)
	{
		if (prefab == null)
		{
			throw new ArgumentNullException("prefab");
		}
		if (prefab.scene.name != null)
		{
			throw new ArgumentException("prefab parameter must be a prefab! If you want to use an instance, use TakeObjectSnapshot instead.", "prefab");
		}
		GameObject obj = this.PreparePrefab(prefab, positionOffset, rotation, scale);
		Texture2D result;
		try
		{
			result = this.TakeSnapshot(backgroundColor, width, height);
		}
		finally
		{
			UnityEngine.Object.DestroyImmediate(obj);
		}
		return result;
	}

	public Texture2D TakeSnapshot(Color backgroundColor, int width, int height)
	{
		RenderTexture active = RenderTexture.active;
		RenderTexture targetTexture = this.cam.targetTexture;
		Color backgroundColor2 = this.cam.backgroundColor;
		Texture2D result;
		try
		{
			if (backgroundColor.a >= 1f)
			{
				result = this.TakeSnapshotSimple(backgroundColor, width, height);
			}
			else
			{
				result = this.TakeSnapshotWithAlpha(backgroundColor, width, height);
			}
		}
		finally
		{
			RenderTexture.active = active;
			this.cam.targetTexture = targetTexture;
			this.cam.backgroundColor = backgroundColor2;
		}
		return result;
	}

	private Texture2D TakeSnapshotSimple(Color backgroundColor, int width, int height)
	{
		RenderTexture temporary = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32);
		Texture2D result;
		try
		{
			this.cam.backgroundColor = backgroundColor;
			this.cam.targetTexture = temporary;
			this.cam.Render();
			RenderTexture.active = temporary;
			Texture2D texture2D = new Texture2D(width, height, TextureFormat.ARGB32, false);
			texture2D.ReadPixels(new Rect(0f, 0f, (float)width, (float)height), 0, 0);
			texture2D.Apply(false);
			result = texture2D;
		}
		finally
		{
			RenderTexture.ReleaseTemporary(temporary);
		}
		return result;
	}

	private Texture2D TakeSnapshotWithAlpha(Color backgroundColor, int width, int height)
	{
		RenderTexture temporary = RenderTexture.GetTemporary(width, height, 24, RenderTextureFormat.ARGB32);
		Texture2D texColor = null;
		Texture2D texBlack = null;
		Texture2D texWhite = null;
		try
		{
			this.cam.backgroundColor = backgroundColor;
			this.cam.targetTexture = temporary;
			this.cam.Render();
			RenderTexture.active = temporary;
			texColor = new Texture2D(width, height, TextureFormat.ARGB32, false);
			texColor.ReadPixels(new Rect(0f, 0f, (float)width, (float)height), 0, 0);
			texColor.Apply(false);
			this.cam.backgroundColor = Color.black;
			this.cam.Render();
			RenderTexture.active = temporary;
			texBlack = new Texture2D(width, height, TextureFormat.RGB24, false);
			texBlack.ReadPixels(new Rect(0f, 0f, (float)width, (float)height), 0, 0);
			texBlack.Apply(false);
			this.cam.backgroundColor = Color.white;
			this.cam.Render();
			RenderTexture.active = temporary;
			texWhite = new Texture2D(width, height, TextureFormat.RGB24, false);
			texWhite.ReadPixels(new Rect(0f, 0f, (float)width, (float)height), 0, 0);
			texWhite.Apply(false);
			try
			{
				return this.ComputeAlphaFromDifference(texColor, texBlack, texWhite, width, height);
			}
			catch
			{
				if (texColor != null) { UnityEngine.Object.Destroy(texColor); }
				throw;
			}
		}
		finally
		{
			RenderTexture.ReleaseTemporary(temporary);
			if (texBlack != null)
			{
				UnityEngine.Object.Destroy(texBlack);
			}
			if (texWhite != null)
			{
				UnityEngine.Object.Destroy(texWhite);
			}
		}
	}

	private Texture2D ComputeAlphaFromDifference(Texture2D texColor, Texture2D texBlack, Texture2D texWhite, int width, int height)
	{
		Color32[] pixels = texColor.GetPixels32();
		Color32[] pixels2 = texBlack.GetPixels32();
		Color32[] pixels3 = texWhite.GetPixels32();
		int num = width * height;
		for (int i = 0; i < num; i++)
		{
			float num2 = 1f - (float)(pixels3[i].r - pixels2[i].r) / 255f;
			num2 = Mathf.Clamp01(num2);
			pixels[i].a = (byte)(num2 * 255f);
		}
		texColor.SetPixels32(pixels);
		texColor.Apply(false);
		return texColor;
	}

	public SnapshotCamera()
	{
	}

	private static Regex _invalidFileNameRegex;

	private Camera cam;

	private int layer;

	public Vector3 defaultPositionOffset = new Vector3(0f, 0f, 1f);

	public Vector3 defaultRotation = new Vector3(-90f, 0f, 0f);

	public Vector3 defaultScale = Vector3.one;

	private struct GameObjectStateSnapshot
	{
		public GameObjectStateSnapshot(GameObject gameObject)
		{
			this.gameObject = gameObject;
			this.position = gameObject.transform.position;
			this.rotation = gameObject.transform.rotation;
			this.scale = gameObject.transform.localScale;
			this.layers = new Dictionary<GameObject, int>();
			foreach (Transform transform in gameObject.GetComponentsInChildren<Transform>(true))
			{
				this.layers[transform.gameObject] = transform.gameObject.layer;
			}
		}

		public void Restore()
		{
			if (this.gameObject == null)
			{
				return;
			}
			this.gameObject.transform.position = this.position;
			this.gameObject.transform.rotation = this.rotation;
			this.gameObject.transform.localScale = this.scale;
			foreach (KeyValuePair<GameObject, int> keyValuePair in this.layers)
			{
				if (keyValuePair.Key != null)
				{
					keyValuePair.Key.layer = keyValuePair.Value;
				}
			}
		}

		private GameObject gameObject;

		private Vector3 position;

		private Quaternion rotation;

		private Vector3 scale;

		private Dictionary<GameObject, int> layers;
	}
}
