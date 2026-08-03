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
  var modeToggle = document.getElementById('view-mode-toggle');
  var orderPanel = document.getElementById('order-panel');
  var orderChips = document.getElementById('order-chips');
  var orderAddBtn = document.getElementById('order-add-btn');
  var orderInput = document.getElementById('order-input');
  var versionAcInput = document.getElementById('version-ac-input');
  var versionAcDropdown = document.getElementById('version-ac-dropdown');

  var _searchAC = null;  // SearchAutocomplete 实例
  var _versionId = null; // 当前选中版本（null=最新）
  var _versions = [];    // 缓存版本列表 [{id, name}]
  var _lastGroups  = null;
  var _gridCtrl    = null;
  var _lastQuery   = null;
  var _activeView  = null;
  var _viewLabel   = null;  // 当前视图的 label（用于 topbar 标题）
  var _isTable      = false; // 当前视图是否走表格模式
  var _viewHasTable = false; // 当前视图是否支持表格
  var _tableOffset = 0;
  var _tableTotal  = 0;
  var _tableLoading = false;
  var _tableColumns = null;
  var _orderFields   = []; // [{text: "费用", desc: false}, ...]
  var _orderDragging = -1; // 拖拽中 chip 的 index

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
    sidebar.innerHTML = html;
    sidebar._viewMap = viewMap;

    // 点击事件
    sidebar.querySelectorAll('.view-sidebar-item').forEach(function(el) {
      el.addEventListener('click', function() {
        selectView(el.dataset.viewId, true);
      });
    });
  }

  function selectView(viewId, pushState) {
    _activeView = viewId;

    // 找到 view label + 判断是否表格模式
    var label = viewId;
    sidebar.querySelectorAll('.view-sidebar-item').forEach(function(el) {
      var active = el.dataset.viewId === viewId;
      el.classList.toggle('active', active);
      if (active) label = el.textContent;
    });

    var vcfg = sidebar._viewMap && sidebar._viewMap[viewId];
    var hasTable = !!(vcfg && vcfg.table_view);
    _viewHasTable = hasTable;
    _isTable = false;
    if (hasTable) {
      modeToggle.style.display = '';
      modeToggle.textContent = '表格';
    } else {
      modeToggle.style.display = 'none';
    }

    // 应用视图默认排序
    if (vcfg && vcfg.order_by && vcfg.order_by.length) {
      _orderFields = vcfg.order_by.map(function(o) {
        return {text: o.text, desc: o.desc};
      });
    } else {
      _orderFields = [];
    }
    // 去掉已有的 dbf_id，统一在末尾追加
    _orderFields = _orderFields.filter(function(f) { return f.text !== 'dbf_id'; });
    _orderFields.push({text: 'dbf_id', desc: false});
    renderOrderChips();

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

    // ── 表格模式 ──
    if (_isTable) {
      if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
      cardGrid.innerHTML = '';
      _tableOffset = 0;
      loadTablePage();
      return;
    }

    // 初始化 CardGrid
    if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
    cardGrid.style.display = '';
    cardGrid.innerHTML = '';

    var vcfg = sidebar._viewMap && sidebar._viewMap[_activeView];
    cardGrid.classList.toggle('card-grid-hero', !!(vcfg && vcfg.render === 'hero'));
    cardGrid.classList.toggle('card-grid-triple', !!(vcfg && vcfg.render === 'triple'));

    _gridCtrl = CardGrid.render(cardGrid, {
      pageSize: 50,

      onClick: function(card) {
        CardDrawer.open(card.dbf_id);
      },

      onContextMenu: function(card) {
        window.open('/web/detail/index.html?dbf=' + card.dbf_id, '_blank');
      },

      fetch: function(offset, pageSize) {
        var body = { offset: offset, limit: pageSize };
        if (_activeView) body.view = _activeView;
        if (_viewHasTable) body.format = 'grid';
        if (groups.length) body.or_groups = groups;
        if (_orderFields.length) body.order_by = _orderFields;
        if (_versionId) body.version_id = _versionId;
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
        var vcfg = sidebar._viewMap && sidebar._viewMap[_activeView];
        var name = esc(card.name);
        var dbf = esc(card.dbf_id);
        var imgOnError = ' onerror="var s=this.style;s.display=\'none\';var n=this.nextElementSibling;if(n)n.style.display=\'\'"';
        var noImgFallback = '<div class="no-img" style="display:none"><div class="no-img-inner">'
          + '<div class="no-img-id">#' + dbf + '</div>'
          + '<div class="no-img-name">' + name + '</div>'
          + '</div></div>';

        if (vcfg && vcfg.render === 'hero') {
          var hh = '<div class="card-cell-image">'
            + '<img src="/images/current/' + card.dbf_id + '_hero.webp" alt="' + name + '" loading="lazy"' + imgOnError + '>'
            + noImgFallback;
          if (card.hero_power_dbf_id) {
            hh += '<img class="card-cell-hero-power" src="/images/current/' + card.hero_power_dbf_id + '.webp" alt="" loading="lazy">';
          }
          return hh + '</div>';
        }

        if (vcfg && vcfg.render === 'triple') {
          var td = card.triple_dbf_id ? esc(card.triple_dbf_id) : '';
          return '<div class="card-cell-image card-cell-triple">'
            + '<div class="triple-base">'
            + '<img src="/images/current/' + dbf + '.webp" alt="' + name + '" loading="lazy"' + imgOnError + '>'
            + '<div class="no-img" style="display:none"><div class="no-img-inner">'
            + '<div class="no-img-id">#' + dbf + '</div>'
            + '<div class="no-img-name">' + name + '</div>'
            + '</div></div></div>'
            + (td
              ? '<div class="triple-golden">'
                + '<img src="/images/current/' + td + '.webp" alt="' + name + ' 金" loading="lazy"'
                + ' onerror="this.style.display=\'none\'">'
                + '</div>'
              : '')
            + '</div>';
        }

        return '<div class="card-cell-image">'
          + '<img src="/images/current/' + card.dbf_id + '.webp" alt="' + name + '" loading="lazy"' + imgOnError + '>'
          + noImgFallback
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

  // ═══════════════════════════════════════════════════════════════════
  // 表格渲染
  // ═══════════════════════════════════════════════════════════════════

  function loadTablePage() {
    if (_tableLoading) return;
    if (_tableOffset >= _tableTotal && _tableOffset > 0) return;
    _tableLoading = true;

    var groups = getEnabledGroups();
    var body = { offset: _tableOffset, limit: 50 };
    if (_activeView) body.view = _activeView;
    if (groups.length) body.or_groups = groups;
    if (_orderFields.length) body.order_by = _orderFields;
    if (_versionId) body.version_id = _versionId;

    fetch('/api/cards/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(body),
    }).then(function(r) {
      if (!r.ok) throw new Error('HTTP ' + r.status);
      return r.json();
    }).then(function(data) {
      var tableData = data.table;
      if (!tableData) {
        status.textContent = '表格数据加载失败';
        status.className = 'nav-status error';
        _tableLoading = false;
        return;
      }

      _tableTotal = data.total || 0;

      if (_tableOffset === 0) {
        _tableColumns = tableData.columns;
        cardGrid.style.display = 'block';
        cardGrid.innerHTML = renderTable(_tableColumns, tableData.rows);
        _updateSticky();
        _setupTableScroll();
        _setupTableClick();
      } else {
        appendTableRows(tableData.rows);
      }

      _tableOffset += tableData.rows.length;

      var diag = data.diagnostics || {};
      status.textContent = _tableTotal + ' 张卡牌 · 已加载 ' + _tableOffset;
      status.className = 'nav-status' + (diag.rejected > 0 ? ' warn' : '');
      if (diag.warnings) renderBackendWarnings(diag.warnings);
      _tableLoading = false;
    }).catch(function(err) {
      status.textContent = '加载失败: ' + err.message;
      status.className = 'nav-status error';
      _tableLoading = false;
    });
  }

  function renderTable(columns, rows) {
    var h = '<table class="card-table"><thead><tr>';
    for (var i = 0; i < columns.length; i++) {
      var col = columns[i];
      var style = '';
      if (col.width) style += 'width:' + col.width + ';';
      if (col.align) style += 'text-align:' + col.align + ';';
      h += '<th style="' + style + '">' + esc(col.label || col.key) + '</th>';
    }
    h += '</tr></thead><tbody>';
    for (var j = 0; j < rows.length; j++) {
      h += _renderTableRow(columns, rows[j]);
    }
    h += '</tbody></table>';
    return h;
  }

  function appendTableRows(rows) {
    var tbody = cardGrid.querySelector('.card-table tbody');
    if (!tbody) return;
    var h = '';
    for (var j = 0; j < rows.length; j++) {
      h += _renderTableRow(_tableColumns, rows[j]);
    }
    tbody.insertAdjacentHTML('beforeend', h);
    _updateSticky();
  }

  function _updateSticky() {
    var thead = document.querySelector('.card-table thead');
    if (!thead) return;
    var sh = document.querySelector('.search-header');
    var shH = sh ? sh.offsetHeight : 0;
    thead.style.top = (40 + shH) + 'px';
  }

  function _setupTableScroll() {
    var ticking = false;
    function onScroll() {
      if (_tableOffset >= _tableTotal) {
        window.removeEventListener('scroll', onScroll);
        return;
      }
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function() {
        ticking = false;
        var tbody = cardGrid.querySelector('.card-table tbody');
        if (!tbody) return;
        var lastRow = tbody.lastElementChild;
        if (!lastRow) return;
        var rect = lastRow.getBoundingClientRect();
        if (rect.bottom < window.innerHeight + 400) {
          loadTablePage();
        }
      });
    }
    window.addEventListener('scroll', onScroll);
  }

  function _setupTableClick() {
    // 事件委托——左键抽屉右键新标签
    cardGrid.addEventListener('click', function(e) {
      var tr = e.target.closest('.card-table tr[data-dbf-id]');
      if (!tr) return;
      var dbfId = +tr.dataset.dbfId;
      if (!dbfId) return;
      CardDrawer.open(dbfId);
    });
    cardGrid.addEventListener('contextmenu', function(e) {
      var tr = e.target.closest('.card-table tr[data-dbf-id]');
      if (!tr) return;
      e.preventDefault();
      var dbfId = +tr.dataset.dbfId;
      if (!dbfId) return;
      window.open('/web/detail/index.html?dbf=' + dbfId, '_blank');
    });
  }

  function _renderTableRow(columns, row) {
    var dbfId = row.dbf_id != null ? row.dbf_id : '';
    var h = '<tr data-dbf-id="' + dbfId + '">';
    // 按当前表格的列顺序渲染
    var cols = columns || [];
    if (!cols.length) {
      for (var k in row) {
        var v = row[k];
        h += '<td>' + esc(v != null ? String(v) : '') + '</td>';
      }
    } else {
      for (var i = 0; i < cols.length; i++) {
        var val = row[cols[i].key];
        if (cols[i].html) {
          h += '<td>' + (val != null ? String(val) : '') + '</td>';
        } else {
          h += '<td>' + esc(val != null ? String(val) : '') + '</td>';
        }
      }
    }
    h += '</tr>';
    return h;
  }

  // ═══════════════════════════════════════════════════════════════════
  // 排序面板
  // ═══════════════════════════════════════════════════════════════════

  function renderOrderChips() {
    orderChips.innerHTML = '';
    var hasChips = _orderFields.length > 0;

    for (var i = 0; i < _orderFields.length; i++) {
      var of = _orderFields[i];
      var chip = document.createElement('span');
      var isDbfId = of.text === 'dbf_id';
      chip.className = 'order-chip' + (isDbfId ? ' order-chip-locked' : '');
      chip.dataset.index = i;

      chip.draggable = true;
      chip.addEventListener('dragstart', function(e) {
        _orderDragging = +this.dataset.index;
        this.classList.add('dragging');
        e.dataTransfer.effectAllowed = 'move';
      });
      chip.addEventListener('dragend', function(e) {
        this.classList.remove('dragging');
        _orderDragging = -1;
        orderChips.querySelectorAll('.drag-over').forEach(function(el) { el.classList.remove('drag-over'); });
      });
      chip.addEventListener('dragover', function(e) {
        e.preventDefault();
        e.dataTransfer.dropEffect = 'move';
        this.classList.add('drag-over');
      });
      chip.addEventListener('dragleave', function(e) {
        this.classList.remove('drag-over');
      });
      chip.addEventListener('drop', function(e) {
        e.preventDefault();
        this.classList.remove('drag-over');
        var from = _orderDragging;
        var to = +this.dataset.index;
        if (from >= 0 && from !== to) {
          var item = _orderFields.splice(from, 1)[0];
          _orderFields.splice(to, 0, item);
          renderOrderChips();
        }
      });

      // 点击 chip 主体切换方向
      chip.addEventListener('click', function(e) {
        _orderFields[+this.dataset.index].desc = !_orderFields[+this.dataset.index].desc;
        renderOrderChips();
      });

      // 方向切换（dbf_id 固定 ASC）
      var dirEl = document.createElement('span');
      dirEl.className = 'order-chip-dir';
      if (isDbfId) {
        dirEl.textContent = '\u2191';
        dirEl.title = '升序 (固定)';
      } else {
        dirEl.textContent = of.desc ? '\u2193' : '\u2191';
        dirEl.title = of.desc ? '降序 (点击切换为升序)' : '升序 (点击切换为降序)';
        dirEl.addEventListener('click', function(e) {
          e.stopPropagation();
          _orderFields[+this.parentNode.dataset.index].desc = !_orderFields[+this.parentNode.dataset.index].desc;
          renderOrderChips();
        });
      }

      chip.innerHTML = '<span class="order-chip-field">' + esc(of.text) + '</span>';
      chip.appendChild(dirEl);

      // 删除（dbf_id 不可删）
      if (!isDbfId) {
        var delBtn = document.createElement('button');
        delBtn.className = 'order-chip-delete';
        delBtn.innerHTML = '&times;';
        delBtn.addEventListener('click', function(e) {
          e.stopPropagation();
          _orderFields.splice(+this.parentNode.dataset.index, 1);
        renderOrderChips();
      });
      chip.appendChild(delBtn);
    }

      orderChips.appendChild(chip);
    }

    // 有 chip 时显示"排序:"标签
    var labelEl = orderPanel.querySelector('.order-label');
    if (labelEl) labelEl.style.display = hasChips ? '' : 'none';

    _setOrderInputVisible(false);
  }

  function _setOrderInputVisible(visible) {
    if (visible) {
      orderAddBtn.style.display = 'none';
      orderInput.style.display = '';
      orderInput.value = '';
      orderInput.focus();
    } else {
      orderAddBtn.style.display = '';
      orderInput.style.display = 'none';
      orderInput.value = '';
    }
  }

  orderAddBtn.addEventListener('click', function() {
    _setOrderInputVisible(true);
  });

  orderInput.addEventListener('keydown', function(e) {
    if (e.key === 'Escape') {
      _setOrderInputVisible(false);
      return;
    }
    if (e.key === 'Enter') {
      e.preventDefault();
      var text = orderInput.value.trim();
      if (text) {
        _orderFields.push({text: text, desc: false});
        renderOrderChips();
      } else {
        _setOrderInputVisible(false);
      }
    }
  });

  orderInput.addEventListener('blur', function() {
    // 延迟处理，让 + 按钮的 click 可能先触发
    setTimeout(function() {
      var text = orderInput.value.trim();
      if (text) {
        _orderFields.push({text: text, desc: false});
        renderOrderChips();
      } else {
        _setOrderInputVisible(false);
      }
    }, 100);
  });

  function renderBackendWarnings(warnings) {
    var old = panel.querySelector('.backend-warnings');
    if (old) old.remove();
    if (!warnings.length) return;
    var div = document.createElement('div');
    div.className = 'backend-warnings';
    var html = warnings.map(function(w) {
      var prefix = '';
      if (w.group_idx != null) {
        prefix = '第' + (w.group_idx+1) + '组第' + (w.unit_idx+1) + '项: ';
      }
      return '<span class="backend-warn-item">' + prefix + esc(w.reason) + '</span>';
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

  // 视图模式切换
  modeToggle.addEventListener('click', function() {
    _isTable = !_isTable;
    modeToggle.textContent = _isTable ? '卡图' : '表格';
    // 重置并重新查询
    if (_gridCtrl) { _gridCtrl.clear(); _gridCtrl = null; }
    _tableOffset = 0;
    _tableTotal = 0;
    _tableLoading = false;
    cardGrid.style.display = '';
    cardGrid.innerHTML = '';
    doSearch();
  });

  window.addEventListener('resize', _updateSticky);

  // 初始化侧栏
  loadSidebar();

  // ── 版本选择器（本地前缀匹配） ──
  (function() {
    var matches = [], activeIdx = -1;

    function filter() {
      var q = versionAcInput.value.trim().toLowerCase();
      if (!q) { versionAcDropdown.classList.remove('show'); return; }
      matches = [];
      for (var i = 0; i < _versions.length; i++) {
        if (_versions[i].name.toLowerCase().indexOf(q) === 0) matches.push(_versions[i]);
        if (matches.length >= 8) break;
      }
      activeIdx = 0;
      render();
    }
    function render() {
      if (!matches.length) {
        versionAcDropdown.innerHTML = '<div style="padding:6px 10px;font-size:var(--text-xs);color:var(--color-text-muted);text-align:center;">无匹配版本</div>';
      } else {
        var html = '';
        for (var i = 0; i < matches.length; i++) {
          var v = matches[i], cls = i === activeIdx ? 'ac-dropdown-item active' : 'ac-dropdown-item';
          html += '<div class="' + cls + '" data-id="' + v.id + '" data-name="' + esc(v.name) + '">'
            + '<span class="ac-name">' + esc(v.name) + '</span></div>';
        }
        versionAcDropdown.innerHTML = html;
      }
      versionAcDropdown.classList.add('show');
    }
    function select(v) {
      _versionId = v.id;
      versionAcInput.value = v.name;
      versionAcDropdown.classList.remove('show');
      matches = []; activeIdx = -1;
      doSearch();
    }

    versionAcInput.addEventListener('input', filter);
    versionAcInput.addEventListener('focus', filter);
    versionAcInput.addEventListener('keydown', function(e) {
      if (!versionAcDropdown.classList.contains('show')) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); activeIdx = (activeIdx + 1) % matches.length; render(); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); activeIdx = (activeIdx - 1 + matches.length) % matches.length; render(); }
      else if (e.key === 'Enter' || e.key === 'Tab') {
        e.preventDefault();
        var idx = activeIdx >= 0 ? activeIdx : 0;
        if (idx < matches.length) select(matches[idx]);
      }
      else if (e.key === 'Escape') { versionAcDropdown.classList.remove('show'); versionAcInput.blur(); }
    });
    versionAcInput.addEventListener('blur', function() {
      setTimeout(function() { versionAcDropdown.classList.remove('show'); }, 150);
    });
    versionAcDropdown.addEventListener('mousedown', function(e) {
      e.preventDefault();
      var item = e.target.closest('.ac-dropdown-item');
      if (!item) return;
      select({id: parseInt(item.dataset.id), name: item.dataset.name});
    });
    // 点击外部关闭
    document.addEventListener('mousedown', function(e) {
      if (!document.getElementById('version-ac-wrap').contains(e.target)) {
        versionAcDropdown.classList.remove('show');
      }
    });

    // 加载版本列表
    fetch('/api/versions')
      .then(function(r) { return r.json(); })
      .then(function(data) {
        _versions = data.versions || [];
      });
  })();

  // ── 初始化补全下拉 ──
  _searchAC = new SearchAutocomplete(input, document.getElementById('ac-dropdown'));
  new OrderAutocomplete(orderInput, document.getElementById('order-ac-dropdown'));

  // ═══════════════════════════════════════════════════════════════════
  // Drawer
  // ═══════════════════════════════════════════════════════════════════

  CardDrawer.init();

})();
