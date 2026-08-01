/* app.js — 搜索页面
   前端职责：切 & 和空格（保护 "" 和「」边界），发原始字符串给后端。
   卡牌展示使用 CardGrid 瀑布流组件。
   侧栏视图切换与搜索联动。 */

(function() {
  'use strict';

  var input     = document.getElementById('search-input');
  var panel     = document.getElementById('chip-panel');
  var hint      = document.getElementById('empty-hint');
  var status    = document.getElementById('parse-status');
  var searchBtn = document.getElementById('search-btn');
  var cardGrid  = document.getElementById('card-grid');
  var sidebar    = document.getElementById('view-sidebar');
  var sidebarOL  = document.getElementById('sidebar-overlay');
  var sidebarMask= document.getElementById('sidebar-mask');
  var toggleBtn  = document.getElementById('sidebar-toggle');
  var titleEl    = document.getElementById('topbar-view-title');

  var _lastGroups  = null;
  var _gridCtrl    = null;
  var _lastQuery   = null;
  var _activeView  = null;
  var _viewLabel   = null;  // 当前视图的 label（用于 topbar 标题）

  var QUOTES = {
    '"': '"', '\u201c': '\u201d', '\u201d': '\u201c',
    '\u201e': '\u201d', '\u00ab': '\u00bb',
  };

  // ═══════════════════════════════════════════════════════════════════════
  // 侧栏：加载视图树 + 点击跳转
  // ═══════════════════════════════════════════════════════════════════════

  function loadSidebar() {
    fetch('/api/views')
      .then(function(r) { return r.json(); })
      .then(function(data) {
        renderSidebar(data.categories || []);
        // URL ?view= 恢复选中，无参数时默认 all_cards
        var m = window.location.search.match(/[?&]view=([^&]*)/);
        if (m) { selectView(decodeURIComponent(m[1]), false); }
        else { selectView('all_cards', false); }
      });
  }

  function renderSidebar(categories) {
    var html = '';
    for (var ci = 0; ci < categories.length; ci++) {
      var cat = categories[ci];
      html += '<div class="view-sidebar-section">';
      html += '<div class="view-sidebar-cat">' + esc(cat.label) + '</div>';
      var views = cat.views || [];
      for (var vi = 0; vi < views.length; vi++) {
        var v = views[vi];
        html += '<a class="view-sidebar-item" data-view-id="' + esc(v.id)
          + '" title="' + esc(v.description || v.label) + '">'
          + esc(v.label) + '</a>';
      }
      html += '</div>';
    }
    sidebar.innerHTML = html;

    // 点击事件
    sidebar.querySelectorAll('.view-sidebar-item').forEach(function(el) {
      el.addEventListener('click', function() {
        selectView(el.dataset.viewId, true);
      });
    });
  }

  function selectView(viewId, pushState) {
    _activeView = viewId;

    // 找到 view label
    var label = viewId;
    sidebar.querySelectorAll('.view-sidebar-item').forEach(function(el) {
      var active = el.dataset.viewId === viewId;
      el.classList.toggle('active', active);
      if (active) label = el.textContent;
    });
    _viewLabel = label;
    titleEl.textContent = '卡牌浏览器 / ' + label;

    // 关闭抽屉
    closeSidebar();

    if (pushState) {
      var url = '?view=' + encodeURIComponent(viewId);
      if (window.history.pushState) window.history.pushState({view: viewId}, '', url);
    }

    doSearch();
  }

  // ── 抽屉开关 ──

  function openSidebar() { sidebarOL.classList.add('open'); }
  function closeSidebar() { sidebarOL.classList.remove('open'); }

  toggleBtn.addEventListener('click', function() {
    sidebarOL.classList.contains('open') ? closeSidebar() : openSidebar();
  });
  sidebarMask.addEventListener('click', closeSidebar);

  function clearChips() {
    _lastGroups = null;
    panel.innerHTML = '';
    var oldWarn = panel.querySelector('.backend-warnings');
    if (oldWarn) oldWarn.remove();
  }

  // ═══════════════════════════════════════════════════════════════════
  // 切割：& / 空格，保护 "" 和「」内部
  // ═══════════════════════════════════════════════════════════════════

  function splitByTopLevel(text) {
    var groups = [], current = [], buf = '';
    var i = 0, n = text.length;
    while (i < n) {
      var ch = text[i];

      if (QUOTES.hasOwnProperty(ch)) {
        var close = QUOTES[ch]; buf += ch; i++;
        while (i < n) {
          buf += text[i];
          if (text[i] === close) { i++; break; }
          i++;
        }
        continue;
      }

      if (ch === '\u300c') {
        buf += ch; i++;
        while (i < n && text[i] !== '\u300d') { buf += text[i]; i++; }
        if (i < n) { buf += text[i]; i++; }
        continue;
      }

      if (ch === '&') {
        var t = buf.trim(); if (t) current.push(t);
        buf = ''; i++;
        continue;
      }

      if (ch === ' ') {
        var t = buf.trim(); if (t) current.push(t);
        if (current.length > 0) { groups.push(current); current = []; }
        buf = ''; i++;
        while (i < n && text[i] === ' ') i++;
        continue;
      }

      buf += ch; i++;
    }
    var t = buf.trim(); if (t) current.push(t);
    if (current.length > 0) groups.push(current);
    return groups;
  }

  // ═══════════════════════════════════════════════════════════════════
  // 解析 → 渲染 chip
  // ═══════════════════════════════════════════════════════════════════

  function doParse() {
    var q = input.value.trim();
    if (!q) { _lastGroups = []; clearUI(); return; }
    _lastGroups = splitByTopLevel(q);
    hint.style.display = 'none';
    renderChips();
  }

  function clearUI() {
    panel.innerHTML = '';
    if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
    cardGrid.innerHTML = '';
    hint.style.display = '';
    status.textContent = '';
    var oldWarn = panel.querySelector('.backend-warnings');
    if (oldWarn) oldWarn.remove();
  }

  function renderChips() {
    var groups = _lastGroups || [];
    if (groups.length === 0) { panel.innerHTML = ''; hint.style.display = ''; return; }

    var html = '';
    for (var gi = 0; gi < groups.length; gi++) {
      html += '<div class="chip-row" data-row="' + gi + '">';
      html += '<span class="chip-row-num">' + (gi+1) + '</span>';
      for (var ui = 0; ui < groups[gi].length; ui++) {
        if (ui > 0) html += '<span class="chip-and">&amp;</span>';
        html += '<span class="chip" data-row="' + gi + '" data-unit="' + ui + '">'
          + '<span class="chip-value">' + esc(groups[gi][ui]) + '</span>'
          + '<button class="chip-delete" data-action="delete" data-row="' + gi + '" data-unit="' + ui + '">&times;</button>'
          + '</span>';
      }
      html += '<span class="chip-row-add" data-action="add-row" data-after="' + gi + '">+</span>';
      html += '</div>';
    }
    panel.innerHTML = html;
    bindChipEvents();
  }

  // ═══════════════════════════════════════════════════════════════════
  // Chip 交互
  // ═══════════════════════════════════════════════════════════════════

  function bindChipEvents() {
    panel.querySelectorAll('.chip').forEach(function(chip) {
      chip.addEventListener('click', function(e) {
        if (e.target.closest('[data-action]')) return;
        chip.classList.toggle('disabled');
      });
    });
    panel.querySelectorAll('.chip-delete').forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        deleteUnit(+btn.dataset.row, +btn.dataset.unit);
      });
    });
    panel.querySelectorAll('.chip-row-add').forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        input.value = input.value.trimEnd() + ' ';
        input.focus();
        doParse();
      });
    });
    panel.querySelectorAll('.chip-row-num').forEach(function(num) {
      num.addEventListener('click', function(e) { e.stopPropagation(); input.focus(); });
    });
  }

  function deleteUnit(gi, ui) {
    var groups = _lastGroups || [];
    if (gi >= groups.length) return;
    var group = groups[gi];
    if (ui >= group.length) return;
    var raw = group[ui];
    input.value = removeUnitText(input.value, raw, gi, ui, groups);
    doParse();
  }

  function removeUnitText(q, raw, gi, ui, groups) {
    var idx = q.indexOf(raw);
    if (idx < 0) return q.replace(raw, '').replace(/\s+/g, ' ').trim();
    var before = q.slice(0, idx), after = q.slice(idx + raw.length);
    var group = groups[gi];
    if (ui > 0 && ui < group.length-1) after = after.replace(/^\s*&\s*/, '');
    else if (ui > 0) before = before.replace(/\s*&\s*$/, '');
    else if (ui < group.length-1) after = after.replace(/^\s*&\s*/, '');
    if (group.length === 1) { before = before.replace(/\s+$/, ''); after = after.replace(/^\s+/, ''); }
    return (before + ' ' + after).replace(/\s+/g, ' ').trim();
  }

  // ═══════════════════════════════════════════════════════════════════
  // 搜索
  // ═══════════════════════════════════════════════════════════════════

  function getEnabledGroups() {
    var disabledSet = {};
    panel.querySelectorAll('.chip.disabled').forEach(function(chip) {
      disabledSet[chip.dataset.row + ',' + chip.dataset.unit] = true;
    });
    var result = [];
    (_lastGroups || []).forEach(function(group, gi) {
      var enabled = [];
      group.forEach(function(unit, ui) {
        if (!disabledSet[gi + ',' + ui]) enabled.push(unit);
      });
      if (enabled.length > 0) result.push(enabled);
    });
    return result;
  }

  function doSearch() {
    var groups = getEnabledGroups();
    var viewActive = !!_activeView;

    // 既无搜索也无 view → 空状态
    if (!viewActive && !groups.length) {
      if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
      cardGrid.innerHTML = '';
      hint.style.display = '';
      status.textContent = '';
      return;
    }

    hint.style.display = 'none';
    status.textContent = '搜索中…';
    status.className = 'nav-status';

    // 初始化 CardGrid
    if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
    cardGrid.innerHTML = '';

    _gridCtrl = CardGrid.render(cardGrid, {
      pageSize: 50,

      onClick: function(card) {
        openDrawer(card);
      },

      onContextMenu: function(card) {
        window.open('/web/detail/index.html?dbf=' + card.dbf_id, '_blank');
      },

      fetch: function(offset, pageSize) {
        var body = { offset: offset, limit: pageSize };
        if (_activeView) body.view = _activeView;
        if (groups.length) body.or_groups = groups;
        return fetch('/api/cards/search', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        }).then(function(r) {
          if (!r.ok) throw new Error('HTTP ' + r.status);
          return r.json();
        }).then(function(data) {
          // 更新状态栏
          var diag = data.diagnostics || {};
          var parts = [(data.total || 0) + ' 张卡牌'];
          if (data.cards && data.cards.length) {
            parts.push('显示 ' + (offset + 1) + '–' + (offset + data.cards.length));
          }
          if (diag.rejected > 0) parts.push('剔除 ' + diag.rejected + ' 条件');
          status.textContent = parts.join(' · ');
          status.className = 'nav-status' + (diag.rejected > 0 ? ' warn' : '');

          if (diag.warnings) renderBackendWarnings(diag.warnings);

          return { cards: data.cards, total: data.total };
        });
      },

      renderCell: function(card) {
        var imgUrl = '/images/current/' + card.dbf_id + '.webp';
        var name = esc(card.name);
        var dbf = esc(card.dbf_id);
        return '<div class="card-cell-image">'
          + '<img src="' + imgUrl + '" alt="' + name
          + '" loading="lazy"'
          + ' onerror="var s=this.style;s.display=\'none\';var n=this.nextElementSibling;if(n)n.style.display=\'\'">'
          + '<div class="no-img" style="display:none"><div class="no-img-inner">'
          + '<div class="no-img-id">#' + dbf + '</div>'
          + '<div class="no-img-name">' + name + '</div>'
          + '</div></div>'
          + '</div>';
      },

      badges: function() {
        return [];
      },

      onFirstLoad: function(data) {
        if (data.total === 0) {
          cardGrid.innerHTML = '<div style="text-align:center;color:var(--color-text-muted);padding:40px">没有找到匹配的卡牌</div>';
        }
      },

      markerDone: '— 已加载全部 ' + (_gridCtrl ? _gridCtrl.total : '') + ' 张卡牌 —',
      markerMore: '↓ 滚动加载更多 ...',
    });
  }

  function renderBackendWarnings(warnings) {
    var old = panel.querySelector('.backend-warnings');
    if (old) old.remove();
    if (!warnings.length) return;
    var div = document.createElement('div');
    div.className = 'backend-warnings';
    var html = warnings.map(function(w) {
      return '<span class="backend-warn-item">第' + (w.group_idx+1) + '组第' + (w.unit_idx+1) + '项: ' + esc(w.reason) + '</span>';
    }).join('');
    div.innerHTML = html;
    panel.appendChild(div);
  }

  // ═══════════════════════════════════════════════════════════════════
  // 初始化
  // ═══════════════════════════════════════════════════════════════════

  input.addEventListener('input', doParse);
  input.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') { e.preventDefault(); doSearch(); }
  });
  searchBtn.addEventListener('click', doSearch);

  // 浏览器前进/后退
  window.addEventListener('popstate', function(e) {
    if (e.state && e.state.view) {
      selectView(e.state.view, false);
    } else {
      _activeView = null;
      _viewLabel = null;
      titleEl.textContent = '卡牌浏览器';
      sidebar.querySelectorAll('.view-sidebar-item').forEach(function(el) { el.classList.remove('active'); });
      input.value = '';
      clearChips();
      if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
      cardGrid.innerHTML = '';
      hint.style.display = '';
      status.textContent = '';
    }
  });

  function readURL() {
    var m = window.location.search.match(/[?&]q=([^&]*)/);
    return m ? decodeURIComponent(m[1]) : '';
  }
  var q0 = readURL();
  if (q0) { input.value = q0; doParse(); }

  // 初始化侧栏
  loadSidebar();

  // ═══════════════════════════════════════════════════════════════════
  // Drawer
  // ═══════════════════════════════════════════════════════════════════

  function openDrawer(card) {
    var drawer = document.getElementById('card-drawer');
    var container = document.getElementById('card-drawer-content');
    CardDetail.render(container, card.dbf_id);
    drawer.classList.add('open');
  }

  window._closeDrawer = function() {
    var drawer = document.getElementById('card-drawer');
    if (drawer) {
      var container = document.getElementById('card-drawer-content');
      if (container) CardDetail.clear(container);
      drawer.classList.remove('open');
    }
  };

  function esc(s) { var d = document.createElement('div'); d.textContent = String(s ?? ''); return d.innerHTML; }
})();
