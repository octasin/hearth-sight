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
    var activeTab = opts.defaultTab || 'display';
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
    html += '<div class="detail-tabs"><span class="detail-tab' + (activeTab === 'display' ? ' active' : '') + '" data-tab="display">展示</span><span class="detail-tab' + (activeTab === 'raw' ? ' active' : '') + '" data-tab="raw">raw</span><span class="detail-tab' + (activeTab === 'text' ? ' active' : '') + '" data-tab="text">text</span><span class="detail-tab' + (activeTab === 'diff' ? ' active' : '') + '" data-tab="diff">版本差异</span><span class="detail-tab' + (activeTab === 'history' ? ' active' : '') + '" data-tab="history">版本历史</span></div>';
    html += '<div class="detail-tab-content">';

    // ── Display pane ──
    html += '<div class="cd-pane' + (activeTab === 'display' ? ' active' : '') + '" id="cd-pane-display">';
    html += '<div class="display-sections">';

    // ── Card name ──
    var cardName = data.name || '';
    html += '<div class="display-card-name">' + esc(cardName) + '</div>';

    // ── Identity chips ──
    if (data.identity && data.identity.length) {
      html += '<div class="display-chips">';
      data.identity.forEach(function (c) {
        var style = '';
        if (c.bg) style += 'background:' + c.bg + ';';
        if (c.color) style += 'color:' + c.color + ';';
        html += '<span class="display-chip" title="' + esc(c.category) + '" style="' + style + '">' + esc(c.label) + '</span>';
      });
      html += '</div>';
    }

    // ── BG races ──
    if (data.bg_races) {
      var bound = data.bg_races.bound || [];
      var banned = data.bg_races.banned || [];
      if (bound.length || banned.length) {
        html += '<div class="display-bg-races">';
        [["种族绑定", bound], ["禁用种族", banned]].forEach(function (pair) {
          var label = pair[0], chips = pair[1];
          if (!chips.length) return;
          html += '<div class="bg-race-row">';
          html += '<span class="bg-race-label">' + esc(label) + '</span>';
          chips.forEach(function (c) {
            var style = '';
            if (c.bg) style += 'background:' + c.bg + ';';
            if (c.color) style += 'color:' + c.color + ';';
            html += '<span class="display-chip" style="' + style + '">' + esc(c.label) + '</span>';
          });
          html += '</div>';
        });
        html += '</div>';
      }
    }

    // ── Keyword chips ──
    if (data.keywords && data.keywords.length) {
      var typeClass = {'具有':'kw-has','引用':'kw-ref','具有+引用':'kw-both'};
      var typeLabel = {'具有':'自身拥有该关键字','引用':'文本中引用该关键字','具有+引用':'自身拥有且文本中引用'};
      html += '<div class="display-keywords">';
      data.keywords.forEach(function (kw) {
        html += '<span class="keyword-chip ' + (typeClass[kw.type] || '') + '" title="' + esc(kw.type) + ' — ' + esc(typeLabel[kw.type] || '') + '">' + esc(kw.name) + '</span>';
      });
      html += '</div>';
    }

    // ── Stats ──
    if (data.stats && data.stats.length) {
      html += '<div class="display-stats-row">';
      data.stats.forEach(function (s) {
        var bgStyle = s.bg ? 'background:' + s.bg + ';' : '';
        var valStyle = s.color ? 'color:' + s.color + ';' : '';
        var lblStyle = s.label_color ? 'color:' + s.label_color + ';' : '';
        var subHtml = s.sublabel ? '<span class="display-stat-sublabel" style="' + lblStyle + '">' + esc(s.sublabel) + '</span>' : '';
        html += '<div class="display-stat" style="' + bgStyle + '">' +
          '<span class="display-stat-value" style="' + valStyle + '">' + esc(s.value) + '</span>' +
          '<span class="display-stat-label" style="' + lblStyle + '">' + esc(s.label) + '</span>' + subHtml + '</div>';
      });
      html += '</div>';
    }

    // ── Card text ──
    var textBody = '';
    if (data.card_text && data.card_text.html_text_golden_diff) {
      textBody = data.card_text.html_text_golden_diff;
    } else if (data.card_text && data.card_text.html_text) {
      textBody = data.card_text.html_text;
    }
    if (textBody) {
      html += '<div class="display-text-body">' + textBody + '</div>';
    }

    // ── Hero power ──
    if (data.hero_power) {
      var hp = data.hero_power;
      html += '<div class="display-hero-power">';
      html += '<div class="display-hero-power-header">';
      html += '<span class="hp-name">' + esc(hp.name) + '</span>';
      html += '<span class="hp-cost">' + esc(hp.cost) + ' 费</span>';
      html += '</div>';
      html += '<div class="display-hero-power-text">' + (hp.html_text || '') + '</div>';
      html += '</div>';
    }

    // ── Flavor text ──
    var flavor = data.asset_data && data.asset_data.m_flavortext;
    if (flavor) {
      html += '<div class="display-flavor">' + esc(flavor) + '</div>';
    }

    html += '</div>'; // end display-sections
    html += '</div>'; // end display pane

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
      html += '<a class="text-field text-field-link" href="/web/editors/card_text.html?btype=' + ct.text_builder_type + '" target="_blank">';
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

    // ── Diff pane ──
    html += '<div class="cd-pane' + (activeTab === 'diff' ? ' active' : '') + '" id="cd-pane-diff">';
    html += '<div class="diff-controls">';
    html += '<div class="diff-version-selector">';
    html += '<select class="diff-select" id="diff-select-from"><option>---</option></select>';
    html += '<span class="diff-arrow-label">→</span>';
    html += '<select class="diff-select" id="diff-select-to"><option>---</option></select>';
    html += '<button class="diff-compare-btn" id="diff-compare-btn">对比</button>';
    html += '</div>';
    html += '<span class="diff-status" id="diff-status"></span>';
    html += '</div>';
    html += '<div class="diff-results" id="diff-results"></div>';
    html += '</div>'; // end diff pane

    // ── History pane ──
    html += '<div class="cd-pane' + (activeTab === 'history' ? ' active' : '') + '" id="cd-pane-history">';
    html += '<div class="history-timeline" id="history-timeline">';
    html += '<p style="color:var(--color-text-muted);padding:12px 16px;">加载中...</p>';
    html += '</div>';
    html += '</div>'; // end history pane

    html += '</div>'; // end detail-tab-content
    html += '</div>'; // end card-detail-body
    html += '</div>'; // end card-detail-row

    var info = data.dbf_id + ' · ' + (data.guid || '') + ' · ' + (data.name || '');
    var subheaderHTML = (
      '<div class="card-subheader">' +
      '<div class="card-subinfo">' + esc(info) + '</div>' +
      '</div>'
    );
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

        // Load version list when switching to diff tab (once)
        if (tabName === 'diff') {
          loadDiffVersions(container, data.dbf_id);
        }

        // Load history when switching to history tab (once)
        if (tabName === 'history') {
          loadHistory(container, data.dbf_id);
        }
      });
    });

    // Wire up diff compare button
    var compareBtn = container.querySelector('#diff-compare-btn');
    if (compareBtn) {
      compareBtn.addEventListener('click', function () {
        fetchDiff(container, data.dbf_id);
      });
    }

    // Wire up tag row clicks → open tag editor in new window
    container.querySelectorAll('.tag-row').forEach(function (row) {
      row.addEventListener('click', function () {
        window.open('/web/tags/editor.html#' + this.dataset.tagId, '_blank');
      });
      row.addEventListener('contextmenu', function (e) {
        e.preventDefault();
        var tval = this.querySelector('.tval');
        if (tval) {
          window.open('/web/detail/index.html?dbf=' + encodeURIComponent(tval.textContent.trim()), '_blank');
        }
      });
    });
  }

  // ── Diff tab helpers ──

  function loadDiffVersions(container, dbfId) {
    var fromSel = container.querySelector('#diff-select-from');
    var toSel = container.querySelector('#diff-select-to');
    var status = container.querySelector('#diff-status');

    // Already loaded?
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
          return '<option value="' + v.version_id + '">v' + v.version_id + ' · ' + esc(v.version_name) + '</option>';
        }).join('');

        if (fromSel) fromSel.innerHTML = opts;
        if (toSel) toSel.innerHTML = opts;

        // Default: to = latest, from = previous
        if (toSel && toSel.options.length > 0) toSel.selectedIndex = 0;
        if (fromSel && fromSel.options.length > 1) fromSel.selectedIndex = 1;

        // Auto-compare on first load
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
      var v = (d.old_label != null) ? d.old_label : (d.old_value != null ? String(d.old_value) : '—');
      return esc(v);
    }

    function renderEntry(d, extraCols) {
      extraCols = extraCols || '';
      if (d.changed) {
        var oldStr = (d.old_label != null) ? d.old_label : (d.old_value != null ? String(d.old_value) : '—');
        var newStr = (d.new_label != null) ? d.new_label : (d.new_value != null ? String(d.new_value) : '—');
        return '<div class="diff-entry">' + extraCols +
          '<span class="diff-entry-old">' + esc(oldStr) + '</span>' +
          '<span class="diff-entry-arrow">→</span>' +
          '<span class="diff-entry-new">' + esc(newStr) + '</span>' +
          '</div>';
      }
      return '<div class="diff-entry diff-entry-same">' + extraCols +
        '<span class="diff-entry-val">' + esc(String(d.new_value ?? d.old_value ?? '—')) + '</span>' +
        '</div>';
    }

    function countChanged(list) {
      return list.filter(function (d) { return d.changed; }).length;
    }

    var sections = [];

    // Tags — always show
    var tagChanged = countChanged(data.tags);
    var tagRows = data.tags.map(function (d) {
      var labelHtml = d.display_name ? '<span class="diff-entry-label">' + esc(d.display_name) + '</span>' : '';
      var extra = '<span class="diff-entry-id">' + esc(d.tag_id) + '</span>' +
        '<span class="diff-entry-name">' + esc(d.name) + '</span>' + labelHtml;
      return renderEntry(d, extra);
    }).join('');
    sections.push(makeAccordionSection('Tags', '(' + tagChanged + '/' + data.tags.length + ')', tagRows, tagChanged > 0));

    // Asset — always show
    var assetChanged = countChanged(data.asset);
    var assetRows = data.asset.map(function (d) {
      var extra = '<span class="diff-entry-field">' + esc(d.field) + '</span>';
      return renderEntry(d, extra);
    }).join('');
    sections.push(makeAccordionSection('Asset', '(' + assetChanged + '/' + data.asset.length + ')', assetRows, false));

    // Text — always show
    var textChanged = countChanged(data.text);
    var textRows = data.text.map(function (d) {
      var extra = '<span class="diff-entry-field">' + esc(d.field) + '</span>' +
        (d.locale ? '<span class="diff-entry-locale">' + esc(d.locale) + '</span>' : '');
      return renderEntry(d, extra);
    }).join('');
    sections.push(makeAccordionSection('Text', '(' + textChanged + '/' + data.text.length + ')', textRows, false));

    // Set — always show
    var setChanged = data.set.changed;
    var setHtml = '<div class="diff-entry' + (setChanged ? '' : ' diff-entry-same') + '">' +
      '<span class="diff-entry-field">set_id</span>';
    if (setChanged) {
      setHtml += '<span class="diff-entry-old">' + esc(String(data.set.old_set_id ?? '—') + (data.set.old_name ? ' (' + data.set.old_name + ')' : '')) + '</span>' +
        '<span class="diff-entry-arrow">→</span>' +
        '<span class="diff-entry-new">' + esc(String(data.set.new_set_id ?? '—') + (data.set.new_name ? ' (' + data.set.new_name + ')' : '')) + '</span>';
    } else {
      var setVal = data.set.new_set_id != null ? data.set.new_set_id : data.set.old_set_id;
      var setName = data.set.new_name || data.set.old_name;
      setHtml += '<span class="diff-entry-val">' + esc(String(setVal ?? '—') + (setName ? ' (' + setName + ')' : '')) + '</span>';
    }
    setHtml += '</div>';
    sections.push(makeAccordionSection('Set', setChanged ? '(1/1)' : '(0/1)', setHtml, setChanged));

    results.innerHTML = '<div class="accordion-sections">' + sections.join('') + '</div>';
    setupAccordion(results);
  }

  function makeAccordionSection(title, count, bodyHtml, open) {
    return '<div class="accordion-section' + (open ? ' open' : '') + '">' +
      '<div class="accordion-header">' + esc(title) + ' <span class="accordion-count">' + esc(count) + '</span></div>' +
      '<div class="accordion-body"><div class="accordion-body-inner">' + bodyHtml + '</div></div>' +
      '</div>';
  }

  // ── End diff helpers ──

  // ── History tab helpers ──

  function loadHistory(container, dbfId) {
    var timeline = container.querySelector('#history-timeline');
    if (!timeline) return;

    // Already loaded?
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

  function renderHistory(timeline, data) {
    var versions = data.versions || [];
    var history = data.history || [];

    if (history.length === 0) {
      if (versions.length < 2) {
        timeline.innerHTML = '<p style="color:var(--color-text-muted);padding:24px 16px;text-align:center;">该卡只存在于一个版本中，无历史可比较</p>';
      } else {
        timeline.innerHTML = '<p style="color:var(--color-text-muted);padding:24px 16px;text-align:center;">所有版本间无变化</p>';
      }
      return;
    }

    // Toggle-all button
    var html = '<div class="history-toolbar"><button class="history-toggle-all" id="history-toggle-all">全部折叠</button></div>';

    // Render timeline: newest (last history entry) first
    for (var i = history.length - 1; i >= 0; i--) {
      html += renderHistoryEntry(history[i]);
    }
    timeline.innerHTML = html;

    // Wire up accordion toggles
    setupAccordion(timeline);

    // Wire up entry-level collapse toggle
    timeline.querySelectorAll('.history-entry-header').forEach(function (header) {
      header.addEventListener('click', function () {
        this.parentElement.classList.toggle('open');
      });
    });

    // Wire up toggle-all button
    var toggleBtn = timeline.querySelector('#history-toggle-all');
    if (toggleBtn) {
      toggleBtn.addEventListener('click', function () {
        var entries = timeline.querySelectorAll('.history-entry');
        var allOpen = true;
        entries.forEach(function (e) { if (!e.classList.contains('open')) allOpen = false; });
        entries.forEach(function (e) {
          if (allOpen) { e.classList.remove('open'); }
          else { e.classList.add('open'); }
        });
        toggleBtn.textContent = allOpen ? '全部展开' : '全部折叠';
      });
    }
  }

  function renderHistoryEntry(entry) {
    var fromName = esc(entry.from.version_name);
    var toName = esc(entry.to.version_name);

    // Summary
    var parts = [];
    if (entry.tags && entry.tags.length) parts.push(entry.tags.length + ' tags');
    if (entry.asset && entry.asset.length) parts.push(entry.asset.length + ' asset');
    if (entry.text && entry.text.length) parts.push(entry.text.length + ' text');
    if (entry.set && entry.set.changed) parts.push('set');
    var summary = parts.length ? parts.join(' · ') : '无变更';

    var html = '';
    html += '<div class="history-entry open">';
    html += '<div class="history-entry-header">';
    html += '<span class="history-version-to">' + toName + '</span>';
    html += '<span class="history-arrow">←</span>';
    html += '<span class="history-version-from">' + fromName + '</span>';
    html += '<span class="history-summary">' + esc(summary) + '</span>';
    html += '</div>';
    html += '<div class="history-entry-body">';
    html += '<div class="history-entry-body-inner">';

    // Build accordion sections for each changed category
    var sections = [];

    if (entry.tags && entry.tags.length) {
      var tagRows = entry.tags.map(function (d) {
        var labelHtml = d.display_name ? '<span class="diff-entry-label">' + esc(d.display_name) + '</span>' : '';
        var extra = '<span class="diff-entry-id">' + esc(d.tag_id) + '</span>' +
          '<span class="diff-entry-name">' + esc(d.name) + '</span>' + labelHtml;
        return renderChangedRow(d, extra);
      }).join('');
      sections.push(makeAccordionSection('Tags', '(' + entry.tags.length + ')', tagRows, true));
    }

    if (entry.asset && entry.asset.length) {
      var assetRows = entry.asset.map(function (d) {
        var extra = '<span class="diff-entry-field">' + esc(d.field) + '</span>';
        return renderChangedRow(d, extra);
      }).join('');
      sections.push(makeAccordionSection('Asset', '(' + entry.asset.length + ')', assetRows, true));
    }

    if (entry.text && entry.text.length) {
      var textRows = entry.text.map(function (d) {
        var extra = '<span class="diff-entry-field">' + esc(d.field) + '</span>';
        return renderChangedRow(d, extra);
      }).join('');
      sections.push(makeAccordionSection('Text', '(' + entry.text.length + ')', textRows, true));
    }

    // Set section — only show when changed
    if (entry.set && entry.set.changed) {
      var setHtml = renderSetSection(entry.set);
      sections.push(makeAccordionSection('Set', '(changed)', setHtml, true));
    }

    html += '<div class="accordion-sections">' + sections.join('') + '</div>';

    html += '</div>'; // history-entry-body-inner
    html += '</div>'; // history-entry-body
    html += '</div>'; // history-entry

    return html;
  }

  function renderChangedRow(d, extraCols) {
    if (d.diff_html) {
      return '<div class="diff-entry">' + (extraCols || '') +
        '<span class="diff-entry-html">' + d.diff_html + '</span>' +
        '</div>';
    }
    var oldStr = (d.old_label != null) ? d.old_label : (d.old_value != null ? String(d.old_value) : '—');
    var newStr = (d.new_label != null) ? d.new_label : (d.new_value != null ? String(d.new_value) : '—');
    return '<div class="diff-entry">' + (extraCols || '') +
      '<span class="diff-entry-old">' + esc(oldStr) + '</span>' +
      '<span class="diff-entry-arrow">→</span>' +
      '<span class="diff-entry-new">' + esc(newStr) + '</span>' +
      '</div>';
  }

  function renderSetSection(set) {
    if (set.changed) {
      var oldStr = (set.old_set_id != null ? '#' + set.old_set_id : '—') +
        (set.old_name ? ' (' + esc(set.old_name) + ')' : '');
      var newStr = (set.new_set_id != null ? '#' + set.new_set_id : '—') +
        (set.new_name ? ' (' + esc(set.new_name) + ')' : '');
      return '<div class="diff-entry">' +
        '<span class="diff-entry-field">set_id</span>' +
        '<span class="diff-entry-old">' + oldStr + '</span>' +
        '<span class="diff-entry-arrow">→</span>' +
        '<span class="diff-entry-new">' + newStr + '</span>' +
        '</div>';
    }
    var val = set.new_set_id != null ? set.new_set_id : set.old_set_id;
    var name = set.new_name || set.old_name;
    return '<div class="diff-entry diff-entry-same">' +
      '<span class="diff-entry-field">set_id</span>' +
      '<span class="diff-entry-val">' + esc(String(val != null ? '#' + val + (name ? ' (' + name + ')' : '') : '—')) + '</span>' +
      '</div>';
  }

  // ── End history helpers ──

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
