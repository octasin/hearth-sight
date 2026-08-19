// ── Trend chart ──
var _trendChart = null;
var _trendReady = false;  // true after first animation completes (via 'rendered')

// Replace undefined with null — ECharts handles null but not undefined in series data.
function _safeVal(v) { return v == null ? null : v; }

function loadTrendChart() {
  if (_trendChart) return;
  var el = document.getElementById('trend-chart');

  // Defer init to next frame so the tab pane (just switched from display:none)
  // has been laid out with non-zero dimensions by the browser.
  requestAnimationFrame(function () {
    if (_trendChart) return;

    // Double-check: element must have non-zero size before init.
    if (el.offsetWidth === 0 || el.offsetHeight === 0) {
      requestAnimationFrame(function () {
        if (_trendChart) return;
        _trendChart = echarts.init(el);
        _initTrendChart(el);
      });
      return;
    }

    _trendChart = echarts.init(el);
    _initTrendChart(el);
  });

  function _initTrendChart(el) {
    _trendChart.showLoading({
      text: '加载中...',
      color: '#4a8c3f',
      maskColor: 'transparent',
      textColor: '#4a3b2a',
    });

    // Clear any stale 'rendered' listener from a previous (disposed) chart.
    _trendChart.off('rendered');

    // Only enable resize after the initial animation fully completes.
    // Setting _trendReady=true right after setOption() would allow the
    // ResizeObserver to call resize() during animation, which can trigger
    // a secondary data-processing pass that crashes on zero-size frames.
    _trendChart.on('rendered', function onFirstRender() {
      _trendReady = true;
      _trendChart.off('rendered', onFirstRender);
    });

    new ResizeObserver(function (entries) {
      if (!_trendReady) return;
      var r = entries[0].contentRect;
      if (r.width > 0 && r.height > 0) _trendChart.resize();
    }).observe(el);

    Promise.all([
      fetch('/api/tags/' + tagId + '/version-counts'),
      fetch('/api/version-stats')
    ])
      .then(function(responses) { return Promise.all(responses.map(function(r) { return r.json(); })); })
      .then(function(results) {
        _trendChart.hideLoading();
        var tagData = results[0];
        var statData = results[1];
        var pts = tagData.points || [];
        if (!pts.length) {
          _trendChart.setOption({
            title: {
              text: '暂无趋势数据',
              left: 'center',
              top: 'center',
              textStyle: { color: '#4a3b2a', fontSize: 14, fontWeight: 400 },
            },
            xAxis: { show: false }, yAxis: { show: false }, series: [],
          }, { notMerge: true });
          return;
        }

        // Build version → total card count map
        var totalMap = {};
        (statData.points || []).forEach(function(d) { totalMap[d.version] = d.card_count; });

        var versions = pts.map(function(d) { return d.version; });
        var allData  = pts.map(function(d) { return _safeVal(d.card_count); });
        var non0Data = pts.map(function(d) { return _safeVal(d.non_zero_count); });
        var eq1Data  = pts.map(function(d) { return _safeVal(d.eq1_count); });
        var distData = pts.map(function(d) { return _safeVal(d.distinct_count); });
        var totalData = versions.map(function(v) { return _safeVal(totalMap[v]); });

        _trendChart.setOption({
          animation: true,
          tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(30,30,30,0.92)',
            borderColor: 'transparent',
            textStyle: { color: '#fff', fontSize: 12 },
            formatter: function(params) {
              var v = versions[params[0].dataIndex];
              var lines = ['<span style=\"font-family:monospace;font-size:11px;color:rgba(255,255,255,0.5)\">' + v + '</span>'];
              var totalVal = null, totalCards = null;
              for (var i = 0; i < params.length; i++) {
                var p = params[i];
                if (p.seriesName === '总数') totalVal = p.value;
                if (p.seriesName === '总卡数') totalCards = p.value;
                lines.push(
                  '<span style=\"display:inline-block;width:8px;height:8px;border-radius:50%;background:' + p.color + ';margin-right:6px;\"></span>'
                  + p.seriesName + ': <b>' + (p.value != null ? p.value.toLocaleString() : '—') + '</b>'
                );
              }
              if (totalVal != null && totalCards != null && totalCards > 0) {
                lines.push(
                  '<span style=\"display:inline-block;width:8px;height:8px;margin-right:6px;\"></span>'
                  + '占比: <b>' + (totalVal / totalCards * 100).toFixed(1) + '%</b>'
                );
              }
              return lines.join('<br/>');
            }
          },
          legend: {
            data: ['总数', '非零', '=1', 'distinct', '总卡数'],
            top: 4,
            textStyle: { fontSize: 12, color: '#4a3b2a' },
            itemWidth: 20, itemHeight: 2,
          },
          grid: { left: 52, right: 52, top: 36, bottom: 52 },
          xAxis: [{
            type: 'category', data: versions,
            axisLabel: { show: false }, axisTick: { show: false }, splitLine: { show: false },
          }],
          yAxis: [
            {
              type: 'value', name: '数量',
              nameTextStyle: { fontSize: 10, color: '#4a3b2a' },
              axisLabel: { fontSize: 11, formatter: function(v) { return v >= 1000 ? (v/1000).toFixed(0)+'k' : v; } },
              splitLine: { lineStyle: { color: 'rgba(0,0,0,0.06)' } },
            },
            {
              type: 'value', name: 'distinct',
              nameTextStyle: { fontSize: 10, color: '#4a3b2a' },
              axisLabel: { fontSize: 11 },
              splitLine: { show: false },
            }
          ],
          dataZoom: [
            { type: 'inside', xAxisIndex: 0, zoomOnMouseWheel: true, moveOnMouseMove: true },
            { type: 'slider', xAxisIndex: 0, height: 20, bottom: 10,
              borderColor: 'transparent',
              backgroundColor: 'rgba(0,0,0,0.04)',
              fillerColor: 'rgba(74,140,63,0.12)',
              handleStyle: { color: '#4a8c3f' },
              textStyle: { fontSize: 10 },
            },
          ],
          series: [
            { name: '总数', type: 'line', data: allData, yAxisIndex: 0,
              lineStyle: { color: '#4a8c3f', width: 1.5 }, itemStyle: { color: '#4a8c3f' },
              symbol: 'none', emphasis: { symbol: 'circle', symbolSize: 5 },
            },
            { name: '非零', type: 'line', data: non0Data, yAxisIndex: 0,
              lineStyle: { color: '#b8860b', width: 1.5, type: 'dashed' }, itemStyle: { color: '#b8860b' },
              symbol: 'none', emphasis: { symbol: 'circle', symbolSize: 5 },
            },
            { name: '=1', type: 'line', data: eq1Data, yAxisIndex: 0,
              lineStyle: { color: '#1e90ff', width: 1 }, itemStyle: { color: '#1e90ff' },
              symbol: 'none', emphasis: { symbol: 'circle', symbolSize: 5 },
              areaStyle: { color: new echarts.graphic.LinearGradient(0,0,0,1,
                [{offset:0, color:'rgba(30,144,255,0.15)'},{offset:1, color:'rgba(30,144,255,0)'}]) },
            },
            { name: 'distinct', type: 'line', data: distData, yAxisIndex: 1,
              lineStyle: { color: '#dc143c', width: 2 }, itemStyle: { color: '#dc143c' },
              symbol: 'circle', symbolSize: 3,
            },
            { name: '总卡数', type: 'line', data: totalData, yAxisIndex: 0,
              lineStyle: { color: '#8b7bb5', width: 1.2, type: 'dashed' }, itemStyle: { color: '#8b7bb5' },
              symbol: 'none', emphasis: { symbol: 'circle', symbolSize: 4 },
            },
          ]
        }, { notMerge: true });
      })
      .catch(function() {
        _trendChart.hideLoading();
        _trendChart.setOption({
          title: {
            text: '加载失败',
            left: 'center',
            top: 'center',
            textStyle: { color: '#c62828', fontSize: 14, fontWeight: 400 },
          },
          xAxis: { show: false }, yAxis: { show: false }, series: [],
        }, { notMerge: true });
      });
  }
}
