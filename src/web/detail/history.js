/* history.js — 版本历史 tab 逻辑 */
(function() {
  'use strict';
  var CD = window.CardDetail = window.CardDetail || {};

  function loadHistory(container, dbfId) {
    var timeline = container.querySelector('#history-timeline');
    if (!timeline) return;
    if (timeline.dataset.loaded === '1') return;

    fetch('/api/cards/' + encodeURIComponent(dbfId) + '/history')
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) {
        timeline.dataset.loaded = '1';
        renderHistory(timeline, data);
      })
      .catch(function (e) {
        timeline.innerHTML = '<p style="color:var(--color-status-error);padding:12px 16px;">加载版本历史失败: ' + esc(e.message) + '</p>';
      });
  }

  function flattenHistoryEntry(entry) {
    var rows = [];

    var assetByField = {};
    (entry.asset || []).forEach(function (d) { assetByField[d.field] = d; });

    var textByField = {};
    (entry.text || []).forEach(function (d) { textByField[d.field] = d; });

    if (assetByField['m_noteminiguid']) {
      rows.push({source: 'Card Asset', field: 'm_noteminiguid', data: assetByField['m_noteminiguid'], noDiffHtml: true});
    }
    if (assetByField['m_name']) {
      rows.push({source: 'Card Asset', field: 'm_name', data: assetByField['m_name']});
    }

    if (entry.set && entry.set.changed) {
      rows.push({source: 'Set', field: 'set id', data: entry.set, isSet: true});
    }

    if (textByField['text_builder_type']) {
      rows.push({source: 'Card Text', field: 'm_cardtextbuildertype', data: textByField['text_builder_type'], isBuilderType: true});
    }
    if (textByField['raw_text']) {
      rows.push({source: 'Card Text', field: 'raw_text', data: textByField['raw_text']});
    }
    if (textByField['html_text']) {
      rows.push({source: 'Card Text', field: 'html_text', data: textByField['html_text']});
    }

    (entry.tags || []).forEach(function (d) {
      var label = String(d.tag_id) + ' ' + (d.name || '');
      if (d.display_name) label += ' [' + esc(d.display_name) + ']';
      rows.push({source: 'Tag', field: label, data: d});
    });

    return rows;
  }

  function renderCompareCell(row) {
    var d = row.data;

    if (d.diff_html && !row.noDiffHtml) {
      return d.diff_html;
    }

    function fmt(v, label) {
      if (label != null) return esc(String(label));
      if (v != null) return esc(String(v));
      return 'null';
    }

    if (row.isBuilderType) {
      var oldStr = (d.old_value != null ? esc(String(d.old_value)) : 'null');
      if (d.old_label) oldStr += ' <span class="ht-label">(' + esc(d.old_label) + ')</span>';
      var newStr = (d.new_value != null ? esc(String(d.new_value)) : 'null');
      if (d.new_label) newStr += ' <span class="ht-label">(' + esc(d.new_label) + ')</span>';
      return '<span class="ht-old">' + oldStr + '</span> <span class="ht-arrow">\u2192</span> <span class="ht-new">' + newStr + '</span>';
    }

    if (row.isSet) {
      var setOld = (d.old_set_id != null ? '#' + esc(String(d.old_set_id)) : 'null');
      if (d.old_name) setOld += ' (' + esc(d.old_name) + ')';
      var setNew = (d.new_set_id != null ? '#' + esc(String(d.new_set_id)) : 'null');
      if (d.new_name) setNew += ' (' + esc(d.new_name) + ')';
      return '<span class="ht-old">' + setOld + '</span> <span class="ht-arrow">\u2192</span> <span class="ht-new">' + setNew + '</span>';
    }

    return '<span class="ht-old">' + fmt(d.old_value, d.old_label) + '</span> <span class="ht-arrow">\u2192</span> <span class="ht-new">' + fmt(d.new_value, d.new_label) + '</span>';
  }

  function renderHistory(timeline, data) {
    var history = data.history || [];

    if (history.length === 0) {
      timeline.innerHTML = '<p style="color:var(--color-text-muted);padding:24px 16px;text-align:center;">该卡无版本间变化记录</p>';
      return;
    }

    var rowsHtml = '';
    var first = true;

    for (var i = history.length - 1; i >= 0; i--) {
      var entry = history[i];
      var rows = flattenHistoryEntry(entry);
      if (rows.length === 0) continue;

      var verHtml = esc(entry.from.version_name) + ' <span class="ht-arr">\u2192</span> ' + esc(entry.to.version_name);
      var rowspan = rows.length;
      var blockClass = first ? '' : ' ht-block-break';
      first = false;

      for (var j = 0; j < rows.length; j++) {
        var r = rows[j];
        rowsHtml += '<tr' + (j === 0 ? ' class="' + blockClass + '"' : '') + '>';
        if (j === 0) {
          rowsHtml += '<td class="ht-ver" rowspan="' + rowspan + '">' + verHtml + '</td>';
        }
        rowsHtml += '<td class="ht-src">' + esc(r.source) + '</td>';
        rowsHtml += '<td class="ht-field">' + esc(r.field) + '</td>';
        rowsHtml += '<td class="ht-compare">' + renderCompareCell(r) + '</td>';
        rowsHtml += '</tr>';
      }
    }

    timeline.innerHTML = (
      '<div class="history-compact-table-wrap">' +
      '<table class="history-compact-table">' +
      '<thead><tr><th class="ht-th-ver">版本</th><th class="ht-th-src">来源</th><th class="ht-th-field">字段</th><th class="ht-th-compare">值比较</th></tr></thead>' +
      '<tbody>' + rowsHtml + '</tbody>' +
      '</table>' +
      '</div>'
    );
  }

  CD._loadHistory = loadHistory;
  // 供版本差异 tab 复用（类 history 表格渲染：扁平化行 + 值比较单元格）
  CD._flattenHistoryEntry = flattenHistoryEntry;
  CD._renderHistoryCompareCell = renderCompareCell;
})();
