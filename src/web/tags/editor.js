// ── Constants ──
var TYPES = ['unknown', 'scalar', 'bool', 'enum', 'bitfield', 'card_id', 'deck_id', 'subset_id', 'tag_id', 'entity_id', 'scenario_id', 'ignored'];
var TYPE_EXTRA = { enum: 'enum_ref', bitfield: 'bit_enum', bool: 'bool_kind' };
var BOOL_KINDS = ['undecided', 'eq1', 'ge1'];

// ── State ──
var dirty = false, saveTimer = null, tagId = null, tagData = null, metaKeys = [], enumLabels = {};

// ── Init: hash route ──
function setTabDot(tabName, hasContent) {
  var tab = document.querySelector('.detail-tab[data-tab="' + tabName + '"]');
  if (!tab) return;
  var dot = tab.querySelector('.tab-dot');
  if (!dot) return;
  dot.classList.remove('has-content', 'no-content');
  dot.classList.add(hasContent ? 'has-content' : 'no-content');
}

function init() {
  var hash = location.hash.replace('#', '');
  if (!hash) { location.href = '/web/tags/list.html'; return; }
  tagId = hash;
  document.getElementById('topbar-tag-id').textContent = '#' + tagId;
  loadTag();
  setupEditListeners();
}

// ── Load tag data ──
function loadTag() {
  fetch('/api/tags/' + tagId)
    .then(function(r) { if (!r.ok) throw new Error('404'); return r.json(); })
    .then(function(data) {
      tagData = data;
      metaKeys = data._meta_enum_keys || [];
      renderEdit();
      try { checkCodeRefs(); } catch(e) { console.error(e); }
      try { initCardGrid(); } catch(e) { console.error(e); }
    })
    .catch(function() { location.href = '/web/tags/list.html'; });
}

// ── Render edit panel ──
function renderEdit() {
  document.getElementById('detail-title').innerHTML =
    '<span class="id">#' + tagId + '</span>' + (tagData.game_tag_name || 'tag ' + tagId);
  document.getElementById('detail-count').textContent =
    tagData.card_count ? Number(tagData.card_count).toLocaleString() + ' 张卡' : '';
  document.getElementById('edit-name').value = tagData.name || '';
  document.getElementById('edit-description').value = tagData.description || '';

  // Type dropdown
  var sel = document.getElementById('edit-type');
  sel.innerHTML = TYPES.map(function(t) {
    return '<option value="' + t + '"' + (t === (tagData.type || 'unknown') ? ' selected' : '') + '>' + t + '</option>';
  }).join('');

  // Aliases
  var aliases = tagData.aliases || [];
  document.getElementById('alias-chips').innerHTML = '';
  aliases.forEach(function(a) { addAliasChip(a); });

  updateTypeExtra();
}

// ── Type-linked slot ──
function updateTypeExtra() {
  var type = document.getElementById('edit-type').value;
  var label = document.getElementById('type-extra-label');
  var select = document.getElementById('type-extra-select');

  if (type === 'enum') {
    label.textContent = 'enum_ref';
    select.innerHTML = metaKeys.map(function(k) {
      return '<option value="' + k + '"' + (tagData.enum_ref === k ? ' selected' : '') + '>' + k + '</option>';
    }).join('');
    select.style.visibility = 'visible';
  } else if (type === 'bitfield') {
    label.textContent = 'bit_enum';
    select.innerHTML = metaKeys.map(function(k) {
      return '<option value="' + k + '"' + (tagData.bit_enum === k ? ' selected' : '') + '>' + k + '</option>';
    }).join('');
    select.style.visibility = 'visible';
  } else if (type === 'bool') {
    label.textContent = 'bool_kind';
    select.innerHTML = BOOL_KINDS.map(function(k) {
      return '<option value="' + k + '"' + (tagData.bool_kind === k ? ' selected' : '') + '>' + k + '</option>';
    }).join('');
    select.style.visibility = 'visible';
  } else {
    label.textContent = '';
    select.innerHTML = '';
    select.style.visibility = 'hidden';
  }
}

// ── Alias chips ──
var aliasInput = document.getElementById('alias-input');
aliasInput.addEventListener('keydown', function(e) {
  if (e.key === 'Enter') { e.preventDefault(); addAlias(aliasInput.value); }
});

function addAlias(text) {
  text = text.trim();
  if (!text) return;
  var chips = document.querySelectorAll('.alias-chip');
  for (var i = 0; i < chips.length; i++) {
    if (chips[i].textContent.replace('×','').trim() === text) return;
  }
  addAliasChip(text);
  aliasInput.value = '';
  markDirty();
}

function addAliasChip(text) {
  var span = document.createElement('span');
  span.className = 'alias-chip';
  span.innerHTML = text + ' <span class="alias-remove">&times;</span>';
  document.getElementById('alias-chips').appendChild(span);
}

document.getElementById('alias-chips').addEventListener('click', function(e) {
  if (e.target.classList.contains('alias-remove')) {
    e.target.parentElement.remove();
    markDirty();
  }
});

// ── Auto-save ──
function markDirty() {
  if (!dirty) {
    dirty = true;
    var status = document.getElementById('status');
    status.classList.remove('error');
    status.classList.add('dirty');
    document.getElementById('status-text').textContent = '未保存';
  }
  clearTimeout(saveTimer);
  saveTimer = setTimeout(autoSave, 2000);
}

