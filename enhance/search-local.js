/* 本地搜索兼容层:覆盖 algoliasearch(),让原版 instantsearch UI 离线可用
   数据来自 /search-index.json,响应格式与 Algolia 一致,不改 app.js 任何一行 */
(function () {
  'use strict';
  var INDEX = null;
  var LOADING = null;

  function loadIndex() {
    if (INDEX) return Promise.resolve(INDEX);
    if (!LOADING) {
      LOADING = fetch('/search-index.json')
        .then(function (r) { return r.json(); })
        .then(function (data) { INDEX = data; return data; })
        .catch(function () { return []; });
    }
    return LOADING;
  }

  function esc(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }

  function highlight(text, query) {
    var safe = esc(text);
    if (!query) return safe;
    var terms = query.trim().split(/\s+/).filter(Boolean);
    terms.forEach(function (t) {
      var re = new RegExp('(' + t.replace(/[.*+?^${}()|[\]\\]/g, '\\$&') + ')', 'gi');
      safe = safe.replace(re, '<mark>$1</mark>');
    });
    return safe;
  }

  function score(item, terms) {
    var title = (item.title || '').toLowerCase();
    var cats = (item.categories || []).join(' ').toLowerCase();
    var content = (item.content || '').toLowerCase();
    var s = 0;
    for (var i = 0; i < terms.length; i++) {
      var t = terms[i].toLowerCase();
      if (!t) continue;
      if (title.indexOf(t) !== -1) s += 10;
      if (cats.indexOf(t) !== -1) s += 5;
      if (content.indexOf(t) !== -1) s += 1;
      if (s === 0) return 0; // 所有词都需命中
    }
    return s;
  }

  window.algoliasearch = function () {
    return {
      search: function (requests) {
        var t0 = Date.now();
        return loadIndex().then(function (data) {
          return { results: requests.map(function (req) {
            var params = req.params || {};
            var query = params.query || '';
            var page = params.page || 0;
            var perPage = params.hitsPerPage || 10;
            var terms = query.trim().split(/\s+/).filter(Boolean);

            var matched = terms.length
              ? data.map(function (it) { return { it: it, sc: score(it, terms) }; })
                  .filter(function (x) { return x.sc > 0; })
                  .sort(function (a, b) { return b.sc - a.sc || (b.it.date || '').localeCompare(a.it.date || ''); })
                  .map(function (x) { return x.it; })
              : [];

            var hits = matched.slice(page * perPage, (page + 1) * perPage).map(function (it) {
              return {
                title: it.title,
                path: it.path,
                categories: it.categories,
                date: it.date,
                _highlightResult: { title: { value: highlight(it.title, query), matchLevel: 'full', matchedWords: terms } }
              };
            });
            return {
              hits: hits,
              nbHits: matched.length,
              page: page,
              nbPages: Math.ceil(matched.length / perPage),
              hitsPerPage: perPage,
              processingTimeMS: Math.max(1, Date.now() - t0),
              query: query,
              params: '',
              exhaustiveNbHits: true
            };
          }) };
        });
      }
    };
  };
})();
