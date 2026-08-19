/* diff.js — 版本对比 tab 逻辑 */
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

    function fmtValue(d) {
      var v = (d.old_label != null) ? d.old_label : (d.old_value != null ? String(d.old_value) : '\u2014');
      return esc(v);
    }

    function renderEntry(d, extraCols) {
      extraCols = extraCols || '';
      if (d.changed) {
        var oldStr = (d.old_label != null) ? d.old_label : (d.old_value != null ? String(d.old_value) : '\u2014');
        var newStr = (d.new_label != null) ? d.new_label : (d.new_value != null ? String(d.new_value) : '\u2014');
        return '<div class="diff-entry">' + extraCols +
          '<span class="diff-entry-old">' + esc(oldStr) + '</span>' +
          '<span class="diff-entry-arrow">\u2192</span>' +
          '<span class="diff-entry-new">' + esc(newStr) + '</span>' +
          '</div>';
      }
      return '<div class="diff-entry diff-entry-same">' + extraCols +
        '<span class="diff-entry-val">' + esc(String(d.new_value ?? d.old_value ?? '\u2014')) + '</span>' +
        '</div>';
    }

    function countChanged(list) {
      return list.filter(function (d) { return d.changed; }).length;
    }

    var sections = [];

    var tagChanged = countChanged(data.tags);
    var tagRows = data.tags.map(function (d) {
      var labelHtml = d.display_name ? '<span class="diff-entry-label">' + esc(d.display_name) + '</span>' : '';
      var extra = '<span class="diff-entry-id">' + esc(d.tag_id) + '</span>' +
        '<span class="diff-entry-name">' + esc(d.name) + '</span>' + labelHtml;
      return renderEntry(d, extra);
    }).join('');
    sections.push(makeAccordionSection('Tags', '(' + tagChanged + '/' + data.tags.length + ')', tagRows, tagChanged > 0));

    var assetChanged = countChanged(data.asset);
    var assetRows = data.asset.map(function (d) {
      var extra = '<span class="diff-entry-field">' + esc(d.field) + '</span>';
      return renderEntry(d, extra);
    }).join('');
    sections.push(makeAccordionSection('Asset', '(' + assetChanged + '/' + data.asset.length + ')', assetRows, false));

    var textChanged = countChanged(data.text);
    var textRows = data.text.map(function (d) {
      var extra = '<span class="diff-entry-field">' + esc(d.field) + '</span>' +
        (d.locale ? '<span class="diff-entry-locale">' + esc(d.locale) + '</span>' : '');
      return renderEntry(d, extra);
    }).join('');
    sections.push(makeAccordionSection('Text', '(' + textChanged + '/' + data.text.length + ')', textRows, false));

    var setChanged = data.set.changed;
    var setHtml = '<div class="diff-entry' + (setChanged ? '' : ' diff-entry-same') + '">' +
      '<span class="diff-entry-field">set_id</span>';
    if (setChanged) {
      setHtml += '<span class="diff-entry-old">' + esc(String(data.set.old_set_id ?? '\u2014') + (data.set.old_name ? ' (' + data.set.old_name + ')' : '')) + '</span>' +
        '<span class="diff-entry-arrow">\u2192</span>' +
        '<span class="diff-entry-new">' + esc(String(data.set.new_set_id ?? '\u2014') + (data.set.new_name ? ' (' + data.set.new_name + ')' : '')) + '</span>';
    } else {
      var setVal = data.set.new_set_id != null ? data.set.new_set_id : data.set.old_set_id;
      var setName = data.set.new_name || data.set.old_name;
      setHtml += '<span class="diff-entry-val">' + esc(String(setVal ?? '\u2014') + (setName ? ' (' + setName + ')' : '')) + '</span>';
    }
    setHtml += '</div>';
    sections.push(makeAccordionSection('Set', setChanged ? '(1/1)' : '(0/1)', setHtml, setChanged));

    results.innerHTML = '<div class="accordion-sections">' + sections.join('') + '</div>';
    CD._setupAccordion(results);
  }

  function makeAccordionSection(title, count, bodyHtml, open) {
    return '<div class="accordion-section' + (open ? ' open' : '') + '">' +
      '<div class="accordion-header">' + esc(title) + ' <span class="accordion-count">' + esc(count) + '</span></div>' +
      '<div class="accordion-body"><div class="accordion-body-inner">' + bodyHtml + '</div></div>' +
      '</div>';
  }

  CD._loadDiffVersions = loadDiffVersions;
  CD._fetchDiff = fetchDiff;
  CD._renderDiffResults = renderDiffResults;
  CD._makeAccordionSection = makeAccordionSection;
})();
