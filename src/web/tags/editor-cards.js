// ── Tab: Cards ──
var valueLabels = {};
var cardTagType = '';
var _cardGrid = null;
var _activeChipValue = '';
var _scopeFilter = '';
var _versionId = null;
var _versions = [];

// ── Card filter chips ──
function buildCardFilterChips(data) {
  var vtype = tagData.type;
  var dist = data.value_distribution || {};
  var labels = data.value_labels || {};
  var container = document.getElementById('card-filter-chips');
  var chips = [];

  if (vtype === 'bool') {
    var has0 = '0' in dist, has1 = '1' in dist;
    var hasGt1 = Object.keys(dist).some(function(k) { return parseInt(k) > 1; });
    if (has0) chips.push({label: '= 0', value: '0'});
    if (has1) chips.push({label: '= 1', value: '1'});
    if (hasGt1) chips.push({label: '> 1', value: '>1'});
  } else if (vtype === 'enum' || vtype === 'bitfield') {
    // Labeled values first, sorted by value
    var labeledKeys = Object.keys(labels).filter(function(v) { return v in dist; });
    labeledKeys.sort(function(a, b) { return parseInt(a) - parseInt(b); });
    labeledKeys.forEach(function(v) { chips.push({label: labels[v], value: v}); });
    // Unlabeled values
    var unknown = Object.keys(dist).filter(function(v) { return !(v in labels); });
    if (unknown.length) chips.push({label: '其他值 (' + unknown.length + ')', value: unknown.join('|')});
  } else {
    // scalar / card_id / deck_id / etc — top 10 by count
    var entries = Object.entries(dist);
    entries.sort(function(a, b) { return b[1] - a[1]; });
    var top = entries.slice(0, 10);
    top.forEach(function(e) {
      var label = labels[e[0]] ? labels[e[0]] + ' [' + e[0] + ']' : e[0];
      chips.push({label: label, value: e[0]});
    });
    if (entries.length > 10) {
      var remain = entries.length - 10;
      // Build pipe-separated list of remaining values so filter still works if user clicks "..."
      var remainValues = entries.slice(10).map(function(e) { return e[0]; }).join('|');
      chips.push({label: '…' + remain + ' more', value: remainValues});
    }
  }

  var prevActive = _activeChipValue;
  _activeChipValue = '';
  container.innerHTML = chips.length
    ? chips.map(function(c) { return '<span class="card-filter-chip" data-val="' + esc(c.value) + '">' + esc(c.label) + '</span>'; }).join('')
    : '';

  // Restore active chip after rebuild (e.g. after reload with filter)
  if (prevActive) {
    var activeEl = container.querySelector('.card-filter-chip[data-val="' + esc(prevActive) + '"]');
    if (activeEl) { activeEl.classList.add('on'); _activeChipValue = prevActive; }
  }
}

// Chip click → set filter and reload
document.getElementById('card-filter-chips').addEventListener('click', function(e) {
  var chip = e.target.closest('.card-filter-chip');
  if (!chip) return;
  var wasOn = chip.classList.contains('on');
  this.querySelectorAll('.card-filter-chip').forEach(function(c) { c.classList.remove('on'); });

  if (wasOn) {
    _activeChipValue = '';
    document.getElementById('val-filter').value = '';
  } else {
    _activeChipValue = chip.dataset.val;
    chip.classList.add('on');
    document.getElementById('val-filter').value = _activeChipValue;
  }
  if (_cardGrid) _cardGrid.reload();
});

// Scope chip toggle (exclusive)
document.getElementById('scope-chips').addEventListener('click', function(e) {
  var chip = e.target.closest('.card-filter-chip');
  if (!chip) return;
  var scope = chip.dataset.scope;
  var wasOn = chip.classList.contains('on');
  this.querySelectorAll('.card-filter-chip').forEach(function(c) { c.classList.remove('on'); });
  if (wasOn) {
    _scopeFilter = '';
  } else {
    _scopeFilter = scope;
    chip.classList.add('on');
  }
  if (_cardGrid) _cardGrid.reload();
});

function computeValueDisplay(val, vtype, labels) {
  if (!labels || !Object.keys(labels).length) return '[ ' + val + ' ]';
  if (vtype === 'bitfield') {
    var names = [];
    var v = parseInt(val);
    var orig = v;
    Object.keys(labels).sort(function(a, b) { return a - b; }).forEach(function(k) {
      var b = parseInt(k);
      if (b !== 0 && (v & b) === b) { names.push(labels[k]); v &= ~b; }
    });
    if (names.length) return names.join(' ') + ' [' + orig + ']';
    return '[ ' + orig + ' ]';
  }
  return labels[String(val)] ? labels[String(val)] + ' [' + val + ']' : '[ ' + val + ' ]';
}

function refreshCardValues() {
  if (!_cardGrid) return;
  var labels = valueLabels, vtype = cardTagType;
  _cardGrid.refresh(function(el, card) {
    if (card.value_display === undefined) return;
    var overlay = el.querySelector('.card-cell-overlay');
    if (overlay) overlay.textContent = computeValueDisplay(card.value, vtype, labels);
  });
}

