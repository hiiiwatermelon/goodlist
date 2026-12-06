/* 选品库 · 前端交互逻辑 */
(function () {
  "use strict";

  var PAGE_SIZE = 24;
  var state = {
    all: [],
    filtered: [],
    sold: {},          // { no: { sold, title } }
    query: "",
    tag: "all",
    source: "all",
    sort: "default",
    page: 1,
    rankTag: "学习"
  };

  var el = {
    grid: document.getElementById("grid"),
    resultsInfo: document.getElementById("resultsInfo"),
    pagination: document.getElementById("pagination"),
    emptyState: document.getElementById("emptyState"),
    searchInput: document.getElementById("searchInput"),
    clearBtn: document.getElementById("clearBtn"),
    sortSelect: document.getElementById("sortSelect"),
    tagFilters: document.getElementById("tagFilters"),
    sourceFilters: document.getElementById("sourceFilters"),
    rankingPanel: document.getElementById("rankingPanel"),
    rankingTabs: document.getElementById("rankingTabs"),
    rankingList: document.getElementById("rankingList"),
    rankingNote: document.getElementById("rankingNote"),
    heroCount: document.getElementById("heroCount"),
    headerStats: document.getElementById("headerStats"),
    footerCount: document.getElementById("footerCount")
  };

  function escapeHTML(s) {
    return String(s).replace(/[&<>"']/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c];
    });
  }

  function highlight(text, query) {
    var safe = escapeHTML(text);
    if (!query) return safe;
    var q = escapeHTML(query);
    try {
      var re = new RegExp("(" + q.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + ")", "gi");
      return safe.replace(re, "<mark>$1</mark>");
    } catch (e) {
      return safe;
    }
  }

  function sourceOf(url) {
    try {
      var host = new URL(url).hostname;
      if (host.indexOf("xhslink") !== -1) return "xhslink.com";
      if (host.indexOf("xiaohongshu") !== -1) return "xiaohongshu.com";
      return host;
    } catch (e) {
      return "未知来源";
    }
  }

  function sourceLabel(src) {
    if (src === "xhslink.com") return "短链接";
    if (src === "xiaohongshu.com") return "小红书直达";
    return src;
  }

  function tagLabel(tag) {
    if (tag === "学习") return "📚 学习";
    if (tag === "职场") return "💼 职场";
    return "🔧 其他";
  }

  function tagClass(tag) {
    if (tag === "学习") return "learn";
    if (tag === "职场") return "work";
    return "other";
  }

  function soldOf(item) {
    var s = state.sold[item.no];
    return s && typeof s.sold === "number" ? s.sold : null;
  }

  function formatSold(n) {
    if (n === null) return "—";
    if (n >= 10000) return (n / 10000).toFixed(n % 10000 === 0 ? 0 : 1) + "万";
    return String(n);
  }

  function applyFilters() {
    var q = state.query.trim().toLowerCase();
    state.filtered = state.all.filter(function (item) {
      var matchQuery = !q || item.name.toLowerCase().indexOf(q) !== -1;
      var matchTag = state.tag === "all" || item.tag === state.tag;
      var matchSource = state.source === "all" || sourceOf(item.url) === state.source;
      return matchQuery && matchTag && matchSource;
    });

    if (state.sort === "name") {
      state.filtered.sort(function (a, b) { return a.name.localeCompare(b.name, "zh-CN"); });
    } else if (state.sort === "sold") {
      state.filtered.sort(function (a, b) { return (soldOf(b) || -1) - (soldOf(a) || -1); });
    } else if (state.sort === "soldAsc") {
      state.filtered.sort(function (a, b) {
        var sa = soldOf(a), sb = soldOf(b);
        if (sa === null) return 1;
        if (sb === null) return -1;
        return sa - sb;
      });
    }

    var totalPages = Math.max(1, Math.ceil(state.filtered.length / PAGE_SIZE));
    if (state.page > totalPages) state.page = totalPages;
  }

  function render() {
    var total = state.filtered.length;
    var start = (state.page - 1) * PAGE_SIZE;
    var pageItems = state.filtered.slice(start, start + PAGE_SIZE);
    var q = state.query.trim();

    el.grid.innerHTML = pageItems.map(function (item) {
      var src = sourceOf(item.url);
      var sold = soldOf(item);
      return '' +
        '<article class="card">' +
          '<div class="card-head">' +
            '<span class="card-no">' + escapeHTML(item.no) + '</span>' +
            '<h3 class="card-title" title="' + escapeHTML(item.name) + '">' + highlight(item.name, q) + '</h3>' +
          '</div>' +
          '<div class="card-foot">' +
            '<div style="display:flex;gap:6px;align-items:center;flex-wrap:wrap">' +
              '<span class="tag-badge ' + tagClass(item.tag) + '">' + tagLabel(item.tag) + '</span>' +
              '<span class="source-tag">' + escapeHTML(sourceLabel(src)) + '</span>' +
              (sold !== null ? '<span class="sold-badge">已售 ' + formatSold(sold) + '</span>' : '') +
            '</div>' +
            '<div class="card-actions">' +
              '<button class="action-btn ghost" data-copy="' + escapeHTML(item.url) + '" title="复制链接">复制链接</button>' +
              '<a class="action-btn primary" href="' + escapeHTML(item.url) + '" target="_blank" rel="noopener noreferrer" title="打开链接">前往 ↗</a>' +
            '</div>' +
          '</div>' +
        '</article>';
    }).join("");

    el.emptyState.hidden = total !== 0;
    el.grid.hidden = total === 0;

    if (total === 0) {
      el.resultsInfo.textContent = "没有找到匹配的商品";
    } else {
      var from = start + 1;
      var to = Math.min(start + PAGE_SIZE, total);
      el.resultsInfo.innerHTML = "显示 <strong>" + from + "–" + to + "</strong> 条，共 <strong>" + total + "</strong> 条商品" + (q ? '（关键词「' + escapeHTML(q) + '」）' : "");
    }

    renderPagination(total);
    renderRanking();
  }

  function renderPagination(total) {
    var totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (totalPages <= 1) { el.pagination.innerHTML = ""; return; }

    var html = '<button class="page-btn" data-page="' + (state.page - 1) + '"' + (state.page === 1 ? " disabled" : "") + ' aria-label="上一页">‹</button>';
    var pages = [];
    var current = state.page;
    if (totalPages <= 7) {
      for (var i = 1; i <= totalPages; i++) pages.push(i);
    } else {
      pages.push(1);
      if (current > 3) pages.push("…");
      var s = Math.max(2, current - 1);
      var e = Math.min(totalPages - 1, current + 1);
      for (var j = s; j <= e; j++) pages.push(j);
      if (current < totalPages - 2) pages.push("…");
      pages.push(totalPages);
    }
    pages.forEach(function (p) {
      if (p === "…") html += '<span class="page-ellipsis">…</span>';
      else html += '<button class="page-btn' + (p === state.page ? " active" : "") + '" data-page="' + p + '">' + p + "</button>";
    });
    html += '<button class="page-btn" data-page="' + (state.page + 1) + '"' + (state.page === totalPages ? " disabled" : "") + ' aria-label="下一页">›</button>';
    el.pagination.innerHTML = html;
  }

  function renderRanking() {
    var soldCount = Object.keys(state.sold).filter(function (k) { return state.sold[k] && typeof state.sold[k].sold === "number"; }).length;
    if (soldCount === 0) {
      el.rankingPanel.hidden = true;
      return;
    }
    el.rankingPanel.hidden = false;
    el.rankingNote.textContent = "基于小红书商品页「已售」快照 · 已采集 " + soldCount.toLocaleString("zh-CN") + " 件";

    var matched = state.all.filter(function (item) {
      var match = state.rankTag === "副业"
        ? item.subtag === "副业"
        : item.tag === state.rankTag;
      return match && soldOf(item) !== null;
    }).sort(function (a, b) { return soldOf(b) - soldOf(a); });
    // 副业清单条目较少，全部展示；其他标签只显示 Top 10
    var top = state.rankTag === "副业" ? matched : matched.slice(0, 10);

    if (top.length === 0) {
      el.rankingList.innerHTML = '<li class="ranking-empty">该分类暂无销量数据</li>';
      return;
    }

    el.rankingList.innerHTML = top.map(function (item, i) {
      return '<li class="rank-item">' +
        '<span class="rank-num">' + (i + 1) + '</span>' +
        '<div class="rank-info">' +
          '<a class="rank-name" href="' + escapeHTML(item.url) + '" target="_blank" rel="noopener noreferrer" title="' + escapeHTML(item.name) + '">' + escapeHTML(item.name) + '</a>' +
        '</div>' +
        '<span class="rank-sold">已售 ' + formatSold(soldOf(item)) + '</span>' +
      '</li>';
    }).join("");
  }

  function showToast(msg) {
    var toast = document.querySelector(".toast");
    if (!toast) {
      toast = document.createElement("div");
      toast.className = "toast";
      document.body.appendChild(toast);
    }
    toast.textContent = msg;
    toast.classList.add("show");
    clearTimeout(toast._timer);
    toast._timer = setTimeout(function () { toast.classList.remove("show"); }, 2000);
  }

  function debounce(fn, wait) {
    var timer;
    return function () {
      var ctx = this, args = arguments;
      clearTimeout(timer);
      timer = setTimeout(function () { fn.apply(ctx, args); }, wait);
    };
  }

  function bindEvents() {
    el.searchInput.addEventListener("input", debounce(function () {
      state.query = el.searchInput.value;
      state.page = 1;
      el.clearBtn.hidden = !state.query;
      applyFilters(); render();
    }, 180));

    el.clearBtn.addEventListener("click", function () {
      el.searchInput.value = "";
      state.query = "";
      state.page = 1;
      el.clearBtn.hidden = true;
      applyFilters(); render();
      el.searchInput.focus();
    });

    el.tagFilters.addEventListener("click", function (e) {
      var chip = e.target.closest(".filter-chip");
      if (!chip) return;
      el.tagFilters.querySelectorAll(".filter-chip").forEach(function (c) { c.classList.remove("active"); });
      chip.classList.add("active");
      state.tag = chip.dataset.tag;
      state.page = 1;
      applyFilters(); render();
    });

    el.sourceFilters.addEventListener("click", function (e) {
      var chip = e.target.closest(".filter-chip");
      if (!chip) return;
      el.sourceFilters.querySelectorAll(".filter-chip").forEach(function (c) { c.classList.remove("active"); });
      chip.classList.add("active");
      state.source = chip.dataset.source;
      state.page = 1;
      applyFilters(); render();
    });

    el.sortSelect.addEventListener("change", function () {
      state.sort = el.sortSelect.value;
      state.page = 1;
      applyFilters(); render();
    });

    el.rankingTabs.addEventListener("click", function (e) {
      var tab = e.target.closest(".rank-tab");
      if (!tab) return;
      el.rankingTabs.querySelectorAll(".rank-tab").forEach(function (t) { t.classList.remove("active"); });
      tab.classList.add("active");
      state.rankTag = tab.dataset.rankTag;
      renderRanking();
    });

    el.pagination.addEventListener("click", function (e) {
      var btn = e.target.closest(".page-btn");
      if (!btn || btn.disabled) return;
      var page = parseInt(btn.dataset.page, 10);
      if (isNaN(page) || page < 1) return;
      state.page = page;
      render();
      window.scrollTo({ top: document.querySelector(".results").offsetTop - 80, behavior: "smooth" });
    });

    el.grid.addEventListener("click", function (e) {
      var btn = e.target.closest("[data-copy]");
      if (!btn) return;
      var url = btn.dataset.copy;
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(url).then(function () { showToast("链接已复制"); })
          .catch(function () { fallbackCopy(url); });
      } else {
        fallbackCopy(url);
      }
    });

    document.addEventListener("keydown", function (e) {
      if (e.key === "/" && document.activeElement !== el.searchInput) {
        e.preventDefault();
        el.searchInput.focus();
      }
    });
  }

  function fallbackCopy(text) {
    var ta = document.createElement("textarea");
    ta.value = text;
    ta.style.position = "fixed";
    ta.style.opacity = "0";
    document.body.appendChild(ta);
    ta.select();
    try { document.execCommand("copy"); showToast("链接已复制"); }
    catch (e) { showToast("复制失败，请手动复制"); }
    document.body.removeChild(ta);
  }

  function init(data) {
    state.all = Array.isArray(data) ? data : [];
    var count = state.all.length.toLocaleString("zh-CN");
    el.heroCount.textContent = count;
    el.footerCount.textContent = count;
    el.headerStats.innerHTML = '<div class="stat"><strong>' + count + '</strong><span>商品总数</span></div>';
    applyFilters();
    render();
    bindEvents();
  }

  // 并行加载商品数据和销量数据
  Promise.all([
    fetch("data/products.json").then(function (r) { if (!r.ok) throw new Error("HTTP " + r.status); return r.json(); }),
    fetch("data/sold.json").then(function (r) { return r.ok ? r.json() : {}; }).catch(function () { return {}; })
  ])
    .then(function (results) {
      state.sold = results[1] || {};
      init(results[0]);
    })
    .catch(function (err) {
      el.resultsInfo.textContent = "数据加载失败：" + err.message;
      console.error(err);
    });
})();
