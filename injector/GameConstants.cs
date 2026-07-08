namespace Injector;

/// <summary>
/// Game-version-sensitive constants.
/// When the game updates, check these first.
/// </summary>
internal static class GameConstants
{
    // ── Type names ──────────────────────────────────────────────────────────

    internal const string HearthstoneApplication = "HearthstoneApplication";
    internal const string HearthstoneApplicationFull = "Hearthstone.HearthstoneApplication";
    internal const string AntiCheatManager = "AntiCheatManager";
    internal const string AlphaToolLoader = "AlphaToolLoader";

    // ── Method names ────────────────────────────────────────────────────────

    internal const string Init = "Init";
    internal const string Awake = "Awake";
    internal const string Start = "Start";
    internal const string QueueStartupJobs = "QueueStartupJobs";

    // ── Field names ─────────────────────────────────────────────────────────

    internal const string LoadedFlag = "s_loaded";
    internal const string OfflineFlag = "s_offlineRequested";

    // ── AntiCheat ───────────────────────────────────────────────────────────

    internal const string OldAntiCheatHost = "acsdk-hs.gameyw.netease.com";
    internal const string NewAntiCheatHost = "acsdk.fbigame.com";

    // ── String literals in game code ────────────────────────────────────────

    /// <summary>ldstr in QueueStartupJobs marking the BattleNet login job.</summary>
    internal const string BattleNetJobName = "HearthstoneApplication.StartInitialBattleNetConnection";

    // ── Paths ───────────────────────────────────────────────────────────────

    internal const string RuntimeDllName = "AlphaToolRuntime.dll";
    internal const string AlphaToolTypeName = "AlphaTool";
    internal const string AlphaToolObjName = "AlphaToolObj";

    // ── CLI ─────────────────────────────────────────────────────────────────

    internal const string OfflineSwitch = "-offline";
}
