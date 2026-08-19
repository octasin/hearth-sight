/* CardGrid — reusable card image waterfall component.
   Requires card_grid.css to be loaded on the page.
   Exposes window.CardGrid with methods:
     CardGrid.render(container, opts)  → controller { reload, refresh, clear }
     CardGrid.clear(container)         → void
*/

(function() {
  'use strict';

  // ── Controller constructor ──
  function Ctrl(container, opts) {
    this.el = container;
    this.opts = opts || {};
    this.cards = [];
    this.offset = 0;
    this.total = 0;
    this.loading = false;
    this.destroyed = false;
    this._pageSize = this.opts.pageSize || 50;

    this._init();
  }

  Ctrl.prototype._init = function() {
    // marker element (shown below grid)
    this._marker = document.createElement('div');
    this._marker.style.cssText = 'text-align:center;padding:20px 0;color:var(--color-text-muted);font-size:var(--text-sm);';
    this.el.parentNode.insertBefore(this._marker, this.el.nextSibling);

    // click → onClick callback
    var self = this;
    this._onClick = function(e) {
      var cell = e.target.closest('.card-cell');
      if (!cell) return;
      var idx = +cell.dataset.cgIdx;
      if (self.opts.onClick) self.opts.onClick(self.cards[idx], e);
    };
    this.el.addEventListener('click', this._onClick);

    // contextmenu → onContextMenu callback
    this._onCtx = function(e) {
      var cell = e.target.closest('.card-cell');
      if (!cell) return;
      e.preventDefault();
      var idx = +cell.dataset.cgIdx;
      if (self.opts.onContextMenu) self.opts.onContextMenu(self.cards[idx], e);
    };
    this.el.addEventListener('contextmenu', this._onCtx);

    // infinite scroll
    var host = this.opts.scrollContainer || findScrollParent(this.el);
    if (host) {
      this._scrollHost = host;
      this._onScroll = debounce(function() {
        if (self.loading || self.destroyed) return;
        if (self.offset >= self.total) return;
        var r = self._marker.getBoundingClientRect();
        if (r.top < window.innerHeight + 200) self._load();
      }, 100);
      host.addEventListener('scroll', this._onScroll, {passive: true});
    }

    this._load();
  };

  // ── Load next page ──
  Ctrl.prototype._load = function() {
    if (this.loading || this.offset >= this.total && this.offset > 0) return;
    this.loading = true;

    var self = this;
    var promise = this.opts.fetch(this.offset, this._pageSize);
    if (!promise || !promise.then) {
      // sync fallback — unlikely but safe
      this.loading = false;
      return;
    }

    promise.then(function(data) {
      if (self.destroyed) return;
      self.loading = false;
      var cards = data.cards || [];
      self.total = data.total || 0;

      var startIdx = self.cards.length;
      var html = '';
      for (var i = 0; i < cards.length; i++) {
        var card = cards[i];
        if (self.opts.group) {
          var prevCard = self.cards.length > 0 ? self.cards[self.cards.length - 1] : null;
          var sep = self.opts.group(card, self.cards.length, prevCard);
          if (sep) html += sep;
        }
        self.cards.push(card);
        var badgesHtml = '';
        if (self.opts.badges) {
          var badges = self.opts.badges(card);
          if (badges && badges.length) {
            badgesHtml = '<div class="card-cell-badges">';
            for (var b = 0; b < badges.length; b++) {
              badgesHtml += '<span class="card-cell-badge' + (badges[b].cls ? ' ' + badges[b].cls : '') + '">' + esc(badges[b].text) + '</span>';
            }
            badgesHtml += '</div>';
          }
        }
        html += '<div class="card-cell" data-cg-idx="' + (startIdx + i) + '">'
          + badgesHtml
          + self.opts.renderCell(card, startIdx + i)
          + '</div>';
      }
      self.el.insertAdjacentHTML('beforeend', html);
      self.offset = self.cards.length;

      self._updateMarker();

      // notify on first load (useful for value_distribution etc.)
      if (self.cards.length === cards.length && self.opts.onFirstLoad) {
        self.opts.onFirstLoad(data);
      }

      // notify on every page load
      if (self.opts.onPage) {
        self.opts.onPage({loaded: self.cards.length, total: self.total});
      }
    }).catch(function(err) {
      if (!self.destroyed) self.loading = false;
      console.error('CardGrid fetch error:', err);
    });
  };

  Ctrl.prototype._updateMarker = function() {
    if (this.offset >= this.total && this.total > 0) {
      this._marker.textContent = this.opts.markerDone || '已全部加载';
    } else if (this.total > 0) {
      this._marker.textContent = this.opts.markerMore || '\u2193 滚动加载更多 ...';
    } else {
      this._marker.textContent = '';
    }
  };

  // ── Public API ──
  Ctrl.prototype.reload = function() {
    this.cards = [];
    this.offset = 0;
    this.total = 0;
    this.el.innerHTML = '';
    this._load();
  };

  Ctrl.prototype.refresh = function(fn) {
    // fn(cardEl, cardData) — called for each rendered cell
    var cells = this.el.querySelectorAll('.card-cell');
    for (var i = 0; i < cells.length; i++) {
      var idx = +cells[i].dataset.cgIdx;
      if (idx < this.cards.length) fn(cells[i], this.cards[idx]);
    }
  };

  Ctrl.prototype.refreshBadges = function() {
    var self = this;
    var cells = this.el.querySelectorAll('.card-cell');
    for (var i = 0; i < cells.length; i++) {
      var idx = +cells[i].dataset.cgIdx;
      if (idx >= this.cards.length) continue;
      var existing = cells[i].querySelector('.card-cell-badges');
      if (existing) existing.remove();
      if (!self.opts.badges) continue;
      var badges = self.opts.badges(this.cards[idx]);
      if (!badges || !badges.length) continue;
      var html = '<div class="card-cell-badges">';
      for (var b = 0; b < badges.length; b++) {
        html += '<span class="card-cell-badge' + (badges[b].cls ? ' ' + badges[b].cls : '') + '">' + esc(badges[b].text) + '</span>';
      }
      html += '</div>';
      cells[i].insertAdjacentHTML('afterbegin', html);
    }
  };

  Ctrl.prototype.clear = function() {
    this.destroyed = true;
    this.el.removeEventListener('click', this._onClick);
    this.el.removeEventListener('contextmenu', this._onCtx);
    if (this._scrollHost && this._onScroll) {
      this._scrollHost.removeEventListener('scroll', this._onScroll);
    }
    this.el.innerHTML = '';
    if (this._marker && this._marker.parentNode) {
      this._marker.parentNode.removeChild(this._marker);
    }
    this.cards = [];
  };

  // ── Module ──
  var _grids = {}; // container → Ctrl, for CardGrid.clear()

  window.CardGrid = {
    render: function(container, opts) {
      if (_grids[container]) _grids[container].clear();
      var ctrl = new Ctrl(container, opts);
      _grids[container] = ctrl;
      return ctrl;
    },

    clear: function(container) {
      if (_grids[container]) {
        _grids[container].clear();
        delete _grids[container];
      }
    }
  };

  // ── Helpers ──
  function findScrollParent(el) {
    while (el && el !== document.documentElement) {
      var s = window.getComputedStyle(el);
      if (/(auto|scroll)/.test(s.overflow + s.overflowY)) return el;
      el = el.parentElement;
    }
    return window;
  }

  function debounce(fn, ms) {
    var t;
    return function() {
      clearTimeout(t);
      t = setTimeout(fn, ms);
    };
  }
})();
