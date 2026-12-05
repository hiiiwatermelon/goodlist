/* 选品库 · 前端交互逻辑 */
(function () {
  "use strict";

  var PAGE_SIZE = 24;
  var state = {
    all: [],
    filtered: [],
    query: "",
    source: "all",
    sort: "default",
    page: 1
  };

  var el = {
    grid: document.getElementById("grid"),
    resultsInfo: document.getElementById("resultsInfo"),
    pagination: document.getElementById("pagination"),
    emptyState: document.getElementById("emptyState"),
    searchInput: document.getElementById("searchInput"),
    clearBtn: document.getElementById("clearBtn"),
    sortSelect: document.getElementById("sortSelect"),
    filters: document.getElementById("filters"),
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

  function applyFilters() {
    var q = state.query.trim().toLowerCase();
    state.filtered = state.all.filter(function (item) {
      var matchQuery = !q || item.name.toLowerCase().indexOf(q) !== -1;
      var matchSource = state.source === "all" || sourceOf(item.url) === state.source;
      return matchQuery && matchSource;
    });

    if (state.sort === "name") {
      state.filtered.sort(function (a, b) {
        return a.name.localeCompare(b.name, "zh-CN");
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
      return '' +
        '<article class="card">' +
          '<div class="card-head">' +
            '<span class="card-no">' + escapeHTML(item.no) + '</span>' +
            '<h3 class="card-title" title="' + escapeHTML(item.name) + '">' + highlight(item.name, q) + '</h3>' +
          '</div>' +
          '<div class="card-foot">' +
            '<span class="source-tag">' + escapeHTML(sourceLabel(src)) + '</span>' +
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
  }

  function renderPagination(total) {
    var totalPages = Math.max(1, Math.ceil(total / PAGE_SIZE));
    if (totalPages <= 1) {
      el.pagination.innerHTML = "";
      return;
    }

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
      if (p === "…") {
        html += '<span class="page-ellipsis">…</span>';
      } else {
        html += '<button class="page-btn' + (p === state.page ? " active" : "") + '" data-page="' + p + '">' + p + "</button>";
      }
    });

    html += '<button class="page-btn" data-page="' + (state.page + 1) + '"' + (state.page === totalPages ? " disabled" : "") + ' aria-label="下一页">›</button>';
    el.pagination.innerHTML = html;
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
      applyFilters();
      render();
    }, 180));

    el.clearBtn.addEventListener("click", function () {
      el.searchInput.value = "";
      state.query = "";
      state.page = 1;
      el.clearBtn.hidden = true;
      applyFilters();
      render();
      el.searchInput.focus();
    });

    el.filters.addEventListener("click", function (e) {
      var chip = e.target.closest(".filter-chip");
      if (!chip) return;
      el.filters.querySelectorAll(".filter-chip").forEach(function (c) { c.classList.remove("active"); });
      chip.classList.add("active");
      state.source = chip.dataset.source;
      state.page = 1;
      applyFilters();
      render();
    });

    el.sortSelect.addEventListener("change", function () {
      state.sort = el.sortSelect.value;
      state.page = 1;
      applyFilters();
      render();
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

  fetch("data/products.json")
    .then(function (r) {
      if (!r.ok) throw new Error("HTTP " + r.status);
      return r.json();
    })
    .then(init)
    .catch(function (err) {
      el.resultsInfo.textContent = "数据加载失败：" + err.message;
      console.error(err);
    });
})();
