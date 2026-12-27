/* ============================================
   Blog Enhance —— 增量功能增强模块
   设计原则:
   1. 全部包在 IIFE 里,不污染全局(避免与 app.js 的变量冲突)
   2. 每个功能独立 try/catch,单个出错不影响其他
   3. 所有开关读自 window.ENHANCE_CONFIG
   ============================================ */
(function () {
  "use strict";

  var CFG = window.ENHANCE_CONFIG || {};
  var doc = document;
  var isPost = function () {
    return !!doc.querySelector('[itemprop="articleBody"]');
  };

  function safe(name, fn) {
    try { fn(); }
    catch (err) { console.warn("[Enhance] " + name + " 跳过:", err.message); }
  }

  function ready(fn) {
    if (doc.readyState !== "loading") fn();
    else doc.addEventListener("DOMContentLoaded", fn);
  }

  /* ---------- A1 文章目录 TOC ---------- */
  safe("TOC", function () {
    if (!CFG.toc || !isPost()) return;
    ready(function () {
      var body = doc.querySelector('[itemprop="articleBody"]');
      var heads = body.querySelectorAll("h2, h3");
      if (heads.length < 2) return;

      var toc = doc.createElement("nav");
      toc.className = "enh-toc";
      toc.innerHTML = '<div class="enh-toc-title">目录</div>';
      heads.forEach(function (h, idx) {
        if (!h.id) h.id = "enh-sec-" + idx;
        var a = doc.createElement("a");
        a.href = "#" + h.id;
        a.textContent = h.textContent.trim();
        if (h.tagName === "H3") a.className = "lv3";
        toc.appendChild(a);
      });
      doc.body.appendChild(toc);

      // 定位:滚到正文后固定在右侧
      var bodyRect = body.getBoundingClientRect();
      var place = function () {
        var r = body.getBoundingClientRect();
        if (r.top < 80 && r.bottom > 300) {
          var left = r.left + r.width + 24;
          if (left + 200 < window.innerWidth) {
            toc.style.left = (window.scrollX + left) + "px";
            toc.style.top = "90px";
          }
        }
      };
      place();
      window.addEventListener("scroll", place, { passive: true });

      // 高亮当前章节
      var links = toc.querySelectorAll("a");
      window.addEventListener("scroll", function () {
        var active = -1;
        heads.forEach(function (h, i) {
          if (h.getBoundingClientRect().top < 140) active = i;
        });
        links.forEach(function (a, i) { a.classList.toggle("active", i === active); });
      }, { passive: true });

      toc.addEventListener("click", function (e) {
        if (e.target.tagName === "A") {
          e.preventDefault();
          var t = doc.getElementById(e.target.getAttribute("href").slice(1));
          if (t) window.scrollTo({ top: t.getBoundingClientRect().top + window.scrollY - 80, behavior: "smooth" });
        }
      });
    });
  });

  /* ---------- A2 阅读进度条 ---------- */
  safe("阅读进度条", function () {
    if (!CFG.readingProgress) return;
    ready(function () {
      var bar = doc.createElement("div");
      bar.className = "enh-progress";
      doc.body.appendChild(bar);
      var update = function () {
        var h = doc.documentElement;
        var max = h.scrollHeight - h.clientHeight;
        var pct = max > 0 ? (window.scrollY / max) * 100 : 0;
        bar.style.width = pct + "%";
      };
      window.addEventListener("scroll", update, { passive: true });
      update();
    });
  });

  /* ---------- A3 回到顶部 ---------- */
  safe("回到顶部", function () {
    if (!CFG.backToTop) return;
    ready(function () {
      var btn = doc.createElement("div");
      btn.className = "enh-backtop";
      btn.title = "回到顶部";
      btn.innerHTML = "&#8593;";
      doc.body.appendChild(btn);
      btn.addEventListener("click", function () {
        window.scrollTo({ top: 0, behavior: "smooth" });
      });
      window.addEventListener("scroll", function () {
        btn.classList.toggle("show", window.scrollY > 300);
      }, { passive: true });
    });
  });

  /* ---------- A4 阅读时间提示 ---------- */
  safe("阅读时间", function () {
    if (!CFG.readingTime || !isPost()) return;
    ready(function () {
      var body = doc.querySelector('[itemprop="articleBody"]');
      var words = (body.textContent || "").replace(/\s/g, "").length;
      var mins = Math.max(1, Math.round(words / 400));
      var tip = doc.createElement("div");
      tip.className = "enh-readtime";
      tip.innerHTML = "&#9201; 预计阅读 " + mins + " 分钟";
      var meta = doc.querySelector("#brand .meta") || doc.querySelector(".meta");
      if (meta && meta.parentNode) meta.parentNode.insertBefore(tip, meta.nextSibling);
    });
  });

  /* ---------- A5 字体大小调节 ---------- */
  safe("字体调节", function () {
    if (!CFG.fontResize) return;
    ready(function () {
      var box = doc.createElement("div");
      box.className = "enh-font-tools";
      box.innerHTML = '<button title="放大字号">A+</button><button title="缩小字号">A-</button><button title="恢复默认">&#8635;</button>';
      doc.body.appendChild(box);
      var steps = [0, 1, 2, 3];
      var cur = 0;
      var apply = function () {
        var body = doc.querySelector('[itemprop="articleBody"]') || doc.body;
        body.style.fontSize = (steps[cur] === 0 ? "" : (16 + steps[cur] * 2) + "px");
        body.style.lineHeight = steps[cur] === 0 ? "" : (1.6 + steps[cur] * 0.1);
      };
      var btns = box.querySelectorAll("button");
      btns[0].addEventListener("click", function () { cur = Math.min(cur + 1, 3); apply(); });
      btns[1].addEventListener("click", function () { cur = Math.max(cur - 1, 0); apply(); });
      btns[2].addEventListener("click", function () { cur = 0; apply(); });
    });
  });

  /* ---------- B7 文章点赞 ---------- */
  safe("点赞", function () {
    if (!CFG.like || !isPost()) return;
    ready(function () {
      var key = (CFG.likeStoragePrefix || "blog-like-") + location.pathname;
      var count = parseInt(localStorage.getItem(key) || "0", 10);
      var liked = localStorage.getItem(key + "-liked") === "1";
      var btn = doc.createElement("button");
      btn.className = "enh-like" + (liked ? " liked" : "");
      var render = function () {
        btn.innerHTML = '<span class="enh-heart">' + (liked ? "&#10084;" : "&#9825;") + "</span> 赞 " + count;
      };
      render();
      btn.addEventListener("click", function () {
        if (liked) return;
        liked = true; count += 1;
        localStorage.setItem(key, String(count));
        localStorage.setItem(key + "-liked", "1");
        btn.classList.add("liked");
        render();
      });
      var body = doc.querySelector('[itemprop="articleBody"]');
      if (body) body.parentNode.insertBefore(btn, body.nextSibling);
    });
  });

  /* ---------- C11 每日一言 ---------- */
  safe("每日一言", function () {
    if (!CFG.hitokoto) return;
    ready(function () {
      var box = doc.createElement("div");
      box.className = "enh-hitokoto";
      // 展开的便签内容
      var card = doc.createElement("div");
      card.className = "enh-hito-card";
      // 收起态的竖排小标签
      var tab = doc.createElement("div");
      tab.className = "enh-hito-tab";
      tab.innerHTML = "一言";
      box.appendChild(card);
      box.appendChild(tab);
      doc.body.appendChild(box);

      var lines = CFG.hitokotoLines || [];
      if (!lines.length) { box.style.display = "none"; return; }

      var idx;
      if (CFG.hitokotoMode === "random") {
        idx = Math.floor(Math.random() * lines.length);
      } else {
        // daily: 按日期取模,同一天全站显示同一句
        var d = new Date();
        var dayNum = Math.floor(Date.UTC(d.getFullYear(), d.getMonth(), d.getDate()) / 86400000);
        idx = dayNum % lines.length;
      }
      var content = doc.createElement("span");
      content.className = "enh-hito-text";
      content.innerHTML = '<span class="enh-paw">✿</span>' + lines[idx];
      card.appendChild(content);
    });
  });

  /* ---------- C13 花瓣飘落 ---------- */
  safe("花瓣", function () {
    if (!CFG.petals) return;
    ready(function () {
      var layer = doc.createElement("div");
      layer.className = "enh-petals";
      doc.body.appendChild(layer);
      var n = CFG.petalCount || 18;
      if (window.innerWidth < 768) n = Math.round(n / 2);
      for (var i = 0; i < n; i++) {
        var p = doc.createElement("div");
        p.className = "enh-petal";
        p.style.left = Math.random() * 100 + "%";
        p.style.animationDuration = (7 + Math.random() * 8) + "s";
        p.style.animationDelay = (-Math.random() * 12) + "s";
        p.style.opacity = String(0.4 + Math.random() * 0.5);
        p.style.transform = "scale(" + (0.6 + Math.random() * 0.8) + ")";
        layer.appendChild(p);
      }
    });
  });

  /* ---------- C14 自定义光标 ---------- */
  safe("自定义光标", function () {
    if (!CFG.customCursor) return;
    if (window.matchMedia("(pointer: coarse)").matches) return;
    ready(function () {
      var cur = doc.createElement("div");
      cur.className = "enh-cursor";
      cur.textContent = "🐾";
      doc.body.appendChild(cur);
      doc.addEventListener("mousemove", function (e) {
        cur.style.left = e.clientX + "px";
        cur.style.top = e.clientY + "px";
      });
      doc.addEventListener("mouseover", function (e) {
        cur.style.transform = "translate(-50%, -50%) scale(1.4)";
      });
      doc.addEventListener("mouseout", function () {
        cur.style.transform = "translate(-50%, -50%) scale(1)";
      });
    });
  });

  /* ---------- 打字机副标题 ---------- */
  safe("打字机", function () {
    if (!CFG.typewriter) return;
    ready(function () {
      var el = doc.querySelector("#brand p.meta");
      if (!el) return;
      var lines = CFG.typewriterLines || [];
      if (!lines.length) return;
      el.classList.add("enh-typewriter");
      var li = 0, ci = 0, deleting = false;
      function tick() {
        var text = lines[li];
        ci += deleting ? -1 : 1;
        el.textContent = text.slice(0, ci);
        var delay = deleting ? 60 : 120;
        if (!deleting && ci === text.length) { deleting = true; delay = 1800; }
        else if (deleting && ci === 0) { deleting = false; li = (li + 1) % lines.length; delay = 400; }
        setTimeout(tick, delay);
      }
      setTimeout(tick, 600);
    });
  });

  /* ---------- 鼠标点击特效 ---------- */
  safe("点击特效", function () {
    if (!CFG.clickEffect) return;
    ready(function () {
      var chars = ["❤", "✿", "🌸", "✨"];
      doc.addEventListener("click", function (e) {
        var s = doc.createElement("span");
        s.className = "enh-click-particle";
        s.textContent = chars[Math.floor(Math.random() * chars.length)];
        s.style.left = e.clientX + "px";
        s.style.top = e.clientY + "px";
        s.style.color = ["#e9546b", "#ed6ea0", "#ec8c69"][Math.floor(Math.random() * 3)];
        doc.body.appendChild(s);
        setTimeout(function () { s.remove(); }, 900);
      });
    });
  });

  /* ---------- 滚动淡入 ---------- */
  safe("淡入", function () {
    if (!CFG.fadeIn) return;
    ready(function () {
      var targets = doc.querySelectorAll(".posts .item, .cards .item, .segments .item");
      if (!("IntersectionObserver" in window) || !targets.length) {
        targets.forEach(function (t) { t.classList.add("in"); });
        return;
      }
      targets.forEach(function (t) { t.classList.add("enh-fade"); });
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (en) {
          if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); }
        });
      }, { threshold: 0.08 });
      targets.forEach(function (t) { io.observe(t); });
    });
  });

  /* ---------- E20 Waline 评论 ---------- */
  safe("Waline", function () {
    if (!CFG.waline) return;
    if (!CFG.walineServerURL) {
      console.warn("[Enhance] Waline 已开启但未填 walineServerURL,跳过");
      return;
    }
    ready(function () {
      if (!isPost()) return;
      var host = doc.querySelector('[itemprop="articleBody"]');
      if (!host) return;
      var box = doc.createElement("div");
      box.id = "waline";
      box.className = "enh-waline";
      host.parentNode.appendChild(box);
      var loadScript = function (src, cb) {
        var s = doc.createElement("script");
        s.src = src; s.onload = cb; doc.head.appendChild(s);
      };
      var loadStyle = function (href) {
        var l = doc.createElement("link");
        l.rel = "stylesheet"; l.href = href; doc.head.appendChild(l);
      };
      loadStyle("https://unpkg.com/@waline/client@v3/dist/waline.css");
      loadScript("https://unpkg.com/@waline/client@v3/dist/waline.js", function () {
        if (window.Waline) {
          window.Waline.init({ el: "#waline", serverURL: CFG.walineServerURL });
        }
      });
    });
  });

})();
