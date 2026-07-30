/* search.js — 前端第一遍解析 + chip 面板 + 搜索请求
   零依赖。 */

(function() {
  'use strict';

  var input     = document.getElementById('search-input');
  var panel     = document.getElementById('chip-panel');
  var hint      = document.getElementById('empty-hint');
  var status    = document.getElementById('parse-status');
  var searchBtn = document.getElementById('search-btn');
  var cardGrid  = document.getElementById('card-grid');

  // ── 当前解析结果（chip 交互的基础） ──────────────────────────────────

  var _lastAST = null;   // 最近一次 parse 的完整 AST

  // ═══════════════════════════════════════════════════════════════════
  // 第一遍解析引擎
  // ═══════════════════════════════════════════════════════════════════

  var QUOTES = {
    '"': '"', '\u201c': '\u201d', '\u201d': '\u201c',
    '\u201e': '\u201d', '\u00ab': '\u00bb',
  };

  function splitByTopLevel(text) {
    var orGroups = [], currentAnd = [], buf = '', warnings = [];
    var i = 0, n = text.length;
    while (i < n) {
      var ch = text[i];
      if (QUOTES.hasOwnProperty(ch)) {
        var close = QUOTES[ch]; buf += ch; i++;
        while (i < n) { buf += text[i]; if (text[i] === close) { i++; break; } i++; }
        if (i >= n && buf[buf.length-1] !== close) warnings.push({text: buf.trim(), reason: '引号未闭合'});
        continue;
      }
      if (ch === '\u300c') {
        buf += ch; i++;
        while (i < n && text[i] !== '\u300d') { buf += text[i]; i++; }
        if (i < n) { buf += text[i]; i++; }
        else { warnings.push({text: buf.trim(), reason: '「未闭合'}); }
        continue;
      }
      if (ch === '\u300d') { warnings.push({text: '\u300d', reason: '多余的 」'}); i++; continue; }
      if (ch === '&') {
        var t = buf.trim(); if (t) currentAnd.push(t); else warnings.push({text: '&', reason: '孤立的 &'});
        buf = ''; i++; while (i < n && text[i] === ' ') i++; continue;
      }
      if (ch === ' ') {
        var t = buf.trim(); if (t) currentAnd.push(t);
        if (currentAnd.length > 0) { orGroups.push(currentAnd); currentAnd = []; }
        buf = ''; i++; while (i < n && text[i] === ' ') i++; continue;
      }
      buf += ch; i++;
    }
    var t = buf.trim(); if (t) currentAnd.push(t);
    if (currentAnd.length > 0) orGroups.push(currentAnd);
    return { groups: orGroups, warnings: warnings };
  }

  function findTopLevelColon(text) {
    var i = 0, n = text.length;
    while (i < n) {
      var ch = text[i];
      if (ch === ':' || ch === '\uff1a') return i;
      if (QUOTES.hasOwnProperty(ch)) { var close = QUOTES[ch]; i++;
        while (i < n && text[i] !== close) i++; if (i < n) i++; continue; }
      if (ch === '\u300c') { i++; while (i < n && text[i] !== '\u300d') i++; if (i < n) i++; continue; }
      i++;
    }
    return -1;
  }

  function classifyUnit(text) {
    var colonAt = findTopLevelColon(text);
    if (colonAt < 0) return { kind: 'fulltext', value: text };
    var field = text.slice(0, colonAt), rest = text.slice(colonAt + 1);
    if (!field) return { kind: 'error', raw: text, reason: '缺少字段名' };
    var scopeIdx = rest.indexOf('\u300c');
    if (scopeIdx >= 0) {
      var prefix = rest.slice(0, scopeIdx);
      var closeIdx = rest.indexOf('\u300d', scopeIdx + 1);
      if (closeIdx < 0) return { kind: 'error', raw: text, reason: '「未闭合' };
      var innerText = rest.slice(scopeIdx + 1, closeIdx);
      return { kind: 'scope', field: field, prefix: prefix, inner: parseQuery(innerText) };
    }
    return { kind: 'field', field: field, value: rest };
  }

  function parseQuery(text) {
    var trimmed = text.trim();
    if (!trimmed) return { or_groups: [], warnings: [] };
    var splitResult = splitByTopLevel(trimmed);
    var orGroups = splitResult.groups.map(function(group) {
      return group.map(function(raw) { return classifyUnit(raw); });
    });
    return { or_groups: orGroups, warnings: splitResult.warnings };
  }

  // ═══════════════════════════════════════════════════════════════════
  // 渲染
  // ═══════════════════════════════════════════════════════════════════

  function doParse() {
    var q = input.value.trim();
    _lastAST = parseQuery(q);
    if (!q) { clearUI(); return; }
    hint.style.display = 'none';
    renderChips();
    updateStatus();
  }

  function clearUI() {
    panel.innerHTML = '';
    cardGrid.innerHTML = '';
    hint.style.display = '';
    status.textContent = '';
  }

  function updateStatus() {
    var total = 0, errors = 0;
    (_lastAST.or_groups || []).forEach(function(g) {
      g.forEach(function(u) { total++; if (u.kind === 'error') errors++; });
    });
    if (errors > 0) { status.textContent = total + ' 单元，' + errors + ' 错误'; status.className = 'nav-status error'; }
    else if (total > 0) { status.textContent = total + ' 单元'; status.className = 'nav-status'; }
    else { status.textContent = ''; status.className = 'nav-status'; }
  }

  function renderChips() {
    var groups = _lastAST.or_groups || [];
    if (groups.length === 0) { panel.innerHTML = ''; hint.style.display = ''; return; }
    var html = '';
    for (var gi = 0; gi < groups.length; gi++) {
      html += '<div class="chip-row" data-row="' + gi + '">';
      html += '<span class="chip-row-num">' + (gi+1) + '</span>';
      for (var ui = 0; ui < groups[gi].length; ui++) {
        if (ui > 0) html += '<span class="chip-and">&amp;</span>';
        html += chipHTML(groups[gi][ui], gi, ui);
      }
      html += '<span class="chip-row-add" data-action="add-row" data-after="' + gi + '">+</span>';
      html += '</div>';
    }
    panel.innerHTML = html;
    bindChipEvents();
  }

  function chipHTML(unit, gi, ui) {
    var cls = 'chip chip-kind-' + unit.kind;
    var field = '', value = '', extra = '';
    switch (unit.kind) {
      case 'fulltext': value = esc(unit.value); break;
      case 'field': field = esc(unit.field); value = esc(unit.value); break;
      case 'scope':
        field = esc(unit.field);
        if (unit.prefix) field = esc(unit.prefix) + field;
        value = esc(flatScope(unit));
        break;
      case 'error': field = '错误'; value = esc(unit.raw); extra = '<span class="chip-error-msg">' + esc(unit.reason) + '</span>'; break;
    }
    var h = '<span class="' + cls + '" data-row="' + gi + '" data-unit="' + ui + '">';
    if (field) { h += '<span class="chip-field">' + field + '</span>'; if (value) h += '<span class="chip-sep">:</span>'; }
    if (value) h += '<span class="chip-value">' + value + '</span>';
    h += extra;
    h += '<button class="chip-delete" data-action="delete" data-row="' + gi + '" data-unit="' + ui + '">&times;</button>';
    h += '</span>';
    return h;
  }

  function flatScope(scope) {
    if (!scope.inner || !scope.inner.or_groups) return '';
    return scope.inner.or_groups.map(function(g) {
      return g.map(function(u) { return u.value || ''; }).join(' & ');
    }).join(' OR ');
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
    var groups = _lastAST.or_groups || [];
    if (gi >= groups.length) return;
    var group = groups[gi];
    if (ui >= group.length) return;
    var unit = group[ui];
    var raw = unit.raw || '';
    if (!raw && unit.kind === 'fulltext') raw = unit.value;
    if (!raw && unit.kind === 'field') raw = unit.field + ':' + unit.value;
    if (!raw && unit.kind === 'scope') raw = unit.field + ':' + (unit.prefix||'') + '\u300c' + flatScope(unit) + '\u300d';
    if (raw) { input.value = removeUnitText(input.value, raw, gi, ui, groups); doParse(); }
  }

  function removeUnitText(q, raw, gi, ui, groups) {
    var idx = q.indexOf(raw);
    if (idx < 0) return q.replace(raw, '').replace(/\s+/g, ' ').replace(/\s*&\s*&\s*/g, '&').replace(/^\s*&\s*|\s*&\s*$/g, '').trim();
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

  function getEnabledAST() {
    /* 从 _lastAST 中滤除 disabled chip 对应的单元，返回干净的 AST。 */
    if (!_lastAST || !_lastAST.or_groups) return { or_groups: [] };

    var disabledSet = {};
    panel.querySelectorAll('.chip.disabled').forEach(function(chip) {
      var r = chip.dataset.row, u = chip.dataset.unit;
      disabledSet[r + ',' + u] = true;
    });

    var result = [];
    (_lastAST.or_groups || []).forEach(function(group, gi) {
      var enabled = [];
      group.forEach(function(unit, ui) {
        if (!disabledSet[gi + ',' + ui]) enabled.push(unit);
      });
      if (enabled.length > 0) result.push(enabled);
    });
    return { or_groups: result };
  }

  function doSearch() {
    var ast = getEnabledAST();
    if (!ast.or_groups.length) {
      cardGrid.innerHTML = '<div style="text-align:center;color:var(--color-text-muted);padding:40px">没有启用的搜索条件</div>';
      return;
    }

    status.textContent = '搜索中…';
    status.className = 'nav-status';

    fetch('/api/cards/search', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(ast),
    })
      .then(function(r) { return r.json(); })
      .then(function(data) {
        renderCards(data);
        status.textContent = (data.cards || []).length + ' 张卡牌';
        status.className = 'nav-status';
      })
      .catch(function(err) {
        status.textContent = '搜索失败';
        status.className = 'nav-status error';
      });
  }

  function renderCards(data) {
    var cards = data.cards || [];
    if (!cards.length) {
      cardGrid.innerHTML = '<div style="text-align:center;color:var(--color-text-muted);padding:40px">没有找到匹配的卡牌</div>';
      return;
    }
    var html = '';
    cards.forEach(function(card) {
      html += '<div class="card-placeholder">'
        + '<span class="name">' + esc(card.name || '卡牌 #' + card.dbf_id) + '</span>'
        + '<span>' + (card.dbf_id || '') + '</span>'
        + '</div>';
    });
    cardGrid.innerHTML = html;
  }

  // ═══════════════════════════════════════════════════════════════════
  // 初始化
  // ═══════════════════════════════════════════════════════════════════

  // 输入 → 实时解析
  input.addEventListener('input', doParse);
  // Enter → 搜索
  input.addEventListener('keydown', function(e) {
    if (e.key === 'Enter') { e.preventDefault(); doSearch(); }
  });
  // 搜索按钮
  searchBtn.addEventListener('click', doSearch);

  // URL 只做初始加载，后续不自动同步
  function readURL() {
    var m = window.location.search.match(/[?&]q=([^&]*)/);
    return m ? decodeURIComponent(m[1]) : '';
  }
  var q0 = readURL();
  if (q0) { input.value = q0; doParse(); }

  function esc(s) { var d = document.createElement('div'); d.textContent = String(s ?? ''); return d.innerHTML; }
})();
