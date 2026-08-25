/* sidebar.js — 视图侧栏 + 抽屉 */
(function() {
  'use strict';

  var HS = window.HSCards = window.HSCards || {};

  function loadSidebar() {
    fetch('/api/views')
      .then(function(r) { return r.json(); })
      .then(function(data) {
        renderSidebar(data.categories || []);
        var m = window.location.search.match(/[?&]view=([^&]*)/);
        if (m) { selectView(decodeURIComponent(m[1]), false); }
        else { selectView('all_cards', false); }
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
        v._cat = cat.label;  // 标题带一级分类（卡牌浏览器 / 酒馆 / 时空扭曲）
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

    var vcfg = sb._viewMap && sb._viewMap[viewId];
    var hasTable = !!(vcfg && vcfg.table_view);
    HS.viewHasTable = hasTable;
    HS.isTable = false;
    if (hasTable) {
      HS.el.modeToggle.style.display = '';
      HS.el.modeToggle.textContent = '表格';
    } else {
      HS.el.modeToggle.style.display = 'none';
    }

    if (vcfg && vcfg.order_by && vcfg.order_by.length) {
      HS.orderFields = vcfg.order_by.map(function(o) {
        return {text: o.text, desc: o.desc};
      });
    } else {
      HS.orderFields = [];
    }
    HS.orderFields = HS.orderFields.filter(function(f) { return f.text !== 'dbf_id'; });
    HS.orderFields.push({text: 'dbf_id', desc: false});
    if (HS.renderOrderChips) HS.renderOrderChips();

    HS.viewLabel = label;
    var cat = vcfg && vcfg._cat;
    HS.el.titleEl.textContent = '卡牌浏览器 / ' + (cat ? cat + ' / ' : '') + label;

    closeSidebar();

    if (pushState) {
      var url = '?view=' + encodeURIComponent(viewId);
      if (window.history.pushState) window.history.pushState({view: viewId}, '', url);
    }

    if (HS.doSearch) HS.doSearch();
  }

  function openSidebar() { HS.el.sidebarOL.classList.add('open'); }
  function closeSidebar() { HS.el.sidebarOL.classList.remove('open'); }

  HS.loadSidebar = loadSidebar;
  HS.selectView = selectView;
  HS.closeSidebar = closeSidebar;

  HS.initSidebarEvents = function() {
    HS.el.toggleBtn.addEventListener('click', function() {
      HS.el.sidebarOL.classList.contains('open') ? closeSidebar() : openSidebar();
    });
    HS.el.sidebarMask.addEventListener('click', closeSidebar);
  };
})();
