/* Connection monitor — heartbeat polling + visibility pause + auto-reconnect.
   Include this script on any editor page.  Provides window.HearthstoneConnection. */

(function () {
  'use strict';

  var STABLE_INTERVAL = 8000;
  var UNSTABLE_INTERVAL = 5000;
  var RECONNECT_BASE = 1000;
  var RECONNECT_MAX = 30000;
  var IDLE_DELAY = 30000;
  var ABORT_TIMEOUT = 5000;

  var status = 'init';
  var heartbeatCount = 0;
  var lastHeartbeat = null;
  var currentInterval = STABLE_INTERVAL;
  var consecutiveFailures = 0;
  var timerId = null;
  var active = false;
  var lastActivity = Date.now();

  var stateListeners = [];

  function notifyState(s) {
    status = s;
    stateListeners.forEach(function (fn) { try { fn(s, consecutiveFailures); } catch (_) {} });
  }

  function schedule(delay) {
    if (!active) return;
    clearTimeout(timerId);
    timerId = setTimeout(doHeartbeat, delay);
  }

  async function doHeartbeat() {
    if (!active) return;
    var ctrl = new AbortController();
    var tid = setTimeout(function () { ctrl.abort(); }, ABORT_TIMEOUT);

    try {
      var resp = await fetch('/api/heartbeat', { signal: ctrl.signal });
      clearTimeout(tid);

      if (!resp.ok) {
        if (resp.status === 429) {
          consecutiveFailures = 0;
          schedule(STABLE_INTERVAL);
          return;
        }
        throw new Error('HTTP ' + resp.status);
      }
      onSuccess(await resp.json());
    } catch (err) {
      clearTimeout(tid);
      onFailure(err.name === 'AbortError'
        ? new Error('请求超时 (' + (ABORT_TIMEOUT / 1000) + 's)')
        : err);
    }
  }

  function onSuccess(data) {
    heartbeatCount++;
    consecutiveFailures = 0;
    lastHeartbeat = new Date();

    var now = Date.now();
    if (now - lastActivity > IDLE_DELAY) {
      currentInterval = Math.min(STABLE_INTERVAL * 2, 60000);
    } else if (status === 'reconnecting' || status === 'unstable') {
      currentInterval = STABLE_INTERVAL;
    } else {
      currentInterval = STABLE_INTERVAL;
    }

    notifyState('stable');
    schedule(currentInterval);
  }

  function onFailure(err) {
    consecutiveFailures++;

    if (status === 'stable') {
      notifyState('unstable');
      currentInterval = UNSTABLE_INTERVAL;
      schedule(currentInterval);
      return;
    }

    if (status === 'unstable' && consecutiveFailures >= 2) {
      notifyState('reconnecting');
    }

    if (status === 'reconnecting') {
      var delay = Math.min(
        RECONNECT_BASE * Math.pow(2, consecutiveFailures - 2),
        RECONNECT_MAX
      );
      schedule(delay);
    } else {
      schedule(currentInterval);
    }
  }

  // ── public API ──

  window.HearthstoneConnection = {
    start: function () {
      if (active) return;
      active = true;
      schedule(500);
      _bindVisibility();
      _bindActivity();
    },

    stop: function () {
      active = false;
      clearTimeout(timerId);
      notifyState('disconnected');
    },

    getStatus: function () { return status; },
    getHeartbeatCount: function () { return heartbeatCount; },
    getLastHeartbeat: function () { return lastHeartbeat; },
    getCurrentInterval: function () { return currentInterval; },
    getConsecutiveFailures: function () { return consecutiveFailures; },

    onStateChange: function (fn) { stateListeners.push(fn); },
  };

  // ── visibility ──

  function _bindVisibility() {
    document.addEventListener('visibilitychange', function () {
      if (document.hidden) {
        clearTimeout(timerId);
      } else {
        notifyState(consecutiveFailures > 0 ? 'unstable' : 'stable');
        clearTimeout(timerId);
        schedule(300);
      }
    });
  }

  // ── activity ──

  function _bindActivity() {
    var update = function () { lastActivity = Date.now(); };
    ['keydown', 'click', 'input', 'scroll', 'focus'].forEach(function (evt) {
      document.addEventListener(evt, update, { passive: true });
    });
  }
})();
