/* app.js — 版本对比页主控。
   复用 chips.js（搜索切分 + chip）与 card_grid.js（瀑布流）。
   差异：from/to 双版本选择器 + 分桶徽章 + 展示形态按桶（修改并排新旧图，增删单侧图，removed 全灰）+ 表格变化摘要。 */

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
  HS.tableRowBucket = {};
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
        // ?view= 恢复（同 cards 页 sidebar.js）；未知 id 兜底回所有卡牌
        var m = window.location.search.match(/[?&]view=([^&]*)/);
        var requested = m ? decodeURIComponent(m[1]) : 'all_cards';
        var known = HS.el.sidebar._viewMap && HS.el.sidebar._viewMap[requested];
        selectView(known ? requested : 'all_cards', false);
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
        v._cat = cat.label;  // 标题带一级分类（版本对比 / 酒馆 / 时空扭曲）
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
    var cat = sb._viewMap && sb._viewMap[viewId] && sb._viewMap[viewId]._cat;
    HS.el.titleEl.textContent = '版本对比 / ' + (cat ? cat + ' / ' : '') + label;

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

  // 左键 = 页内抽屉快览（removed 桶看 from 侧——to 侧无数据的物理移除在 to 版本下是空页），
  // 右键 = 新标签页完整详情（与 cards 页同构）
  function openCardDrawer(dbfId, bucket) {
    var vid = bucket === 'removed' ? HS.fromId : HS.toId;
    CardDrawer.open(dbfId, vid);
  }

  function openDetailPage(dbfId) {
    window.open('/web/detail/index.html?dbf=' + dbfId, '_blank');
  }

  function noImgFallback(dbf, name) {
    return '<div class="no-img" style="display:none"><div class="no-img-inner">'
      + '<div class="no-img-id">#' + dbf + '</div>'
      + '<div class="no-img-name">' + name + '</div>'
      + '</div></div>';
  }

  // diff 四段全空 = 数据层零变化（视图定义变化导致的规则增删会出现）。
  // 此时 previous/ 无旧图可安全回退 current：数据零变化 ⇒ 两图必然同渲染。
  function diffIsEmpty(diff) {
    if (diff == null) return false;
    return !(diff.tags || []).length
      && !(diff.asset || []).length
      && !(diff.text || []).length
      && !(diff.set && diff.set.changed);
  }

  function cardImg(dir, dbf, name, label, fbDir) {
    var fbAttr = fbDir ? ' data-fb-dir="' + imgUrl(fbDir, dbf) + '"' : '';
    var onError = 'if(!this.dataset.fb&&this.dataset.fbDir){this.dataset.fb=1;this.src=this.dataset.fbDir;}'
      + 'else{this.style.display=\'none\';var n=this.nextElementSibling;if(n)n.style.display=\'\';}';
    var badge = '';
    if (label) {
      var cls = label === '新' ? 'new' : 'old';
      badge = '<span class="pair-badge pair-badge-' + cls + '">' + label + '</span>';
    }
    return '<div class="card-cell-image">'
      + '<img src="' + imgUrl(dir, dbf) + '"' + fbAttr + ' alt="' + name + '" loading="lazy" onerror="' + onError + '">'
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

      onClick: function(card) {
        openCardDrawer(card.dbf_id, card.bucket);
      },

      onContextMenu: function(card) {
        openDetailPage(card.dbf_id);
      },

      fetch: function(offset, pageSize) {
        return fetchCompare(offset, pageSize, 'grid').then(function(data) {
          HS.lastBuckets = data.buckets || null;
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
        if (card.bucket === 'modified') {
          badges.push({ text: '新', cls: 'pair-badge-new' });
        }
        badges.push({ text: BUCKET_LABEL[card.bucket] || card.bucket, cls: 'bucket-' + BUCKET_CLS[card.bucket] });
        return badges;
      },
      group: function(card, index, prev) {
        // !prev = 本页首张（默认桶序 removed 打头时此前永不渲染标题——2026-08-26 修复）
        if (prev && prev.bucket === card.bucket) return '';
        var label = BUCKET_LABEL[card.bucket] || card.bucket;
        var cls = BUCKET_CLS[card.bucket] || card.bucket;
        var count = HS.lastBuckets ? HS.lastBuckets[card.bucket] : null;
        return '<div class="bucket-sep">'
          + '<span class="bucket-sep-badge ' + cls + '">' + esc(label.charAt(0)) + '</span>'
          + '<span class="bucket-sep-label">' + esc(label) + '</span>'
          + (count != null ? '<span class="bucket-sep-count">× ' + count + '</span>' : '')
          + '</div>';
      },
      renderCell: function(card) {
        var dbf = card.dbf_id;
        var name = esc(card.name || '');

        // 展示形态是桶的纯函数：修改并排，新增/不变单新图，移除单旧图全灰
        if (card.bucket === 'modified') {
          return '<div class="diff-pair">'
            + cardImg('previous', dbf, name, '旧')
            + cardImg('current', dbf, name)
            + '</div>';
        }
        if (card.bucket === 'removed') {
          var fb = diffIsEmpty(card.diff) ? 'current' : null;
          return '<div class="grayscale">' + cardImg('previous', dbf, name, null, fb) + '</div>';
        }
        return cardImg('current', dbf, name);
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

  // sticky 表头（同 cards updateSticky）：thead 恒 sticky，但 top 要避开吸顶的
  // search-header（40px topbar + 头部实际高度），否则滚动时钻到搜索栏底下
  function updateStickyThead() {
    var thead = HS.el.cardGrid.querySelector('.card-table thead');
    if (!thead) return;
    var sh = document.querySelector('.search-header');
    var shH = sh ? sh.offsetHeight : 0;
    thead.style.top = (40 + shH) + 'px';
  }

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
      HS.tableRowBucket = {};
      for (var ri = 0; ri < td.rows.length; ri++) {
        HS.tableRowBucket[td.rows[ri].dbf_id] = td.rows[ri].bucket;
      }

      var h = '<table class="card-table"><thead><tr>';
      for (var i = 0; i < td.columns.length; i++) {
        var col = td.columns[i];
        var style = '';
        if (col.width) style += 'width:' + col.width + ';';
        if (col.align) style += 'text-align:' + col.align + ';';
        if (col.split) {
          h += '<th colspan="2" class="td-chip" style="' + style + '">' + esc(col.label || col.key) + '</th>';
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
      updateStickyThead();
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
        // chip 三形态：变化拆灰/正常双格；未变化或新增合并单格显 to；
        // 移除（或属性消失）合并单格显灰 from。changed 由后端按 raw 值判定
        var val = row[col.key];
        var fromHtml = (val && val.from) ? val.from : '';
        var toHtml = (val && val.to) ? val.to : '';
        if (val && val.changed && fromHtml && toHtml) {
          h += '<td class="chip-cell td-chip chip-from">' + fromHtml + '</td>';
          h += '<td class="chip-cell td-chip chip-to">' + toHtml + '</td>';
        } else if (!toHtml && fromHtml) {
          h += '<td class="chip-cell td-chip chip-from" colspan="2">' + fromHtml + '</td>';
        } else {
          h += '<td class="chip-cell td-chip" colspan="2">' + toHtml + '</td>';
        }
      } else if (col.html) {
        var clsN = col.nowrap ? ' class="td-nowrap"' : '';
        h += '<td' + clsN + '>' + (val != null ? String(val) : '') + '</td>';
      } else {
        var clsN2 = col.nowrap ? ' class="td-nowrap"' : '';
        h += '<td' + clsN2 + '>' + esc(val != null ? String(val) : '') + '</td>';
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

    // 表格行点击（瀑布流由 CardGrid onClick/onContextMenu 承担）
    HS.el.cardGrid.addEventListener('click', function(e) {
      var tr = e.target.closest('.card-table tr[data-dbf-id]');
      if (!tr) return;
      var dbfId = +tr.dataset.dbfId;
      if (!dbfId) return;
      openCardDrawer(dbfId, HS.tableRowBucket[dbfId]);
    });
    HS.el.cardGrid.addEventListener('contextmenu', function(e) {
      var tr = e.target.closest('.card-table tr[data-dbf-id]');
      if (!tr) return;
      e.preventDefault();
      var dbfId = +tr.dataset.dbfId;
      if (!dbfId) return;
      openDetailPage(dbfId);
    });

    window.addEventListener('resize', function() {
      if (HS.isTable) updateStickyThead();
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
