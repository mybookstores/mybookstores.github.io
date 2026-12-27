/* 音乐播放器 —— 网易云API + 歌词 + 三种播放模式,原生JS,不依赖主题 */
(function () {
  'use strict';
  var CFG = window.ENHANCE_CONFIG || {};
  // 网易云歌单ID,可在 config.js 里改
  var PLAYLIST_ID = CFG.musicPlaylistId || '7570130950';
  var API = 'https://api.injahow.cn/meting/?type=playlist&id=' + PLAYLIST_ID;

  function ready(fn) {
    if (document.readyState !== 'loading') fn();
    else document.addEventListener('DOMContentLoaded', fn);
  }
  ready(function () {
    if (CFG.music === false) return;
    var wrap = document.createElement('div');
    wrap.className = 'enh-music';
    wrap.innerHTML =
      '<span class="close" title="关闭">×</span>' +
      '<div class="row"><div class="disc"></div><div class="info">' +
      '<div class="title">♪ 加载中…</div><div class="artist">网易云音乐</div></div>' +
      '<span class="toggle">▶</span></div>' +
      '<div class="ctrl">' +
      '<button data-a="prev" title="上一首">⏮</button>' +
      '<button data-a="play" class="toggle-btn">▶</button>' +
      '<button data-a="next" title="下一首">⏭</button>' +
      '<button data-a="mode" title="播放模式">🔁</button>' +
      '</div><div class="lyric">加载歌词中…</div><audio></audio>';
    document.body.appendChild(wrap);

    var audio = wrap.querySelector('audio');
    var titleEl = wrap.querySelector('.title');
    var artistEl = wrap.querySelector('.artist');
    var lyricEl = wrap.querySelector('.lyric');
    var modeBtn = wrap.querySelector('[data-a="mode"]');
    var playBtn = wrap.querySelector('.toggle-btn');
    var toggle = wrap.querySelector('.toggle');
    var songs = [], idx = 0, playing = false;
    var modes = [
      { key: 'loop', icon: '🔁', label: '列表循环' },
      { key: 'random', icon: '🔀', label: '随机播放' },
      { key: 'single', icon: '🔂', label: '单曲循环' }
    ];
    var modeIdx = 0;

    wrap.querySelector('.close').onclick = function () { wrap.classList.add('hidden'); };

    function loadLrc(song) {
      lyricEl.textContent = '♪ 暂无歌词';
      if (!song.lrc) return;
      fetch(song.lrc).then(function (r) { return r.text(); }).then(function (text) {
        var lines = text.split('\n').map(function (l) {
          return l.replace(/^\[\d+:\d+(?:\.\d+)?\]/, '').trim();
        }).filter(function (l) {
          return l && l.indexOf('[') !== 0 && !/by:|offset:/i.test(l);
        });
        lyricEl.textContent = lines.slice(0, 6).join(' / ') || '♪ 纯音乐,请欣赏';
      }).catch(function () {});
    }

    function play(i) {
      if (!songs.length) return;
      idx = (i + songs.length) % songs.length;
      var s = songs[idx];
      titleEl.textContent = s.title || s.name || '未知歌曲';
      artistEl.textContent = s.artist || s.author || '';
      audio.src = s.url;
      loadLrc(s);
      audio.play().then(function () { setPlaying(true); }).catch(function () { setPlaying(false); });
    }
    function setPlaying(v) {
      playing = v;
      wrap.classList.toggle('playing', v);
      toggle.textContent = v ? '⏸' : '▶';
      playBtn.textContent = v ? '⏸' : '▶';
    }
    function next() {
      if (!songs.length) return;
      if (modes[modeIdx].key === 'random') play(Math.floor(Math.random() * songs.length));
      else play(idx + 1);
    }
    function prev() { if (songs.length) play(idx - 1); }

    toggle.onclick = playBtn.onclick = function () {
      if (!songs.length) return;
      if (playing) { audio.pause(); setPlaying(false); }
      else { audio.play().then(function () { setPlaying(true); }).catch(function () {}); }
    };
    wrap.querySelector('[data-a="next"]').onclick = next;
    wrap.querySelector('[data-a="prev"]').onclick = prev;
    modeBtn.onclick = function () {
      modeIdx = (modeIdx + 1) % modes.length;
      modeBtn.textContent = modes[modeIdx].icon;
      modeBtn.title = modes[modeIdx].label;
    };
    audio.onended = function () {
      if (modes[modeIdx].key === 'single') { audio.currentTime = 0; audio.play(); }
      else next();
    };

    // 拉取歌单(本地代理优先,失败则直连)
    var localAPI = '/enhance/music-proxy?id=' + encodeURIComponent(PLAYLIST_ID);
    function loadFrom(url, fallback) {
      fetch(url).then(function (r) { return r.ok ? r.json() : Promise.reject(); })
        .then(function (data) {
          if (Array.isArray(data) && data.length) { songs = data; play(0); }
          else if (fallback) loadFrom(fallback, null);
        })
        .catch(function () { if (fallback) loadFrom(fallback, null); else titleEl.textContent = '♪ 音乐加载失败'; });
    }
    loadFrom(localAPI, API);
  });
})();
