/* app.js — 搜索页面主控
   前端职责：切 & 和空格（保护 "" 和「」边界），发原始字符串给后端。
   卡牌展示使用 CardGrid 瀑布流组件。
   侧栏视图切换与搜索联动。 */

(function() {
  'use strict';

  var HS = window.HSCards = window.HSCards || {};

  // ── DOM 引用 ──
  if (!HS.el) HS.el = {};
  HS.el.input     = document.getElementById('search-input');
  HS.el.panel     = document.getElementById('chip-panel');
  HS.el.hint      = document.getElementById('empty-hint');
  HS.el.status    = document.getElementById('parse-status');
  HS.el.searchBtn = document.getElementById('search-btn');
  HS.el.cardGrid  = document.getElementById('card-grid');
  HS.el.sidebar    = document.getElementById('view-sidebar');
  HS.el.sidebarOL  = document.getElementById('sidebar-overlay');
  HS.el.sidebarMask= document.getElementById('sidebar-mask');
  HS.el.toggleBtn  = document.getElementById('sidebar-toggle');
  HS.el.titleEl    = document.getElementById('topbar-view-title');
  HS.el.modeToggle = document.getElementById('view-mode-toggle');
  HS.el.orderPanel = document.getElementById('order-panel');
  HS.el.orderChips = document.getElementById('order-chips');
  HS.el.orderAddBtn = document.getElementById('order-add-btn');
  HS.el.orderInput = document.getElementById('order-input');
  HS.el.versionAcInput = document.getElementById('version-ac-input');
  HS.el.versionAcDropdown = document.getElementById('version-ac-dropdown');

  // ── 状态 ──
  var _searchAC = null;
  HS.versionId = null;
  HS.versions = [];
  HS.imageVersion = '';

  /** 带版本戳的图片 URL，避免浏览器缓存在管线更新后仍显示旧图 */
  HS.imgUrl = function(dbfId, suffix) {
    var v = HS.imageVersion ? '?v=' + HS.imageVersion : '';
    return '/images/current/' + dbfId + (suffix || '') + '.webp' + v;
  };

  HS.lastGroups  = null;
  HS.gridCtrl    = null;
  HS.activeView  = null;
  HS.viewLabel   = null;
  HS.isTable      = false;
  HS.viewHasTable = false;
  HS.tableOffset = 0;
  HS.tableTotal  = 0;
  HS.tableLoading = false;
  HS.tableColumns = null;
  HS.orderFields   = [];
  HS.orderDragging = -1;

  // ═══════════════════════════════════════════════════════════════════
  // 搜索
  // ═══════════════════════════════════════════════════════════════════

  HS.doSearch = function() {
    var groups = HS.getEnabledGroups();
    var viewActive = !!HS.activeView;

    if (!viewActive && !groups.length) {
      if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
      HS.el.cardGrid.innerHTML = '';
      HS.el.hint.style.display = '';
      HS.el.status.textContent = '';
      return;
    }

    HS.el.hint.style.display = 'none';
    HS.el.status.textContent = '搜索中…';
    HS.el.status.className = 'nav-status';

    // ── 表格模式 ──
    if (HS.isTable) {
      if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
      HS.el.cardGrid.innerHTML = '';
      HS.tableOffset = 0;
      HS.loadTablePage();
      return;
    }

    // ── 卡图模式 ──
    if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
    HS.el.cardGrid.style.display = '';
    HS.el.cardGrid.innerHTML = '';

    var sb = HS.el.sidebar;
    var vcfg = sb._viewMap && sb._viewMap[HS.activeView];
    HS.el.cardGrid.classList.toggle('card-grid-hero', !!(vcfg && vcfg.render === 'hero'));
    HS.el.cardGrid.classList.toggle('card-grid-triple', !!(vcfg && vcfg.render === 'triple'));

    HS.gridCtrl = CardGrid.render(HS.el.cardGrid, {
      pageSize: 50,

      onClick: function(card) {
        CardDrawer.open(card.dbf_id, HS.versionId);
      },

      onContextMenu: function(card) {
        window.open('/web/detail/index.html?dbf=' + card.dbf_id, '_blank');
      },

      fetch: function(offset, pageSize) {
        var body = { offset: offset, limit: pageSize };
        if (HS.activeView) body.view = HS.activeView;
        if (HS.viewHasTable) body.format = 'grid';
        if (groups.length) body.or_groups = groups;
        if (HS.orderFields.length) body.order_by = HS.orderFields;
        if (HS.versionId) body.version_id = HS.versionId;
        return fetch('/api/cards/search', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        }).then(function(r) {
          if (!r.ok) throw new Error('HTTP ' + r.status);
          return r.json();
        }).then(function(data) {
          var diag = data.diagnostics || {};
          var parts = [(data.total || 0) + ' 张卡牌'];
          if (data.cards && data.cards.length) {
            parts.push('显示 ' + (offset + 1) + '\u2013' + (offset + data.cards.length));
          }
          if (diag.rejected > 0) parts.push('剔除 ' + diag.rejected + ' 条件');
          HS.el.status.textContent = parts.join(' \u00b7 ');
          HS.el.status.className = 'nav-status' + (diag.rejected > 0 ? ' warn' : '');

          if (diag.warnings) HS.renderBackendWarnings(diag.warnings);

          return { cards: data.cards, total: data.total };
        });
      },

      renderCell: function(card) {
        var vcfg2 = sb._viewMap && sb._viewMap[HS.activeView];
        var name = esc(card.name);
        var dbf = esc(card.dbf_id);
        var imgOnError = ' onerror="var s=this.style;s.display=\'none\';var n=this.nextElementSibling;if(n)n.style.display=\'\'"';
        var noImgFallback = '<div class="no-img" style="display:none"><div class="no-img-inner">'
          + '<div class="no-img-id">#' + dbf + '</div>'
          + '<div class="no-img-name">' + name + '</div>'
          + '</div></div>';

        if (vcfg2 && vcfg2.render === 'hero') {
          var hh = '<div class="card-cell-image">'
            + '<img src="' + HS.imgUrl(card.dbf_id, '_hero') + '" alt="' + name + '" loading="lazy"' + imgOnError + '>'
            + noImgFallback;
          if (card.hero_power_dbf_id) {
            hh += '<img class="card-cell-hero-power" src="' + HS.imgUrl(card.hero_power_dbf_id) + '" alt="" loading="lazy">';
          }
          return hh + '</div>';
        }

        if (vcfg2 && vcfg2.render === 'triple') {
          var td = card.triple_dbf_id ? esc(card.triple_dbf_id) : '';
          return '<div class="card-cell-image card-cell-triple">'
            + '<div class="triple-base">'
            + '<img src="' + HS.imgUrl(dbf) + '" alt="' + name + '" loading="lazy"' + imgOnError + '>'
            + '<div class="no-img" style="display:none"><div class="no-img-inner">'
            + '<div class="no-img-id">#' + dbf + '</div>'
            + '<div class="no-img-name">' + name + '</div>'
            + '</div></div></div>'
            + (td
              ? '<div class="triple-golden">'
                + '<img src="' + HS.imgUrl(td) + '" alt="' + name + ' 金" loading="lazy"'
                + ' onerror="this.style.display=\'none\'">'
                + '</div>'
              : '')
            + '</div>';
        }

        return '<div class="card-cell-image">'
          + '<img src="' + HS.imgUrl(card.dbf_id) + '" alt="' + name + '" loading="lazy"' + imgOnError + '>'
          + noImgFallback
          + '</div>';
      },

      badges: function() { return []; },

      onFirstLoad: function(data) {
        if (data.total === 0) {
          HS.el.cardGrid.innerHTML = '<div style="text-align:center;color:var(--color-text-muted);padding:40px">没有找到匹配的卡牌</div>';
        }
      },

      markerDone: '— 已加载全部 ' + (HS.gridCtrl ? HS.gridCtrl.total : '') + ' 张卡牌 —',
      markerMore: '↓ 滚动加载更多 ...',
    });
  };

  // ═══════════════════════════════════════════════════════════════════
  // 排序面板
  // ═══════════════════════════════════════════════════════════════════

  HS.renderOrderChips = function() {
    var oc = HS.el.orderChips;
    oc.innerHTML = '';
    var hasChips = HS.orderFields.length > 0;

    for (var i = 0; i < HS.orderFields.length; i++) {
      var of = HS.orderFields[i];
      var chip = document.createElement('span');
      var isDbfId = of.text === 'dbf_id';
      chip.className = 'order-chip' + (isDbfId ? ' order-chip-locked' : '');
      chip.dataset.index = i;

      chip.draggable = true;
      chip.addEventListener('dragstart', function(e) {
        HS.orderDragging = +this.dataset.index;
        this.classList.add('dragging');
        e.dataTransfer.effectAllowed = 'move';
      });
      chip.addEventListener('dragend', function(e) {
        this.classList.remove('dragging');
        HS.orderDragging = -1;
        oc.querySelectorAll('.drag-over').forEach(function(el) { el.classList.remove('drag-over'); });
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
        var from = HS.orderDragging;
        var to = +this.dataset.index;
        if (from >= 0 && from !== to) {
          var item = HS.orderFields.splice(from, 1)[0];
          HS.orderFields.splice(to, 0, item);
          HS.renderOrderChips();
        }
      });

      chip.addEventListener('click', function(e) {
        HS.orderFields[+this.dataset.index].desc = !HS.orderFields[+this.dataset.index].desc;
        HS.renderOrderChips();
      });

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
          HS.orderFields[+this.parentNode.dataset.index].desc = !HS.orderFields[+this.parentNode.dataset.index].desc;
          HS.renderOrderChips();
        });
      }

      chip.innerHTML = '<span class="order-chip-field">' + esc(of.text) + '</span>';
      chip.appendChild(dirEl);

      if (!isDbfId) {
        var delBtn = document.createElement('button');
        delBtn.className = 'order-chip-delete';
        delBtn.innerHTML = '&times;';
        delBtn.addEventListener('click', function(e) {
          e.stopPropagation();
          HS.orderFields.splice(+this.parentNode.dataset.index, 1);
          HS.renderOrderChips();
        });
        chip.appendChild(delBtn);
      }

      oc.appendChild(chip);
    }

    var labelEl = HS.el.orderPanel.querySelector('.order-label');
    if (labelEl) labelEl.style.display = hasChips ? '' : 'none';

    _setOrderInputVisible(false);
  };

  function _setOrderInputVisible(visible) {
    if (visible) {
      HS.el.orderAddBtn.style.display = 'none';
      HS.el.orderInput.style.display = '';
      HS.el.orderInput.value = '';
      HS.el.orderInput.focus();
    } else {
      HS.el.orderAddBtn.style.display = '';
      HS.el.orderInput.style.display = 'none';
      HS.el.orderInput.value = '';
    }
  }

  // ═══════════════════════════════════════════════════════════════════
  // 初始化
  // ═══════════════════════════════════════════════════════════════════

  function init() {
    var el = HS.el;

    el.input.addEventListener('input', HS.doParse);
    el.input.addEventListener('keydown', function(e) {
      if (e.key === 'Enter') { e.preventDefault(); HS.doSearch(); }
    });
    el.searchBtn.addEventListener('click', HS.doSearch);

    // 浏览器前进/后退
    window.addEventListener('popstate', function(e) {
      if (e.state && e.state.view) {
        HS.selectView(e.state.view, false);
      } else {
        HS.activeView = null;
        HS.viewLabel = null;
        el.titleEl.textContent = '卡牌浏览器';
        el.sidebar.querySelectorAll('.view-sidebar-item').forEach(function(item) { item.classList.remove('active'); });
        el.input.value = '';
        HS.clearChips();
        if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
        el.cardGrid.innerHTML = '';
        el.hint.style.display = '';
        el.status.textContent = '';
      }
    });

    function readURL() {
      var m = window.location.search.match(/[?&]q=([^&]*)/);
      return m ? decodeURIComponent(m[1]) : '';
    }
    var q0 = readURL();
    if (q0) { el.input.value = q0; HS.doParse(); }

    // 视图模式切换
    el.modeToggle.addEventListener('click', function() {
      HS.isTable = !HS.isTable;
      el.modeToggle.textContent = HS.isTable ? '卡图' : '表格';
      if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
      HS.tableOffset = 0;
      HS.tableTotal = 0;
      HS.tableLoading = false;
      el.cardGrid.style.display = '';
      el.cardGrid.innerHTML = '';
      HS.doSearch();
    });

    window.addEventListener('resize', HS.updateSticky);

    // 侧栏
    HS.initSidebarEvents();
    HS.loadSidebar();

    // ── 版本选择器（本地前缀匹配） ──
    (function() {
      var matches = [], activeIdx = -1;
      var acInput = el.versionAcInput;
      var acDropdown = el.versionAcDropdown;

      function filter() {
        var q = acInput.value.trim().toLowerCase();
        if (!q) { acDropdown.classList.remove('show'); return; }
        matches = [];
        for (var i = 0; i < HS.versions.length; i++) {
          if (HS.versions[i].name.toLowerCase().indexOf(q) === 0) matches.push(HS.versions[i]);
          if (matches.length >= 8) break;
        }
        activeIdx = 0;
        renderDD();
      }
      function renderDD() {
        if (!matches.length) {
          acDropdown.innerHTML = '<div style="padding:6px 10px;font-size:var(--text-xs);color:var(--color-text-muted);text-align:center;">无匹配版本</div>';
        } else {
          var h = '';
          for (var i2 = 0; i2 < matches.length; i2++) {
            var mv = matches[i2], cls = i2 === activeIdx ? 'ac-dropdown-item active' : 'ac-dropdown-item';
            h += '<div class="' + cls + '" data-id="' + mv.id + '" data-name="' + esc(mv.name) + '">'
              + '<span class="ac-name">' + esc(mv.name) + '</span></div>';
          }
          acDropdown.innerHTML = h;
        }
        acDropdown.classList.add('show');
      }
      function select(v) {
        HS.versionId = v.id;
        acInput.value = v.name;
        acDropdown.classList.remove('show');
        matches = []; activeIdx = -1;
        HS.doSearch();
      }

      acInput.addEventListener('input', filter);
      acInput.addEventListener('focus', filter);
      acInput.addEventListener('keydown', function(e) {
        if (!acDropdown.classList.contains('show')) return;
        if (e.key === 'ArrowDown') { e.preventDefault(); activeIdx = (activeIdx + 1) % matches.length; renderDD(); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); activeIdx = (activeIdx - 1 + matches.length) % matches.length; renderDD(); }
        else if (e.key === 'Enter' || e.key === 'Tab') {
          e.preventDefault();
          var idx = activeIdx >= 0 ? activeIdx : 0;
          if (idx < matches.length) select(matches[idx]);
        }
        else if (e.key === 'Escape') { acDropdown.classList.remove('show'); acInput.blur(); }
      });
      acInput.addEventListener('blur', function() {
        setTimeout(function() { acDropdown.classList.remove('show'); }, 150);
      });
      acDropdown.addEventListener('mousedown', function(e) {
        e.preventDefault();
        var item = e.target.closest('.ac-dropdown-item');
        if (!item) return;
        select({id: parseInt(item.dataset.id), name: item.dataset.name});
      });
      document.addEventListener('mousedown', function(e) {
        if (!document.getElementById('version-ac-wrap').contains(e.target)) {
          acDropdown.classList.remove('show');
        }
      });

      fetch('/api/versions')
        .then(function(r) { return r.json(); })
        .then(function(data) {
          HS.versions = data.versions || [];
          if (HS.versions.length) HS.imageVersion = HS.versions[0].name;
        });
    })();

    // ── 初始化补全下拉 ──
    _searchAC = new SearchAutocomplete(el.input, document.getElementById('ac-dropdown'));
    new OrderAutocomplete(el.orderInput, document.getElementById('order-ac-dropdown'));

    // ── 排序面板事件 ──
    el.orderAddBtn.addEventListener('click', function() {
      _setOrderInputVisible(true);
    });

    el.orderInput.addEventListener('keydown', function(e) {
      if (e.key === 'Escape') { _setOrderInputVisible(false); return; }
      if (e.key === 'Enter') {
        e.preventDefault();
        var text = el.orderInput.value.trim();
        if (text) {
          HS.orderFields.push({text: text, desc: false});
          HS.renderOrderChips();
        } else {
          _setOrderInputVisible(false);
        }
      }
    });

    el.orderInput.addEventListener('blur', function() {
      setTimeout(function() {
        var text = el.orderInput.value.trim();
        if (text) {
          HS.orderFields.push({text: text, desc: false});
          HS.renderOrderChips();
        } else {
          _setOrderInputVisible(false);
        }
      }, 100);
    });

    // ── Drawer ──
    CardDrawer.init();
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', init);
  } else {
    init();
  }
})();