function initCardGrid() {
  if (_cardGrid) return;
  _cardGrid = CardGrid.render(document.getElementById('card-waterfall'), {
    badges: function(c) {
      var b = [];
      if (!c.is_reference || c.is_power_keyword) b.push({text: 'pk', cls: 'badge-green'});
      if (c.is_reference) b.push({text: 'r', cls: 'badge-red'});
      return b;
    },
    fetch: function(offset) {
      var params = new URLSearchParams();
      var vf = document.getElementById('val-filter').value;
      if (vf) params.set('value_filter', vf);
      if (_scopeFilter) params.set('scope', _scopeFilter);
      if (_versionId) params.set('version_id', _versionId);
      params.set('offset', offset);
      params.set('limit', '50');
      return fetch('/api/tags/' + tagId + '/cards?' + params)
        .then(function(r) { return r.json(); });
    },
    renderCell: function(c) {
      var h = '';
      if (c.has_image) {
        h = '<div class="card-cell-image"><img src="/images/current/' + c.dbf_id + '.webp?v=' + (window._imageVersion || '') + '" alt="" loading="lazy">';
        if (c.value_display) h += '<div class="card-cell-overlay">' + esc(c.value_display) + '</div>';
        h += '</div>';
      } else {
        h = '<span class="no-img"><div class="no-img-inner">'
          + '<div class="no-img-id">#' + esc(c.dbf_id) + ' · ' + esc(c.guid || '') + '</div>'
          + (c.name ? '<div class="no-img-name">' + esc(c.name) + '</div>' : '')
          + (c.html_text ? '<div class="no-img-text">' + c.html_text + '</div>' : '')
          + '</div>';
        if (c.value_display) h += '<div class="card-cell-overlay">' + esc(c.value_display) + '</div>';
        h += '</span>';
      }
      return h;
    },
    onClick: function(c) { CardDrawer.open(c.dbf_id, _versionId); },
    onContextMenu: function(c) {
      var url = '/web/detail/index.html?dbf=' + c.dbf_id;
      if (_versionId) url += '&version_id=' + _versionId;
      window.open(url, '_blank');
    },
    onFirstLoad: function(data) {
      window._valDist = data.value_distribution || {};
      window._valLabels = data.value_labels || {};
      valueLabels = data.value_labels || {};
      cardTagType = tagData ? tagData.type : '';
      buildCardFilterChips(data);
      if (!_versions.length) setupVersionAutocomplete();
    },
    onPage: function(s) {
      document.getElementById('cards-info').textContent =
        '共 ' + s.total.toLocaleString() + ' 张 · dbf_id 升序 · ' + s.loaded.toLocaleString() + ' / ' + s.total.toLocaleString();
    },
    scrollContainer: document.getElementById('pane-cards'),
  });
}

