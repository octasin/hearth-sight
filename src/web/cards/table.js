/* table.js — 表格视图渲染 + 滚动加载 */
(function() {
  'use strict';

  var HS = window.HSCards = window.HSCards || {};

  function loadTablePage() {
    if (HS.tableLoading) return;
    if (HS.tableOffset >= HS.tableTotal && HS.tableOffset > 0) return;
    HS.tableLoading = true;

    var groups = HS.getEnabledGroups();
    var body = { offset: HS.tableOffset, limit: 50 };
    if (HS.activeView) body.view = HS.activeView;
    if (groups.length) body.or_groups = groups;
    if (HS.orderFields.length) body.order_by = HS.orderFields;
    if (HS.versionId) body.version_id = HS.versionId;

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
        HS.el.status.textContent = '表格数据加载失败';
        HS.el.status.className = 'nav-status error';
        HS.tableLoading = false;
        return;
      }

      HS.tableTotal = data.total || 0;

      if (HS.tableOffset === 0) {
        HS.tableColumns = tableData.columns;
        HS.el.cardGrid.style.display = 'block';
        HS.el.cardGrid.innerHTML = renderTable(HS.tableColumns, tableData.rows);
        updateSticky();
        setupTableScroll();
        setupTableClick();
      } else {
        appendTableRows(tableData.rows);
      }

      HS.tableOffset += tableData.rows.length;

      var diag = data.diagnostics || {};
      HS.el.status.textContent = HS.tableTotal + ' 张卡牌 · 已加载 ' + HS.tableOffset;
      HS.el.status.className = 'nav-status' + (diag.rejected > 0 ? ' warn' : '');
      if (diag.warnings) HS.renderBackendWarnings(diag.warnings);
      HS.tableLoading = false;
    }).catch(function(err) {
      HS.el.status.textContent = '加载失败: ' + err.message;
      HS.el.status.className = 'nav-status error';
      HS.tableLoading = false;
    });
  }

  function renderTable(columns, rows) {
    var h = '<table class="card-table"><thead><tr>';
    for (var i = 0; i < columns.length; i++) {
      var col = columns[i];
      var style = '';
      if (col.width) style += 'width:' + col.width + ';';
      if (col.align) style += 'text-align:' + col.align + ';';
      var thCls = col.html ? ' class="td-chip"' : '';
      h += '<th' + thCls + ' style="' + style + '">' + esc(col.label || col.key) + '</th>';
    }
    h += '</tr></thead><tbody>';
    for (var j = 0; j < rows.length; j++) {
      h += renderTableRow(columns, rows[j]);
    }
    h += '</tbody></table>';
    return h;
  }

  function appendTableRows(rows) {
    var tbody = HS.el.cardGrid.querySelector('.card-table tbody');
    if (!tbody) return;
    var h = '';
    for (var j = 0; j < rows.length; j++) {
      h += renderTableRow(HS.tableColumns, rows[j]);
    }
    tbody.insertAdjacentHTML('beforeend', h);
    updateSticky();
  }

  function updateSticky() {
    var thead = document.querySelector('.card-table thead');
    if (!thead) return;
    var sh = document.querySelector('.search-header');
    var shH = sh ? sh.offsetHeight : 0;
    thead.style.top = (40 + shH) + 'px';
  }

  function setupTableScroll() {
    var ticking = false;
    function onScroll() {
      if (HS.tableOffset >= HS.tableTotal) {
        window.removeEventListener('scroll', onScroll);
        return;
      }
      if (ticking) return;
      ticking = true;
      requestAnimationFrame(function() {
        ticking = false;
        var tbody = HS.el.cardGrid.querySelector('.card-table tbody');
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

  function setupTableClick() {
    HS.el.cardGrid.addEventListener('click', function(e) {
      var tr = e.target.closest('.card-table tr[data-dbf-id]');
      if (!tr) return;
      var dbfId = +tr.dataset.dbfId;
      if (!dbfId) return;
      CardDrawer.open(dbfId, HS.versionId);
    });
    HS.el.cardGrid.addEventListener('contextmenu', function(e) {
      var tr = e.target.closest('.card-table tr[data-dbf-id]');
      if (!tr) return;
      e.preventDefault();
      var dbfId = +tr.dataset.dbfId;
      if (!dbfId) return;
      window.open('/web/detail/index.html?dbf=' + dbfId, '_blank');
    });
  }

  function renderTableRow(columns, row) {
    var dbfId = row.dbf_id != null ? row.dbf_id : '';
    var h = '<tr data-dbf-id="' + dbfId + '">';
    var cols = columns || [];
    if (!cols.length) {
      for (var k in row) {
        var v = row[k];
        h += '<td>' + esc(v != null ? String(v) : '') + '</td>';
      }
    } else {
      for (var i = 0; i < cols.length; i++) {
        var val = row[cols[i].key];
        var cls = '';
        if (cols[i].nowrap) cls += ' td-nowrap';
        if (cols[i].html) cls += ' td-chip';
        if (cls) cls = ' class="' + cls.trim() + '"';
        if (cols[i].html) {
          h += '<td' + cls + '>' + (val != null ? String(val) : '') + '</td>';
        } else {
          h += '<td' + cls + '>' + esc(val != null ? String(val) : '') + '</td>';
        }
      }
    }
    h += '</tr>';
    return h;
  }

  HS.loadTablePage = loadTablePage;
  HS.updateSticky = updateSticky;
})();
