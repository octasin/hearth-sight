/* autocomplete.js — 搜索框字段名/右值前缀补全（纯下拉，不动 contenteditable）。 */
(function() {
  'use strict';

  var _DEBOUNCE_MS = 200;
  var _FIELD_LIMIT = 8;

  function isWordBoundary(ch) {
    return ch === ' ' || ch === '&' || ch === '>' || ch === '<';
  }

  // ═══════════════════════════════════════════════════════════════
  // 当前位置的词信息
  // ═══════════════════════════════════════════════════════════════

  function getWordAtCursor(input) {
    var pos = input.selectionStart;
    var text = input.value;
    if (pos == null) return null;

    // 向前扫描
    var start = pos;
    while (start > 0 && !isWordBoundary(text[start - 1])) start--;
    // 向后扫描
    var end = pos;
    while (end < text.length && !isWordBoundary(text[end])) end++;

    var word = text.slice(start, end);
    if (!word) return null;

    var colonIdx = word.indexOf(':');
    var fullWidthColon = word.indexOf('\uff1a');
    if (fullWidthColon >= 0 && (colonIdx < 0 || fullWidthColon < colonIdx)) {
      colonIdx = fullWidthColon;
    }

    // 光标在词内的偏移
    var cursorInWord = pos - start;

    if (colonIdx < 0) {
      // 无冒号 → 字段名位置
      // 剥掉 hop 残留的 - 与反跳 ^ 前缀（链前缀中 > 是词边界，不进词）
      var fieldText = word;
      var fieldStart = start;
      if (fieldText.startsWith('-')) { fieldText = fieldText.slice(1); fieldStart += 1; }
      if (fieldText.endsWith('-')) { fieldText = fieldText.slice(0, -1); }
      var first = fieldText.charAt(0);
      if (first === '^' || first === '\uff3e') { fieldText = fieldText.slice(1); fieldStart += 1; }
      return {
        kind: 'field',
        text: fieldText,
        start: fieldStart,
        end: fieldText ? fieldStart + fieldText.length : end,
      };
    } else if (cursorInWord <= colonIdx) {
      // 光标在冒号之前 → 字段名（只取冒号前部分）
      var fieldPart = word.slice(0, colonIdx);
      return {
        kind: 'field',
        text: fieldPart,
        start: start,
        end: start + colonIdx, // 只替换冒号前的部分
      };
    } else {
      // 光标在冒号之后 → 右值
      var fieldName = word.slice(0, colonIdx);
      var valuePart = word.slice(colonIdx + 1);
      // 剥掉 「」 用于查询
      var queryText = valuePart;
      var valStart = start + colonIdx + 1;
      var valEnd = end;
      if (queryText.startsWith('\u300c')) {
        queryText = queryText.slice(1);
        valStart += 1;
      }
      if (queryText.endsWith('\u300d')) {
        queryText = queryText.slice(0, -1);
        valEnd -= 1;
      }
      return {
        kind: 'value',
        text: queryText,
        field: fieldName,
        start: valStart,
        end: valEnd,
      };
    }
  }

  // ═══════════════════════════════════════════════════════════════
  // 下拉渲染
  // ═══════════════════════════════════════════════════════════════

  function renderDropdown(dropdown, items, activeIdx, opts) {
    // opts: {kind: 'field'|'value'}
    var html = '';
    for (var i = 0; i < items.length; i++) {
      var item = items[i];
      var cls = i === activeIdx ? 'ac-dropdown-item active' : 'ac-dropdown-item';
      if (opts.kind === 'field') {
        html += '<div class="' + cls + '" data-index="' + i + '">'
          + '<span class="ac-name">' + esc(item.name) + '</span>'
          + '<span class="ac-type">' + esc(item.detail || item.type) + '</span>'
          + '</div>';
      } else {
        html += '<div class="' + cls + '" data-index="' + i + '">'
          + '<span class="ac-name">' + esc(item.label) + '</span>'
          + '<span class="ac-type">#' + esc(String(item.value)) + '</span>'
          + '</div>';
      }
    }
    dropdown.innerHTML = html;
  }

  // ═══════════════════════════════════════════════════════════════
  // SearchAutocomplete
  // ═══════════════════════════════════════════════════════════════

  window.SearchAutocomplete = function(input, dropdownEl) {
    this._input = input;
    this._dropdown = dropdownEl;
    this._matches = [];
    this._activeIdx = -1;
    this._timer = null;
    this._requestId = 0;
    this._kind = 'field'; // 'field' | 'value'

    var self = this;

    input.addEventListener('input', function() { self._check(); });
    input.addEventListener('click', function() { self._check(); });
    input.addEventListener('keyup', function(e) {
      if (e.key === 'ArrowLeft' || e.key === 'ArrowRight') self._check();
    });

    input.addEventListener('keydown', function(e) { self._handleKeydown(e); });

    dropdownEl.addEventListener('mousedown', function(e) {
      e.preventDefault();
      var item = e.target.closest('.ac-dropdown-item');
      if (!item) return;
      var idx = parseInt(item.dataset.index);
      if (idx >= 0 && idx < self._matches.length) {
        self._selectMatch(self._matches[idx]);
      }
    });
  };

  function _lastIndexOfAny(text, chars, endPos) {
    var best = -1;
    for (var i = 0; i < chars.length; i++) {
      var idx = text.lastIndexOf(chars[i], endPos);
      if (idx > best) best = idx;
    }
    return best;
  }

  // 如果当前词看起来像字段名，但光标在 「」作用域内（:「...」），重归类为右值
  function reclassifyIfInScope(pos, text) {
    if (pos.kind !== 'field') return pos;
    var before = text.slice(0, pos.start);
    var bracket = before.lastIndexOf('\u300c');
    if (bracket < 0) return pos;
    var colon = _lastIndexOfAny(before, [':', '\uff1a'], bracket);
    if (colon < 0) return pos;
    var fnStart = colon - 1;
    while (fnStart > 0 && !isWordBoundary(text[fnStart - 1])) fnStart--;
    return {
      kind: 'value',
      text: pos.text,
      field: text.slice(fnStart, colon),
      start: pos.start,
      end: pos.end,
    };
  }

  SearchAutocomplete.prototype._check = function() {
    var self = this;
    clearTimeout(this._timer);
    this._timer = setTimeout(function() {
      var pos = getWordAtCursor(self._input);
      if (!pos) { self._hideDropdown(); return; }
      pos = reclassifyIfInScope(pos, self._input.value);

      self._kind = pos.kind;
      self._cursorPos = pos;
      var reqId = ++self._requestId;

      var url;
      if (pos.kind === 'field') {
        if (!pos.text) { self._hideDropdown(); return; }
        url = '/api/search/fields?q=' + encodeURIComponent(pos.text) + '&limit=' + _FIELD_LIMIT;
      } else {
        if (!pos.field) { self._hideDropdown(); return; }
        url = '/api/search/values?field=' + encodeURIComponent(pos.field) + '&q=' + encodeURIComponent(pos.text);
      }

      fetch(url)
        .then(function(r) { return r.json(); })
        .then(function(data) {
          if (reqId !== self._requestId) return;
          if (pos.kind === 'field') {
            self._matches = (data.fields || []).slice(0, _FIELD_LIMIT);
          } else {
            self._matches = data.values || [];
          }
          self._activeIdx = 0;
          if (self._matches.length) self._showDropdown();
          else self._hideDropdown();
        })
        .catch(function() { self._hideDropdown(); });
    }, _DEBOUNCE_MS);
  };

  SearchAutocomplete.prototype._showDropdown = function() {
    var input = this._input;
    var dropdown = this._dropdown;

    renderDropdown(dropdown, this._matches, this._activeIdx, {kind: this._kind});

    // 定位：光标下方
    // 用 textarea 技巧测量光标位置
    var pos = this._cursorPos;
    var textBefore = input.value.slice(0, pos.start);

    // 创建测量元素
    var measurer = document.createElement('span');
    measurer.style.cssText = 'position:absolute;visibility:hidden;white-space:pre;font:inherit;';
    measurer.textContent = textBefore;
    document.body.appendChild(measurer);
    var x = measurer.getBoundingClientRect().width;
    document.body.removeChild(measurer);

    var inputRect = input.getBoundingClientRect();
    var lineHeight = parseFloat(getComputedStyle(input).lineHeight) || 20;

    dropdown.style.top = (inputRect.height - 4) + 'px';
    dropdown.style.left = Math.min(x, inputRect.width - 200) + 'px';
    dropdown.classList.add('show');
  };

  SearchAutocomplete.prototype._hideDropdown = function() {
    this._dropdown.classList.remove('show');
    this._matches = [];
    this._activeIdx = -1;
  };

  SearchAutocomplete.prototype._handleKeydown = function(e) {
    var dropdown = this._dropdown;
    if (!dropdown.classList.contains('show') || !this._matches.length) return;

    if (e.key === 'ArrowDown') {
      e.preventDefault();
      this._activeIdx = (this._activeIdx + 1) % this._matches.length;
      this._updateActive();
    } else if (e.key === 'ArrowUp') {
      e.preventDefault();
      this._activeIdx = (this._activeIdx - 1 + this._matches.length) % this._matches.length;
      this._updateActive();
    } else if (e.key === 'Tab' || e.key === 'Enter') {
      e.preventDefault();
      e.stopImmediatePropagation();
      var idx = this._activeIdx >= 0 ? this._activeIdx : 0;
      if (idx < this._matches.length) {
        this._selectMatch(this._matches[idx]);
      }
    } else if (e.key === 'Escape') {
      e.preventDefault();
      this._hideDropdown();
    }
  };

  SearchAutocomplete.prototype._updateActive = function() {
    var items = this._dropdown.querySelectorAll('.ac-dropdown-item');
    for (var i = 0; i < items.length; i++) {
      items[i].classList.toggle('active', i === this._activeIdx);
    }
  };

  SearchAutocomplete.prototype._selectMatch = function(match) {
    this._hideDropdown();
    var input = this._input;
    var pos = this._cursorPos;

    if (this._kind === 'field') {
      // 只替换字段名，不加冒号
      var before = input.value.slice(0, pos.start);
      var after = input.value.slice(pos.end);
      input.value = before + match.name + after;
      var newPos = pos.start + match.name.length;
      input.setSelectionRange(newPos, newPos);
    } else {
      // 替换右值
      var before2 = input.value.slice(0, pos.start);
      var after2 = input.value.slice(pos.end);
      input.value = before2 + match.label + after2;
      var newPos2 = pos.start + match.label.length;
      input.setSelectionRange(newPos2, newPos2);
    }

    input.focus();
  };

  // ═══════════════════════════════════════════════════════════════
  // OrderAutocomplete — 排序输入框字段名补全
  // ═══════════════════════════════════════════════════════════════

  window.OrderAutocomplete = function(input, dropdownEl) {
    this._input = input;
    this._dropdown = dropdownEl;
    this._matches = [];
    this._activeIdx = -1;
    this._timer = null;
    this._requestId = 0;

    var self = this;

    input.addEventListener('input', function() { self._check(); });
    input.addEventListener('focus', function() { self._check(); });

    input.addEventListener('keydown', function(e) {
      if (!dropdownEl.classList.contains('show') || !self._matches.length) return;
      if (e.key === 'ArrowDown') {
        e.preventDefault();
        self._activeIdx = (self._activeIdx + 1) % self._matches.length;
        self._updateActive();
      } else if (e.key === 'ArrowUp') {
        e.preventDefault();
        self._activeIdx = (self._activeIdx - 1 + self._matches.length) % self._matches.length;
        self._updateActive();
      } else if (e.key === 'Tab' || e.key === 'Enter') {
        e.preventDefault();
        var idx = self._activeIdx >= 0 ? self._activeIdx : 0;
        if (idx < self._matches.length) self._selectMatch(self._matches[idx]);
      } else if (e.key === 'Escape') {
        self._hideDropdown();
      }
    });

    input.addEventListener('blur', function() {
      setTimeout(function() { self._hideDropdown(); }, 150);
    });

    dropdownEl.addEventListener('mousedown', function(e) {
      e.preventDefault();
      var item = e.target.closest('.ac-dropdown-item');
      if (!item) return;
      var idx = parseInt(item.dataset.index);
      if (idx >= 0 && idx < self._matches.length) self._selectMatch(self._matches[idx]);
    });
  };

  OrderAutocomplete.prototype._check = function() {
    var self = this;
    clearTimeout(this._timer);
    this._timer = setTimeout(function() {
      var q = self._input.value.trim();
      if (!q) { self._hideDropdown(); return; }
      var reqId = ++self._requestId;
      fetch('/api/search/fields?q=' + encodeURIComponent(q) + '&limit=' + _FIELD_LIMIT)
        .then(function(r) { return r.json(); })
        .then(function(data) {
          if (reqId !== self._requestId) return;
          self._matches = (data.fields || []).slice(0, _FIELD_LIMIT);
          self._activeIdx = 0;
          if (self._matches.length) self._showDropdown();
          else self._hideDropdown();
        })
        .catch(function() { self._hideDropdown(); });
    }, _DEBOUNCE_MS);
  };

  OrderAutocomplete.prototype._showDropdown = function() {
    var rect = this._input.getBoundingClientRect();
    var html = '';
    for (var i = 0; i < this._matches.length; i++) {
      var m = this._matches[i];
      var cls = i === this._activeIdx ? 'ac-dropdown-item active' : 'ac-dropdown-item';
      html += '<div class="' + cls + '" data-index="' + i + '">'
        + '<span class="ac-name">' + esc(m.name) + '</span>'
        + '<span class="ac-type">' + esc(m.detail || m.type) + '</span>'
        + '</div>';
    }
    this._dropdown.innerHTML = html;
    this._dropdown.style.top = (rect.height + 4) + 'px';
    this._dropdown.style.left = '0';
    this._dropdown.classList.add('show');
  };

  OrderAutocomplete.prototype._hideDropdown = function() {
    this._dropdown.classList.remove('show');
    this._matches = [];
    this._activeIdx = -1;
  };

  OrderAutocomplete.prototype._updateActive = function() {
    var items = this._dropdown.querySelectorAll('.ac-dropdown-item');
    for (var i = 0; i < items.length; i++) {
      items[i].classList.toggle('active', i === this._activeIdx);
    }
  };

  OrderAutocomplete.prototype._selectMatch = function(match) {
    this._hideDropdown();
    this._input.value = match.name;
  };

})();
