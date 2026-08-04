/** Shared card detail drawer — open/close with CardDetail.render inside. */
var CardDrawer = (function() {
  var overlay, drawer, content, title, closeBtn;
  var _defaultTab;
  var _initialized = false;

  function init(config) {
    if (_initialized) return;
    config = config || {};
    _defaultTab = config.defaultTab;
    overlay = document.getElementById('drawer-overlay');
    drawer = document.getElementById('drawer');
    content = document.getElementById('drawer-content');
    title = document.getElementById('drawer-title');
    closeBtn = document.getElementById('drawer-close-btn');

    if (closeBtn) closeBtn.addEventListener('click', close);
    if (overlay) overlay.addEventListener('click', close);

    document.addEventListener('keydown', function(e) {
      if (e.key === 'Escape' && drawer && drawer.classList.contains('open')) close();
    });

    window.addEventListener('mousedown', function(e) {
      if ((e.button === 3 || e.button === 4) && drawer && drawer.classList.contains('open')) {
        e.preventDefault();
      }
    }, {capture: true, passive: false});

    window.addEventListener('mouseup', function(e) {
      if ((e.button === 3 || e.button === 4) && drawer && drawer.classList.contains('open')) {
        e.preventDefault();
        close();
      }
    }, {capture: true, passive: false});

    _initialized = true;
  }

  function open(dbfId, versionId) {
    if (!_initialized) init();
    if (title) title.textContent = '#' + dbfId;
    if (overlay) overlay.classList.add('open');
    if (drawer) drawer.classList.add('open');
    var opts = {};
    if (_defaultTab) opts.defaultTab = _defaultTab;
    if (versionId) opts.versionId = versionId;
    CardDetail.render(content, dbfId, opts);
  }

  function close() {
    if (overlay) overlay.classList.remove('open');
    if (drawer) drawer.classList.remove('open');
    if (content) CardDetail.clear(content);
  }

  return { init: init, open: open, close: close };
})();