// ── Version autocomplete ──
function setupVersionAutocomplete() {
  fetch('/api/versions')
    .then(function(r) { return r.json(); })
    .then(function(data) {
      _versions = data.versions || [];
      window._imageVersion = _versions[0] && _versions[0].name || '';
      var input = document.getElementById('version-ac-input');
      var dropdown = document.getElementById('version-ac-dropdown');
      var clearBtn = document.getElementById('version-ac-clear');
      var latest = _versions[0] && _versions[0].name;
      if (latest) input.placeholder = '最新版本 (' + latest + ')';

      var matches = [], activeIdx = -1;

      function filter() {
        var q = input.value.trim();
        if (!q || (_versionId && _versions.find(function(x) { return x.id === _versionId; }) || {}).name === q) {
          dropdown.classList.remove('show'); return;
        }
        var qLower = q.toLowerCase();
        matches = [];
        for (var i = 0; i < _versions.length; i++) {
          if (_versions[i].name.toLowerCase().indexOf(qLower) === 0) matches.push(_versions[i]);
        }
        activeIdx = -1;
        renderDropdown();
      }

      function renderDropdown() {
        if (!matches.length) {
          dropdown.innerHTML = '<div style="padding:6px 10px;font-size:var(--text-xs);color:var(--color-text-muted);text-align:center;">无匹配版本</div>';
        } else {
          var q = input.value.trim();
          var html = '';
          for (var i = 0; i < matches.length; i++) {
            var v = matches[i], cls = i === activeIdx ? 'filter-dropdown-item active' : 'filter-dropdown-item';
            var nameHtml = '<span>' + esc(v.name) + '</span>';
            if (q) {
              var idx2 = v.name.toLowerCase().indexOf(q.toLowerCase());
              if (idx2 === 0) nameHtml = '<span><span class="fval">' + esc(v.name.substring(0, q.length)) + '</span>' + esc(v.name.substring(q.length)) + '</span>';
            }
            html += '<div class="' + cls + '" data-val="' + v.id + '" data-name="' + esc(v.name) + '">' + nameHtml + '</div>';
          }
          dropdown.innerHTML = html;
        }
        dropdown.classList.add('show');
      }

      var filterTimer;
      function debouncedFilter() { clearTimeout(filterTimer); filterTimer = setTimeout(filter, 150); }
      input.addEventListener('input', debouncedFilter);
      input.addEventListener('focus', filter);

      input.addEventListener('keydown', function(e) {
        if (e.key === 'ArrowDown') { e.preventDefault(); activeIdx = matches.length ? (activeIdx + 1) % matches.length : -1; renderDropdown(); }
        else if (e.key === 'ArrowUp') { e.preventDefault(); activeIdx = matches.length ? (activeIdx - 1 + matches.length) % matches.length : -1; renderDropdown(); }
        else if ((e.key === 'Enter' || e.key === 'Tab') && dropdown.classList.contains('show') && matches.length) {
          e.preventDefault();
          var idx = activeIdx >= 0 ? activeIdx : 0;
          selectVersion(matches[idx]);
        } else if (e.key === 'Escape') { dropdown.classList.remove('show'); input.blur(); }
      });

      input.addEventListener('blur', function() {
        setTimeout(function() {
          dropdown.classList.remove('show');
          if (_versionId) { var v = _versions.find(function(x) { return x.id === _versionId; }); input.value = v ? v.name : ''; }
          else input.value = '';
        }, 150);
      });

      dropdown.addEventListener('mousedown', function(e) {
        e.preventDefault();
        var item = e.target.closest('.filter-dropdown-item');
        if (!item) return;
        var v = {id: parseInt(item.dataset.val), name: item.dataset.name};
        selectVersion(v);
      });

      function selectVersion(v) {
        _versionId = v.id;
        input.value = v.name;
        dropdown.classList.remove('show');
        matches = []; activeIdx = -1;
        clearBtn.style.display = 'block';
        if (_cardGrid) _cardGrid.reload();
      }

      clearBtn.addEventListener('mousedown', function(e) {
        e.preventDefault();
        _versionId = null;
        input.value = '';
        clearBtn.style.display = 'none';
        matches = []; activeIdx = -1;
        if (_cardGrid) _cardGrid.reload();
      });

      document.addEventListener('mousedown', function closeVD(e) {
        if (!document.getElementById('version-ac-wrap').contains(e.target)) {
          dropdown.classList.remove('show');
        }
      });
    });
}

// ── Value filter dropdown ──
var valFilterTimer;
document.getElementById('val-filter').addEventListener('input', function() {
  var self = this;
  clearTimeout(valFilterTimer);
  valFilterTimer = setTimeout(function() {
  if (_activeChipValue) return; // chip is setting the value, suppress dropdown
  // Clear chip selection on manual typing
  document.getElementById('card-filter-chips').querySelectorAll('.card-filter-chip').forEach(function(c) { c.classList.remove('on'); });
  _activeChipValue = '';

  var tokens = self.value.split(/[\s|&]+/);
  var last = tokens[tokens.length - 1].replace(/[><=!-]/g, '');
  var dropdown = document.getElementById('val-dropdown');
  if (!last || !window._valDist) { dropdown.classList.remove('show'); return; }
  var entries = Object.entries(window._valDist);
  var matches = entries.filter(function(e) { return e[0].indexOf(last) === 0; });
  if (!matches.length) { dropdown.classList.remove('show'); return; }
  dropdown.innerHTML = matches.slice(0, 12).map(function(e) {
    var label = (window._valLabels || {})[e[0]] || '';
    return '<div class="filter-dropdown-item" data-val="' + e[0] + '">' +
      '<span class="fval">' + e[0] + '</span>' +
      '<span class="finfo">' + (label ? label + ' · ' : '') + Number(e[1]).toLocaleString() + ' 张</span></div>';
  }).join('');
  dropdown.classList.add('show');
  }, 150);
});

document.getElementById('val-dropdown').addEventListener('click', function(e) {
  var item = e.target.closest('.filter-dropdown-item');
  if (!item) return;
  var val = item.dataset.val;
  var input = document.getElementById('val-filter');
  var tokens = input.value.split(/([\s|&]+)/);
  var lastIdx = tokens.length - 1;
  while (lastIdx >= 0 && /^[\s|&]+$/.test(tokens[lastIdx])) lastIdx--;
  tokens[lastIdx] = val;
  input.value = tokens.join('');
  this.classList.remove('show');
  if (_cardGrid) _cardGrid.reload();
});

document.getElementById('val-filter').addEventListener('keydown', function(e) {
  if (e.key === 'Enter') {
    e.preventDefault();
    _activeChipValue = '';
    document.getElementById('card-filter-chips').querySelectorAll('.card-filter-chip').forEach(function(c) { c.classList.remove('on'); });
    document.getElementById('val-dropdown').classList.remove('show');
    if (_cardGrid) _cardGrid.reload();
  }
});

document.addEventListener('click', function(e) {
  var dd = document.getElementById('val-dropdown');
  var inp = document.getElementById('val-filter');
  if (!dd.contains(e.target) && !inp.contains(e.target)) dd.classList.remove('show');
});
