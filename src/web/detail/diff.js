/* diff.js — 版本对比 tab 逻辑（2026-08-25 起类 history 表格渲染：
   只显变化行 + 未变化折叠条，text/asset 带字符级 diff_html，与版本历史/compare 同源） */
(function() {
  'use strict';
  var CD = window.CardDetail = window.CardDetail || {};

  function loadDiffVersions(container, dbfId) {
    var fromSel = container.querySelector('#diff-select-from');
    var toSel = container.querySelector('#diff-select-to');
    var status = container.querySelector('#diff-status');

    if (fromSel && fromSel.options.length > 1) return;

    fetch('/api/cards/' + encodeURIComponent(dbfId) + '/versions')
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        var versions = data.versions;
        if (!versions || !versions.length) {
          if (fromSel) fromSel.innerHTML = '<option>无数据</option>';
          if (toSel) toSel.innerHTML = '<option>无数据</option>';
          return;
        }

        var opts = versions.map(function (v) {
          return '<option value="' + v.version_id + '">v' + v.version_id + ' \u00b7 ' + esc(v.version_name) + '</option>';
        }).join('');

        if (fromSel) fromSel.innerHTML = opts;
        if (toSel) toSel.innerHTML = opts;

        if (toSel && toSel.options.length > 0) toSel.selectedIndex = 0;
        if (fromSel && fromSel.options.length > 1) fromSel.selectedIndex = 1;

        fetchDiff(container, dbfId);
      })
      .catch(function (e) {
        if (status) { status.textContent = '加载版本列表失败: ' + e.message; status.classList.add('error'); }
      });
  }

  function fetchDiff(container, dbfId) {
    var fromSel = container.querySelector('#diff-select-from');
    var toSel = container.querySelector('#diff-select-to');
    var status = container.querySelector('#diff-status');
    var results = container.querySelector('#diff-results');
    var btn = container.querySelector('#diff-compare-btn');

    var fromId = fromSel ? fromSel.value : '';
    var toId = toSel ? toSel.value : '';

    if (!fromId || !toId) {
      if (status) { status.textContent = '请选择两个版本'; status.classList.add('error'); }
      return;
    }

    if (status) { status.textContent = '加载中...'; status.classList.remove('error'); }
    if (btn) btn.disabled = true;
    if (results) results.innerHTML = '';

    fetch('/api/cards/' + encodeURIComponent(dbfId) + '/diff?from=' + encodeURIComponent(fromId) + '&to=' + encodeURIComponent(toId))
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        if (btn) btn.disabled = false;
        if (status) { status.textContent = data.has_changes ? '' : '无变更'; status.classList.remove('error'); }
        renderDiffResults(container, data);
      })
      .catch(function (e) {
        if (btn) btn.disabled = false;
        if (status) { status.textContent = '加载失败: ' + e.message; status.classList.add('error'); }
        if (results) results.innerHTML = '';
      });
  }

  function renderDiffResults(container, data) {
    var results = container.querySelector('#diff-results');
    if (!results) return;

    // 类 history 紧凑表格（2026-08-25 用户裁决：diff = 任意版本对的 history 格式）：
    // 只显变化行；未变化收进折叠条；diff_html 与 history/compare 同源
    var rows = (CD._flattenHistoryEntry(data) || []);
    var changed = rows.filter(function (r) { return r.data && r.data.changed; });
    var same = rows.filter(function (r) { return r.data && !r.data.changed; });

    var fromName = (data.from && data.from.version_name) || '?';
    var toName = (data.to && data.to.version_name) || '?';

    var h = '<div class="diff-pair-header">' +
      esc(fromName) + ' <span class="ht-arr">\u2192</span> ' + esc(toName) +
      '<span class="diff-pair-count">变化 ' + changed.length + ' 项 · 未变化 ' + same.length + ' 项</span>' +
      '</div>';

    h += '<div class="history-compact-table-wrap"><table class="history-compact-table">' +
      '<thead><tr><th class="ht-th-src">来源</th><th class="ht-th-field">字段</th><th class="ht-th-compare">值比较</th></tr></thead><tbody>';

    changed.forEach(function (r) {
      h += '<tr>' +
        '<td class="ht-src">' + esc(r.source) + '</td>' +
        '<td class="ht-field">' + esc(r.field) + '</td>' +
        '<td class="ht-compare">' + CD._renderHistoryCompareCell(r) + '</td>' +
        '</tr>';
    });
    if (!changed.length) {
      h += '<tr><td colspan="3" class="ht-empty">该版本对无变化条目</td></tr>';
    }
    h += '</tbody></table></div>';

    if (same.length) {
      h += '<div class="diff-same-toggle" id="diff-same-toggle">\u25b8 另有 ' + same.length + ' 项未变化（展开查看）</div>' +
        '<div class="history-compact-table-wrap diff-same-wrap" style="display:none">' +
        '<table class="history-compact-table"><tbody>';
      same.forEach(function (r) {
        var v = r.data.new_label != null ? r.data.new_label : (r.data.new_value != null ? r.data.new_value : '\u2014');
        h += '<tr class="ht-same-row">' +
          '<td class="ht-src">' + esc(r.source) + '</td>' +
          '<td class="ht-field">' + esc(r.field) + '</td>' +
          '<td class="ht-compare">' + esc(String(v)) + '</td>' +
          '</tr>';
      });
      h += '</tbody></table></div>';
    }

    results.innerHTML = h;

    var toggle = results.querySelector('#diff-same-toggle');
    var wrap = results.querySelector('.diff-same-wrap');
    if (toggle && wrap) {
      toggle.addEventListener('click', function () {
        var open = wrap.style.display !== 'none';
        wrap.style.display = open ? 'none' : '';
        toggle.textContent = (open ? '\u25b8' : '\u25be') + ' 另有 ' + same.length + ' 项未变化（' + (open ? '展开查看' : '收起') + '）';
      });
    }
  }

  CD._loadDiffVersions = loadDiffVersions;
  CD._fetchDiff = fetchDiff;
  CD._renderDiffResults = renderDiffResults;
})();
