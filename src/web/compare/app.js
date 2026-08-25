/* app.js — 版本对比页主控。
   复用 chips.js（搜索切分 + chip）与 card_grid.js（瀑布流）。
   差异：from/to 双版本选择器 + 分桶徽章 + removed 全灰 + 并排新旧图 + 表格变化摘要。 */

(function() {
  'use strict';

  var HS = window.HSCards = window.HSCards || {};

  // ── DOM 引用 ──
  HS.el = HS.el || {};
  HS.el.input    = document.getElementById('search-input');
  HS.el.panel    = document.getElementById('chip-panel');
  HS.el.hint     = document.getElementById('empty-hint');
  HS.el.status   = document.getElementById('parse-status');
  HS.el.searchBtn = document.getElementById('search-btn');
  HS.el.cardGrid = document.getElementById('card-grid');
  HS.el.modeToggle = document.getElementById('mode-toggle');
  HS.el.fromInput = document.getElementById('from-input');
  HS.el.toInput   = document.getElementById('to-input');
  HS.el.fromDropdown = document.getElementById('from-dropdown');
  HS.el.toDropdown   = document.getElementById('to-dropdown');
  HS.el.sidebar    = document.getElementById('view-sidebar');
  HS.el.sidebarOL  = document.getElementById('sidebar-overlay');
  HS.el.sidebarMask= document.getElementById('sidebar-mask');
  HS.el.toggleBtn  = document.getElementById('sidebar-toggle');
  HS.el.titleEl    = document.getElementById('topbar-view-title');

  // ── 状态 ──
  HS.versions = [];
  HS.fromId = null;
  HS.toId = null;
  HS.imageVersion = '';
  HS.isTable = false;
  HS.gridCtrl = null;
  HS.lastGroups = null;
  HS.activeView = null;
  HS.viewLabel = null;

  var BUCKET_LABEL = { added: '新增', removed: '移除', modified: '修改', unchanged: '不变' };
  var BUCKET_CLS   = { added: 'added', removed: 'removed', modified: 'modified', unchanged: 'unchanged' };

  function imgUrl(dir, dbf, suffix) {
    var v = HS.imageVersion ? '?v=' + HS.imageVersion : '';
    return '/images/' + dir + '/' + dbf + (suffix || '') + '.webp' + v;
  }

  function isLatestPair() {
    return HS.versions.length >= 2
      && HS.fromId === HS.versions[1].id
      && HS.toId === HS.versions[0].id;
  }

  function updateModeToggle() {
    var latest = isLatestPair();
    if (!latest) {
      HS.isTable = true;
      HS.el.modeToggle.disabled = true;
      HS.el.modeToggle.textContent = '表格';
      HS.el.modeToggle.title = '更早历史对比仅支持表格模式';
    } else {
      HS.el.modeToggle.disabled = false;
      HS.el.modeToggle.textContent = HS.isTable ? '卡图' : '表格';
      HS.el.modeToggle.title = '切换视图模式';
    }
  }

  // ═══════════════════════════════════════════════════════════════════
  // 版本选择器
  // ═══════════════════════════════════════════════════════════════════

  function makeVersionPicker(input, dropdown, isFrom) {
    var matches = [], activeIdx = -1;

    function candidates() {
      return HS.versions.filter(function(v) {
        if (isFrom) return HS.toId == null || v.id < HS.toId;
        return HS.fromId == null || v.id > HS.fromId;
      });
    }

    function filter() {
      var q = input.value.trim().toLowerCase();
      if (!q) { dropdown.classList.remove('show'); return; }
      matches = candidates().filter(function(v) {
        return v.name.toLowerCase().indexOf(q) === 0;
      }).slice(0, 8);
      activeIdx = 0;
      render();
    }

    function render() {
      if (!matches.length) {
        dropdown.innerHTML = '<div style="padding:6px 10px;font-size:var(--text-xs);color:var(--color-text-muted);text-align:center;">无匹配版本</div>';
      } else {
        var h = '';
        for (var i = 0; i < matches.length; i++) {
          var cls = i === activeIdx ? 'ac-dropdown-item active' : 'ac-dropdown-item';
          h += '<div class="' + cls + '" data-id="' + matches[i].id + '" data-name="' + esc(matches[i].name) + '">'
            + '<span class="ac-name">' + esc(matches[i].name) + '</span></div>';
        }
        dropdown.innerHTML = h;
      }
      dropdown.classList.add('show');
    }

    function select(v) {
      if (isFrom) HS.fromId = v.id; else HS.toId = v.id;
      input.value = v.name;
      dropdown.classList.remove('show');
      matches = []; activeIdx = -1;
      updateModeToggle();
      HS.doSearch();
    }

    input.addEventListener('input', filter);
    input.addEventListener('focus', filter);
    input.addEventListener('keydown', function(e) {
      if (!dropdown.classList.contains('show')) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); activeIdx = (activeIdx + 1) % matches.length; render(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); activeIdx = (activeIdx - 1 + matches.length) % matches.length; render(); }
      else if (e.key === 'Enter' || e.key === 'Tab') {
        e.preventDefault();
        var idx = activeIdx >= 0 ? activeIdx : 0;
        if (idx < matches.length) select(matches[idx]);
      }
      else if (e.key === 'Escape') { dropdown.classList.remove('show'); input.blur(); }
    });
    input.addEventListener('blur', function() {
      setTimeout(function() { dropdown.classList.remove('show'); }, 150);
    });
    dropdown.addEventListener('mousedown', function(e) {
      e.preventDefault();
      var item = e.target.closest('.ac-dropdown-item');
      if (!item) return;
      select({ id: parseInt(item.dataset.id), name: item.dataset.name });
    });
  }

  // ═══════════════════════════════════════════════════════════════════
  // 搜索
  // ═══════════════════════════════════════════════════════════════════

  function fetchCompare(offset, limit, format) {
    var groups = HS.getEnabledGroups();
    var body = { from: HS.fromId, to: HS.toId, offset: offset, limit: limit, format: format };
    if (HS.activeView) body.view = HS.activeView;
    if (groups.length) body.or_groups = groups;
    return fetch('/api/cards/compare', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(function(r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    });
  }

  HS.doSearch = function() {
    if (HS.fromId == null || HS.toId == null) {
      HS.el.hint.style.display = '';
      return;
    }
    HS.el.hint.style.display = 'none';
    updateModeToggle();

    if (HS.isTable) { renderTable(); return; }
    renderGrid();
  };

  // ═══════════════════════════════════════════════════════════════════
  // 侧栏视图
  // ═══════════════════════════════════════════════════════════════════

  function loadSidebar() {
    fetch('/api/views')
      .then(function(r) { return r.json(); })
      .then(function(data) {
        renderSidebar(data.categories || []);
        selectView('all_cards', false);
      });
  }

  function renderSidebar(categories) {
    var sb = HS.el.sidebar;
    var html = '';
    var viewMap = {};
    for (var ci = 0; ci < categories.length; ci++) {
      var cat = categories[ci];
      html += '<div class="view-sidebar-section">';
      html += '<div class="view-sidebar-cat">' + esc(cat.label) + '</div>';
      var views = cat.views || [];
      for (var vi = 0; vi < views.length; vi++) {
        var v = views[vi];
        viewMap[v.id] = v;
        html += '<a class="view-sidebar-item" data-view-id="' + esc(v.id)
          + '" title="' + esc(v.description || v.label) + '">'
          + esc(v.label) + '</a>';
      }
      html += '</div>';
    }
    sb.innerHTML = html;
    sb._viewMap = viewMap;

    sb.querySelectorAll('.view-sidebar-item').forEach(function(el) {
      el.addEventListener('click', function() {
        selectView(el.dataset.viewId, true);
      });
    });
  }

  function selectView(viewId, pushState) {
    HS.activeView = viewId;

    var sb = HS.el.sidebar;
    var label = viewId;
    sb.querySelectorAll('.view-sidebar-item').forEach(function(el) {
      var active = el.dataset.viewId === viewId;
      el.classList.toggle('active', active);
      if (active) label = el.textContent;
    });

    HS.viewLabel = label;
    HS.el.titleEl.textContent = '版本对比 / ' + label;

    closeSidebar();

    if (pushState) {
      var url = '?view=' + encodeURIComponent(viewId);
      if (window.history.pushState) window.history.pushState({view: viewId}, '', url);
    }

    if (HS.doSearch) HS.doSearch();
  }

  function openSidebar() { HS.el.sidebarOL.classList.add('open'); }
  function closeSidebar() { HS.el.sidebarOL.classList.remove('open'); }

  function initSidebarEvents() {
    HS.el.toggleBtn.addEventListener('click', function() {
      HS.el.sidebarOL.classList.contains('open') ? closeSidebar() : openSidebar();
    });
    HS.el.sidebarMask.addEventListener('click', closeSidebar);
  }

  // ═══════════════════════════════════════════════════════════════════
  // 瀑布流
  // ═══════════════════════════════════════════════════════════════════

  function noImgFallback(dbf, name) {
    return '<div class="no-img" style="display:none"><div class="no-img-inner">'
      + '<div class="no-img-id">#' + dbf + '</div>'
      + '<div class="no-img-name">' + name + '</div>'
      + '</div></div>';
  }

  function cardImg(dir, dbf, name, label) {
    var onError = ' onerror="var s=this.style;s.display=\'none\';var n=this.nextElementSibling;if(n)n.style.display=\'\'"';
    var badge = '';
    if (label) {
      var cls = label === '新' ? 'new' : 'old';
      badge = '<span class="pair-badge pair-badge-' + cls + '">' + label + '</span>';
    }
    return '<div class="card-cell-image">'
      + '<img src="' + imgUrl(dir, dbf) + '" alt="' + name + '" loading="lazy"' + onError + '>'
      + noImgFallback(dbf, name)
      + badge
      + '</div>';
  }

  function renderGrid() {
    if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
    HS.el.cardGrid.style.display = '';
    HS.el.cardGrid.innerHTML = '';

    HS.gridCtrl = CardGrid.render(HS.el.cardGrid, {
      pageSize: 50,
      fetch: function(offset, pageSize) {
        return fetchCompare(offset, pageSize, 'grid').then(function(data) {
          var parts = [(data.total || 0) + ' 张卡牌'];
          if (data.buckets) {
            parts.push('增 ' + data.buckets.added + ' · 删 ' + data.buckets.removed
              + ' · 改 ' + data.buckets.modified + ' · 不变 ' + data.buckets.unchanged);
          }
          HS.el.status.textContent = parts.join(' · ');
          HS.el.status.className = 'nav-status';
          return { cards: data.cards, total: data.total };
        });
      },
      badges: function(card) {
        var badges = [];
        if (card.diff != null) {
          badges.push({ text: '新', cls: 'pair-badge-new' });
        }
        badges.push({ text: BUCKET_LABEL[card.bucket] || card.bucket, cls: 'bucket-' + BUCKET_CLS[card.bucket] });
        return badges;
      },
      group: function(card, index, prev) {
        if (prev && prev.bucket !== card.bucket) {
          var label = BUCKET_LABEL[card.bucket] || card.bucket;
          return '<div class="bucket-sep"><span class="bucket-sep-label">' + esc(label) + '</span></div>';
        }
        return '';
      },
      renderCell: function(card) {
        var dbf = card.dbf_id;
        var name = esc(card.name || '');
        var hasDiff = card.diff != null;
        var isRemoved = card.bucket === 'removed';

        if (hasDiff) {
          var cls = isRemoved ? 'diff-pair grayscale' : 'diff-pair';
          return '<div class="' + cls + '">'
            + cardImg('previous', dbf, name, '旧')
            + cardImg('current', dbf, name)
            + '</div>';
        }
        if (card.bucket === 'added') {
          return cardImg('current', dbf, name);
        }
        if (card.bucket === 'unchanged') {
          return cardImg('current', dbf, name);
        }
        return '<div class="grayscale">' + cardImg('previous', dbf, name) + '</div>';
      },
      onFirstLoad: function(data) {
        if (data.total === 0) {
          HS.el.cardGrid.innerHTML = '<div style="text-align:center;color:var(--color-text-muted);padding:40px">两个版本间没有卡牌</div>';
        }
      },
      markerDone: '— 已加载全部 —',
      markerMore: '↓ 滚动加载更多 ...',
    });
  }

  // ═══════════════════════════════════════════════════════════════════
  // 表格
  // ═══════════════════════════════════════════════════════════════════

  function renderTable() {
    if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
    HS.el.cardGrid.innerHTML = '';
    HS.el.cardGrid.style.display = 'block';

    fetchCompare(0, 200, 'table').then(function(data) {
      var td = data.table;
      if (!td) {
        HS.el.status.textContent = '表格数据加载失败';
        HS.el.status.className = 'nav-status error';
        return;
      }
      HS.el.status.textContent = (data.total || 0) + ' 张卡牌';
      HS.el.status.className = 'nav-status';

      var h = '<table class="card-table"><thead><tr>';
      for (var i = 0; i < td.columns.length; i++) {
        var col = td.columns[i];
        var style = '';
        if (col.width) style += 'width:' + col.width + ';';
        if (col.align) style += 'text-align:' + col.align + ';';
        if (col.split) {
          h += '<th colspan="2" style="' + style + '">' + esc(col.label || col.key) + '</th>';
        } else {
          h += '<th style="' + style + '">' + esc(col.label || col.key) + '</th>';
        }
      }
      h += '</tr></thead><tbody>';
      for (var j = 0; j < td.rows.length; j++) {
        h += renderCompareRow(td.columns, td.rows[j]);
      }
      h += '</tbody></table>';
      HS.el.cardGrid.innerHTML = h;
    }).catch(function(err) {
      HS.el.status.textContent = '加载失败: ' + err.message;
      HS.el.status.className = 'nav-status error';
    });
  }

  function renderCompareRow(columns, row) {
    var dbfId = row.dbf_id != null ? row.dbf_id : '';
    var h = '<tr data-dbf-id="' + dbfId + '">';
    for (var i = 0; i < columns.length; i++) {
      var col = columns[i];
      var val = row[col.key];
      if (col.split) {
        var fromHtml = (val && val.from) ? val.from : '';
        var toHtml = (val && val.to) ? val.to : '';
        h += '<td class="chip-cell chip-from">' + fromHtml + '</td>';
        h += '<td class="chip-cell chip-to">' + toHtml + '</td>';
      } else if (col.html) {
        h += '<td>' + (val != null ? String(val) : '') + '</td>';
      } else {
        h += '<td>' + esc(val != null ? String(val) : '') + '</td>';
      }
    }
    h += '</tr>';
    return h;
  }

  // ═══════════════════════════════════════════════════════════════════
  // 初始化
  // ═══════════════════════════════════════════════════════════════════

  function init() {
    HS.el.input.addEventListener('input', HS.doParse);
    HS.el.input.addEventListener('keydown', function(e) {
      if (e.key === 'Enter') { e.preventDefault(); HS.doSearch(); }
    });
    HS.el.searchBtn.addEventListener('click', HS.doSearch);

    HS.el.modeToggle.addEventListener('click', function() {
      HS.isTable = !HS.isTable;
      updateModeToggle();
      HS.doSearch();
    });

    // 侧栏视图
    initSidebarEvents();
    loadSidebar();

    makeVersionPicker(HS.el.fromInput, HS.el.fromDropdown, true);
    makeVersionPicker(HS.el.toInput, HS.el.toDropdown, false);

    fetch('/api/versions')
      .then(function(r) { return r.json(); })
      .then(function(data) {
        HS.versions = data.versions || [];
        if (HS.versions.length >= 2) {
          HS.fromId = HS.versions[1].id;
          HS.toId = HS.versions[0].id;
          HS.el.fromInput.value = HS.versions[1].name;
          HS.el.toInput.value = HS.versions[0].name;
          HS.imageVersion = HS.versions[0].name;
          updateModeToggle();
          HS.doSearch();
        } else {
          HS.el.hint.style.display = '';
          HS.el.hint.innerHTML = '<div class="empty-hint-title">暂无上一版本可对比</div>';
        }
      });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
