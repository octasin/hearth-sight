/* chips.js — 搜索词切割 + chip 渲染/交互 */
(function() {
  'use strict';

  var HS = window.HSCards = window.HSCards || {};

  var QUOTES = {
    '"': '"', '\u201c': '\u201d', '\u201d': '\u201c',
    '\u201e': '\u201d', '\u00ab': '\u00bb',
  };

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
    var el = HS.el;
    var q = el.input.value.trim();
    if (!q) { HS.lastGroups = []; clearUI(); return; }
    HS.lastGroups = splitByTopLevel(q);
    el.hint.style.display = 'none';
    renderChips();
  }

  function clearChips() {
    HS.lastGroups = null;
    HS.el.panel.innerHTML = '';
    var oldWarn = HS.el.panel.querySelector('.backend-warnings');
    if (oldWarn) oldWarn.remove();
  }

  function clearUI() {
    HS.el.panel.innerHTML = '';
    if (HS.gridCtrl) { HS.gridCtrl.clear(); HS.gridCtrl = null; }
    HS.el.cardGrid.innerHTML = '';
    HS.el.hint.style.display = '';
    HS.el.status.textContent = '';
    var oldWarn = HS.el.panel.querySelector('.backend-warnings');
    if (oldWarn) oldWarn.remove();
  }

  function renderChips() {
    var groups = HS.lastGroups || [];
    if (groups.length === 0) { HS.el.panel.innerHTML = ''; HS.el.hint.style.display = ''; return; }

    var html = '';
    for (var gi = 0; gi < groups.length; gi++) {
      html += '<div class="chip-row" data-row="' + gi + '">';
      html += '<span class="chip-row-num">' + (gi + 1) + '</span>';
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
    HS.el.panel.innerHTML = html;
    bindChipEvents();
  }

  // ═══════════════════════════════════════════════════════════════════
  // Chip 交互
  // ═══════════════════════════════════════════════════════════════════

  function bindChipEvents() {
    HS.el.panel.querySelectorAll('.chip').forEach(function(chip) {
      chip.addEventListener('click', function(e) {
        if (e.target.closest('[data-action]')) return;
        chip.classList.toggle('disabled');
      });
    });
    HS.el.panel.querySelectorAll('.chip-delete').forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        deleteUnit(+btn.dataset.row, +btn.dataset.unit);
      });
    });
    HS.el.panel.querySelectorAll('.chip-row-add').forEach(function(btn) {
      btn.addEventListener('click', function(e) {
        e.stopPropagation();
        HS.el.input.value = HS.el.input.value.trimEnd() + ' ';
        HS.el.input.focus();
        doParse();
      });
    });
    HS.el.panel.querySelectorAll('.chip-row-num').forEach(function(num) {
      num.addEventListener('click', function(e) { e.stopPropagation(); HS.el.input.focus(); });
    });
  }

  function deleteUnit(gi, ui) {
    var groups = HS.lastGroups || [];
    if (gi >= groups.length) return;
    var group = groups[gi];
    if (ui >= group.length) return;
    var raw = group[ui];
    HS.el.input.value = removeUnitText(HS.el.input.value, raw, gi, ui, groups);
    doParse();
  }

  function removeUnitText(q, raw, gi, ui, groups) {
    var idx = q.indexOf(raw);
    if (idx < 0) return q.replace(raw, '').replace(/\s+/g, ' ').trim();
    var before = q.slice(0, idx), after = q.slice(idx + raw.length);
    var group = groups[gi];
    if (ui > 0 && ui < group.length - 1) after = after.replace(/^\s*&\s*/, '');
    else if (ui > 0) before = before.replace(/\s*&\s*$/, '');
    else if (ui < group.length - 1) after = after.replace(/^\s*&\s*/, '');
    if (group.length === 1) { before = before.replace(/\s+$/, ''); after = after.replace(/^\s+/, ''); }
    return (before + ' ' + after).replace(/\s+/g, ' ').trim();
  }

  function getEnabledGroups() {
    var disabledSet = {};
    HS.el.panel.querySelectorAll('.chip.disabled').forEach(function(chip) {
      disabledSet[chip.dataset.row + ',' + chip.dataset.unit] = true;
    });
    var result = [];
    (HS.lastGroups || []).forEach(function(group, gi) {
      var enabled = [];
      group.forEach(function(unit, ui) {
        if (!disabledSet[gi + ',' + ui]) enabled.push(unit);
      });
      if (enabled.length > 0) result.push(enabled);
    });
    return result;
  }

  function renderBackendWarnings(warnings) {
    var old = HS.el.panel.querySelector('.backend-warnings');
    if (old) old.remove();
    if (!warnings.length) return;
    var div = document.createElement('div');
    div.className = 'backend-warnings';
    var html = warnings.map(function(w) {
      var prefix = '';
      if (w.group_idx != null) {
        prefix = '第' + (w.group_idx + 1) + '组第' + (w.unit_idx + 1) + '项: ';
      }
      return '<span class="backend-warn-item">' + prefix + esc(w.reason) + '</span>';
    }).join('');
    div.innerHTML = html;
    HS.el.panel.appendChild(div);
  }

  // 导出
  HS.splitByTopLevel = splitByTopLevel;
  HS.doParse = doParse;
  HS.clearChips = clearChips;
  HS.clearUI = clearUI;
  HS.getEnabledGroups = getEnabledGroups;
  HS.renderBackendWarnings = renderBackendWarnings;
})();