function autoSave() {
  if (!dirty) return;
  var status = document.getElementById('status');
  status.classList.remove('dirty');
  status.classList.add('saving');
  document.getElementById('status-text').textContent = '保存中...';

  var chips = document.querySelectorAll('.alias-chip');
  var aliases = [];
  chips.forEach(function(c) { aliases.push(c.textContent.replace('×','').trim()); });

  var body = {
    name: document.getElementById('edit-name').value,
    type: document.getElementById('edit-type').value,
    description: document.getElementById('edit-description').value,
    aliases: aliases,
  };

  var extraType = TYPE_EXTRA[body.type];
  if (extraType) {
    body[extraType] = document.getElementById('type-extra-select').value;
  }

  fetch('/api/tags/' + tagId, { method: 'PATCH', headers: {'Content-Type':'application/json'}, body: JSON.stringify(body) })
    .then(function(r) { if (!r.ok) return r.json().then(function(e) { throw new Error(e.detail || 'HTTP ' + r.status); }); return r.json(); })
    .then(function() {
      dirty = false;
      status.classList.remove('saving', 'error');
      document.getElementById('status-text').textContent = '已保存';
      // Sync tagData with saved state
      tagData.name = body.name;
      tagData.type = body.type;
      tagData.description = body.description;
      tagData.aliases = body.aliases;
      for (var k in TYPE_EXTRA) { delete tagData[TYPE_EXTRA[k]]; }
      if (extraType) tagData[extraType] = body[extraType];
      if (document.getElementById('pane-cards').classList.contains('active')) {
        cardTagType = body.type;
        fetch('/api/tags/' + tagId + '/value-labels')
          .then(function(r) { return r.json(); })
          .then(function(d) {
            valueLabels = d.labels || {};
            cardTagType = d.tag_type;
            refreshCardValues();
            if (window._valDist !== undefined) {
              buildCardFilterChips({value_distribution: window._valDist, value_labels: d.labels || {}});
            }
          });
      }
    })
    .catch(function(e) {
      status.classList.remove('saving');
      status.classList.add('error');
      var msg = e.message || e.toString();
      document.getElementById('status-text').textContent = '保存失败: ' + msg;
      console.error(e);
    });
}

function setupEditListeners() {
  document.querySelectorAll('#edit-name, #edit-description, #edit-type, #type-extra-select').forEach(function(el) {
    el.addEventListener('input', markDirty);
    el.addEventListener('change', function() {
      if (el.id === 'edit-type') {
        updateTypeExtra();
        // Optimistic: update tagData.type and rebuild chips immediately
        tagData.type = el.value;
        if (document.getElementById('pane-cards').classList.contains('active')) {
          cardTagType = tagData.type;
          fetch('/api/tags/' + tagId + '/value-labels')
            .then(function(r) { return r.json(); })
            .then(function(d) {
              valueLabels = d.labels || {};
              if (window._valDist !== undefined) {
                buildCardFilterChips({value_distribution: window._valDist, value_labels: d.labels || {}});
              }
            });
        }
      }
      markDirty();
    });
  });
}

// ── Back ──
document.getElementById('btn-back').addEventListener('click', function() {
  if (dirty) { clearTimeout(saveTimer); autoSave(); }
  setTimeout(function() { location.href = '/web/tags/list.html'; }, 500);
});

window.addEventListener('beforeunload', function() {
  if (dirty) { clearTimeout(saveTimer); autoSave(); }
});

// ── Tab switching ──
document.getElementById('tabs').addEventListener('click', function(e) {
  var tab = e.target.closest('.detail-tab');
  if (!tab) return;
  var tabName = tab.dataset.tab;
  this.querySelectorAll('.detail-tab').forEach(function(t) { t.classList.remove('active'); });
  tab.classList.add('active');
  document.getElementById('tab-content').querySelectorAll('.tab-pane').forEach(function(p) { p.classList.remove('active'); });
  document.getElementById('pane-' + tabName).classList.add('active');
  if (tabName === 'code') loadCodeRefs();
  if (tabName === 'cards') initCardGrid();
  if (tabName === 'trend') loadTrendChart();
});

function checkCodeRefs() {
  fetch('/api/tags/' + tagId + '/code-refs')
    .then(function(r) { return r.json(); })
    .then(function(data) {
      setTabDot('code', !!(data.sections && data.sections.length));
    })
    .catch(function() { setTabDot('code', false); });
}

// ── Tab: Code refs ──
function loadCodeRefs() {
  document.getElementById('code-content').innerHTML = '<p style="color:var(--color-text-muted);">加载中...</p>';
  fetch('/api/tags/' + tagId + '/code-refs')
    .then(function(r) { return r.json(); })
    .then(function(data) {
      if (!data.sections || !data.sections.length) {
        document.getElementById('code-content').innerHTML = '<p style="color:var(--color-text-muted);">无代码引用</p>';
        setTabDot('code', false);
        return;
      }
      setTabDot('code', true);
      var html = '';
      data.sections.forEach(function(s) {
        var lines = s.code.split('\n');
        var hlSet = {};
        (s.lines || []).forEach(function(ln) { hlSet[ln - s.snippet_start] = true; });
        html += '<div class="code-section">';
        html += '<div class="code-section-title">' + esc(s.title) + '</div>';
        html += '<div class="code-block">';
        lines.forEach(function(line, i) {
          var cls = hlSet[i] ? 'hl' : '';
          html += '<span class="' + cls + '">' + esc(line) + '</span>\n';
        });
        html += '</div></div>';
      });
      document.getElementById('code-content').innerHTML = html;
    })
    .catch(function() {
      document.getElementById('code-content').innerHTML = '<p style="color:var(--color-text-muted);">加载失败</p>';
      setTabDot('code', false);
    });
}

// ── Card detail drawer ──
CardDrawer.init({defaultTab: 'raw'});