/* ============================================================
   card_detail_component.js — reusable card detail renderer

   Exposes window.CardDetail with:
     CardDetail.render(container, dbfId, opts?) — fetch + render; opts.defaultTab = 'raw'|'text'
     CardDetail.clear(container)               — remove rendered content

   Tabs: raw (accordion: Card → Set → Tag, Tag open) | text (text_builder_type + text variants).
   Tag rows are clickable — opens tag_editor in new window.
   Requires card_detail.css to be loaded on the page.
   ============================================================ */

(function () {
  'use strict';

  // ── Helpers ──
  function esc(s) {
    if (s == null) return '';
    var d = document.createElement('div');
    d.textContent = String(s);
    return d.innerHTML;
  }

  function txt(s) { return document.createTextNode(String(s ?? '')); }

  // ── Identity display order + labels ──
  var IDENTITY_ORDER = ['class', 'card_type', 'rarity', 'race', 'spell_school'];
  var IDENTITY_NAMES = {
    class: '职业', card_type: '类型', rarity: '稀有度',
    race: '种族', spell_school: '法术派系', collectible: '可收藏',
  };

  // ── Stat display order + labels ──
  var STAT_ORDER = ['cost', 'atk', 'health', 'durability', 'armor', 'tech_level'];
  var STAT_NAMES = {
    cost: '费用', atk: '攻击', health: '生命',
    durability: '耐久', armor: '护甲', tech_level: '酒馆等级',
  };

  // ── Format identity label for display ──
  function formatLabel(idInfo) {
    if (idInfo == null || idInfo.value == null) return '—';
    var label = idInfo.label;
    if (label == null) return '[ ' + idInfo.value + ' ]';
    if (Array.isArray(label)) {
      return label.map(function (b) { return b.label || ('[ ' + b.bit + ' ]'); }).join(' ') || '—';
    }
    return label + ' [' + idInfo.value + ']';
  }

  // ── Format tag value label ──
  function formatTagLabel(tag) {
    var vl = tag.value_label;
    if (vl == null) return '';
    if (Array.isArray(vl)) {
      return vl.map(function (b) { return b.label || ('[ ' + b.bit + ' ]'); }).join(' ');
    }
    return vl;
  }

  // ── Accordion toggle ──
  function setupAccordion(container) {
    container.querySelectorAll('.accordion-header').forEach(function (header) {
      header.addEventListener('click', function () {
        var section = this.parentElement;
        section.classList.toggle('open');
      });
    });
  }


  // ── Render ──
  function render(container, dbfId, opts) {
    opts = opts || {};

    fetch('/api/cards/' + encodeURIComponent(dbfId))
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (data) { buildDOM(container, data, opts); })
      .catch(function (e) {
        container.innerHTML = '<div class="card-detail" style="height:100%;"><div class="card-detail-body" style="border-left:none;display:flex;align-items:center;justify-content:center;padding:40px;color:var(--color-status-error);">加载失败: ' + esc(e.message) + '</div></div>';
      });
  }

  function buildDOM(container, data, opts) {
    opts = opts || {};
    var activeTab = opts.defaultTab || 'raw';
    var html = '';

    // ── Left: card image carousel — variant order: hero → bgs → normal ──
    html += '<div class="card-detail-row">';
    html += '<div class="card-detail-image">';

    var variants = [];
    if (data.has_hero_image) variants.push({suffix: '_hero', label: 'hero'});
    if (data.has_bgs_image) variants.push({suffix: '_bgs', label: 'bgs'});
    if (data.has_image) variants.push({suffix: '', label: null});

    if (variants.length === 0) {
      html += '<div class="cd-no-img"><span>#' + esc(data.dbf_id) + '</span></div>';
    } else if (variants.length === 1) {
      html += '<div class="cd-img-stage">';
      html += '<img src="/images/current/' + data.dbf_id + variants[0].suffix + '.webp" alt="' + esc(data.dbf_id) + (variants[0].label ? ' ' + variants[0].label : '') + '" loading="lazy">';
      if (variants[0].label) {
        html += '<span class="cd-variant-badge">' + esc(variants[0].label) + '</span>';
      }
      html += '</div>';
    } else {
      html += '<div class="cd-img-carousel">';
      html += '<button class="cd-img-nav cd-img-prev" disabled>‹</button>';
      html += '<div class="cd-img-stage">';
      html += '<img src="/images/current/' + data.dbf_id + variants[0].suffix + '.webp" alt="' + esc(data.dbf_id) + ' ' + esc(variants[0].label || 'normal') + '" loading="lazy">';
      html += '<span class="cd-variant-badge">' + esc(variants[0].label || 'normal') + '</span>';
      html += '</div>';
      html += '<button class="cd-img-nav cd-img-next">›</button>';
      html += '</div>';
      html += '<div class="cd-img-dots">';
      variants.forEach(function(v, i) {
        html += '<span class="cd-dot' + (i === 0 ? ' active' : '') + '" data-variant-idx="' + i + '"></span>';
      });
      html += '</div>';
    }

    // Version info
    html += '<div class="version-row">';
    html += '<span>版本: ' + esc(data.version_name) + '</span>';
    html += '<span>首次出现: ' + esc(data.first_seen_version) + '</span>';
    if (data.status) {
      var statusText = {new: '新卡', changed: '已变更', unchanged: '未变化'}[data.status] || data.status;
      html += '<span class="status-badge ' + esc(data.status) + '">' + esc(statusText) + '</span>';
    }
    html += '</div>';

    // Diff section
    if (data.diff_tags && data.diff_tags.length) {
      html += '<div class="diff-section">';
      html += '<div class="diff-section-title">版本变更</div>';
      data.diff_tags.forEach(function (d) {
        html += '<div class="diff-row">';
        if (d.id) html += '<span class="diff-tag">' + esc(d.id) + '</span>';
        html += '<span class="diff-tname">' + esc(d.name) + '</span>';
        html += '<span class="diff-old">' + esc(d.old_label != null ? d.old_label : d.old) + '</span>';
        html += '<span class="diff-arrow">→</span>';
        html += '<span class="diff-new">' + esc(d.new_label != null ? d.new_label : d.new) + '</span>';
        html += '</div>';
      });
      html += '</div>';
    }

    // Regen queue button
    html += '<button class="regen-btn" onclick="CardDetail._queueRegen(' + esc(data.dbf_id) + ', this)">加入修复队列</button>';

    html += '</div>'; // end left panel

    // ── Right: tab bar + panes ──
    html += '<div class="card-detail-body">';
    html += '<div class="detail-tabs"><span class="detail-tab' + (activeTab === 'raw' ? ' active' : '') + '" data-tab="raw">raw</span><span class="detail-tab' + (activeTab === 'text' ? ' active' : '') + '" data-tab="text">text</span></div>';
    html += '<div class="detail-tab-content">';

    // ── Raw pane (accordion) ──
    html += '<div class="cd-pane' + (activeTab === 'raw' ? ' active' : '') + '" id="cd-pane-raw">';
    html += '<div class="accordion-sections">';

    // ── Card section (default collapsed) ──
    html += '<div class="accordion-section">';
    html += '<div class="accordion-header">Card</div>';
    html += '<div class="accordion-body"><div class="accordion-body-inner">';
    if (data.asset_data) {
      html += '<table class="card-info-table">';
      Object.keys(data.asset_data).forEach(function (k) {
        if (data.asset_data[k] == null || k === 'set_id') return;
        html += '<tr><td class="ci-key">' + esc(k) + '</td><td class="ci-val">' + esc(data.asset_data[k]) + '</td></tr>';
      });
      html += '</table>';
    } else {
      html += '<p style="color:var(--color-text-muted);">无数据</p>';
    }
    html += '</div></div></div>';

    // ── Set section (default collapsed) ──
    var setSummary = '';
    if (data.set_info && data.set_info.name) {
      setSummary = ' — ' + esc(data.set_info.name);
    } else if (data.set_id != null) {
      setSummary = ' — #' + esc(data.set_id);
    }
    html += '<div class="accordion-section">';
    html += '<div class="accordion-header">Set<span class="accordion-summary">' + setSummary + '</span></div>';
    html += '<div class="accordion-body"><div class="accordion-body-inner">';
    if (data.set_info) {
      html += '<table class="set-detail-table">';
      html += '<tr><td class="skey">set_id</td><td>' + esc(data.set_id) + '</td></tr>';
      html += '<tr><td class="skey">name</td><td>' + esc(data.set_info.name || '') + '</td></tr>';
      html += '<tr><td class="skey">enum_name</td><td>' + esc(data.set_info.enum_name || '') + '</td></tr>';
      html += '</table>';
    } else if (data.set_id != null) {
      html += '<table class="set-detail-table">';
      html += '<tr><td class="skey">set_id</td><td>' + esc(data.set_id) + '</td></tr>';
      html += '</table>';
    } else {
      html += '<p style="color:var(--color-text-muted);">无 Set 数据</p>';
    }
    html += '</div></div></div>';

    // ── Tag section (default open) ──
    var tagCount = data.tags ? data.tags.length : 0;
    html += '<div class="accordion-section open">';
    html += '<div class="accordion-header">Tag<span class="accordion-count">(' + tagCount + ')</span></div>';
    html += '<div class="accordion-body"><div class="accordion-body-inner">';
    if (tagCount > 0) {
      data.tags.forEach(function (t) {
        var labelStr = formatTagLabel(t);
        var tip = [t.name, t.display_name, labelStr].filter(Boolean).join(' · ');
        html += '<div class="tag-row" data-tag-id="' + t.id + '" title="' + esc(tip) + '">';
	        html += '<span class="tid">' + esc(t.id) + '</span>';
	        html += '<span class="ttype">' + esc(t.type) + '</span>';
	        html += '<span class="tdname">' + (t.display_name ? esc(t.display_name) : '') + '</span>';
	        html += '<span class="tname">' + esc(t.name || '') + '</span>';
	        html += '<span class="tlabel">' + (labelStr ? esc(labelStr) : '') + '</span>';
	        html += '<span class="tval">' + esc(t.value) + '</span>';
        var pkOn = !t.is_reference || t.is_power_keyword;
        var rOn = !!t.is_reference;
        html += '<span class="tflags">';
        html += '<span class="tflag tflag-pk' + (pkOn ? ' on' : '') + '">pk</span>';
        html += '<span class="tflag tflag-r' + (rOn ? ' on' : '') + '">r</span>';
        html += '</span>';
        html += '</div>';
      });
    } else {
      html += '<p style="color:var(--color-text-muted);">无 tag 数据</p>';
    }
    html += '</div></div></div>';

    html += '</div>'; // end accordion-sections
    html += '</div>'; // end raw pane

    // ── Text pane ──
    html += '<div class="cd-pane' + (activeTab === 'text' ? ' active' : '') + '" id="cd-pane-text">';
    html += '<div class="text-fields">';
    if (data.card_text) {
      var ct = data.card_text;
      html += '<a class="text-field text-field-link" href="/web/card_text_debug.html?btype=' + ct.text_builder_type + '" target="_blank">';
      html += '<div class="text-field-label">text_builder_type</div>';
      html += '<div class="text-field-value">' + ct.text_builder_type + (ct.text_builder_name ? ' <span class="builder-type-name">' + esc(ct.text_builder_name) + '</span>' : '') + '</div>';
      html += '</a>';

      html += '<div class="text-field">';
      html += '<div class="text-field-label">raw_text</div>';
      html += '<pre class="text-field-pre">' + esc(ct.raw_text || '') + '</pre>';
      html += '</div>';

      html += '<div class="text-field">';
      html += '<div class="text-field-label">html_text</div>';
      html += '<div class="text-field-html">' + (ct.html_text || '') + '</div>';
      html += '</div>';

      html += '<div class="text-field">';
      html += '<div class="text-field-label">export_text</div>';
      html += '<pre class="text-field-pre">' + esc(ct.export_text || '') + '</pre>';
      html += '</div>';

      html += '<div class="text-field">';
      html += '<div class="text-field-label">plain_text</div>';
      html += '<pre class="text-field-pre">' + esc(ct.plain_text || '') + '</pre>';
      html += '</div>';
    } else {
      html += '<p style="color:var(--color-text-muted);padding:12px 0;">无文本数据</p>';
    }
    html += '</div>'; // end text-fields
    html += '</div>'; // end text pane

    html += '</div>'; // end detail-tab-content
    html += '</div>'; // end card-detail-body
    html += '</div>'; // end card-detail-row

    var info = data.dbf_id + ' · ' + (data.guid || '') + ' · ' + (data.name || '');
    var subheaderHTML = '<div class="card-subheader">' + esc(info) + '</div>';
    container.innerHTML = '<div class="card-detail" style="height:100%;">' + subheaderHTML + html + '</div>';

    // Update drawer title
    var drawerTitle = document.getElementById('drawer-title');
    if (drawerTitle) drawerTitle.textContent = info;

    // Wire up accordion toggles
    setupAccordion(container);

    // Wire up image carousel (2+ variants)
    if (variants.length > 1) {
      container._cdVariants = variants;
      container._cdDbfId = data.dbf_id;
      container._cdVariantIdx = 0;

      container.querySelector('.cd-img-prev').addEventListener('click', function () {
        var idx = container._cdVariantIdx;
        if (idx > 0) switchVariant(container, idx - 1);
      });
      container.querySelector('.cd-img-next').addEventListener('click', function () {
        var idx = container._cdVariantIdx;
        if (idx < variants.length - 1) switchVariant(container, idx + 1);
      });
      container.querySelectorAll('.cd-dot').forEach(function (dot) {
        dot.addEventListener('click', function () {
          switchVariant(container, parseInt(this.dataset.variantIdx, 10));
        });
      });
    }

    // Wire up tab switching
    container.querySelectorAll('.detail-tab').forEach(function (tab) {
      tab.addEventListener('click', function () {
        var tabName = this.dataset.tab;
        container.querySelectorAll('.detail-tab').forEach(function (t) { t.classList.remove('active'); });
        this.classList.add('active');
        container.querySelectorAll('.cd-pane').forEach(function (p) { p.classList.remove('active'); });
        var pane = container.querySelector('#cd-pane-' + tabName);
        if (pane) pane.classList.add('active');
      });
    });

    // Wire up tag row clicks → open tag editor in new window
    container.querySelectorAll('.tag-row').forEach(function (row) {
      row.addEventListener('click', function () {
        window.open('/web/tag_editor.html#' + this.dataset.tagId, '_blank');
      });
      row.addEventListener('contextmenu', function (e) {
        e.preventDefault();
        var tval = this.querySelector('.tval');
        if (tval) {
          window.open('/web/card_detail.html?dbf=' + encodeURIComponent(tval.textContent.trim()), '_blank');
        }
      });
    });
  }

  function clear(container) {
    container.innerHTML = '';
  }

  // ── Carousel switching ──
  function switchVariant(container, newIdx) {
    var variants = container._cdVariants;
    if (!variants || newIdx < 0 || newIdx >= variants.length) return;
    container._cdVariantIdx = newIdx;

    var v = variants[newIdx];
    var img = container.querySelector('.cd-img-stage img');
    if (img) {
      img.src = '/images/current/' + container._cdDbfId + v.suffix + '.webp';
      img.alt = container._cdDbfId + ' ' + (v.label || 'normal');
    }

    var badge = container.querySelector('.cd-variant-badge');
    if (badge) badge.textContent = v.label || 'normal';

    container.querySelectorAll('.cd-dot').forEach(function (d, i) {
      d.classList.toggle('active', i === newIdx);
    });

    var prev = container.querySelector('.cd-img-prev');
    var next = container.querySelector('.cd-img-next');
    if (prev) prev.disabled = (newIdx === 0);
    if (next) next.disabled = (newIdx === variants.length - 1);
  }

  // ── Regen queue ──
  function queueRegen(dbfId, btn) {
    btn.disabled = true;
    btn.textContent = '…';
    fetch('/api/cards/' + encodeURIComponent(dbfId) + '/queue-regen', { method: 'POST' })
      .then(function (r) {
        if (!r.ok) throw new Error('HTTP ' + r.status);
        return r.json();
      })
      .then(function (resp) {
        if (resp.already_queued) {
          btn.textContent = '已在队列中';
        } else {
          btn.textContent = '已加入队列';
        }
        setTimeout(function () { btn.textContent = '加入修复队列'; btn.disabled = false; }, 2000);
      })
      .catch(function () {
        btn.textContent = '失败，点击重试';
        btn.disabled = false;
      });
  }

  // ── Export ──
  window.CardDetail = {
    render: render,
    clear: clear,
    _queueRegen: queueRegen,
    _switchVariant: switchVariant,
  };
})();
