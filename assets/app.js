/* MetaDocs-F 站点脚本：主题切换 / 标签页 / mermaid / 下载列表 / 目录滚动定位 / 搜索 */

/* ---------- 主题 ---------- */
(function () {
  const KEY = "metadocs-theme";
  const stored = localStorage.getItem(KEY);
  const dark = stored ? stored === "dark" : matchMedia("(prefers-color-scheme: dark)").matches;
  document.documentElement.classList.toggle("dark", dark);
  const btn = document.getElementById("theme-toggle");
  if (btn) {
    const setIcon = () => {
      btn.innerHTML = document.documentElement.classList.contains("dark") ? btn.dataset.sun : btn.dataset.moon;
    };
    setIcon();
    btn.addEventListener("click", () => {
      const isDark = document.documentElement.classList.toggle("dark");
      localStorage.setItem(KEY, isDark ? "dark" : "light");
      setIcon();
      window.dispatchEvent(new Event("theme-change"));
    });
    setIcon();
  }
})();

/* ---------- 标签页 ---------- */
(function () {
  document.querySelectorAll(".tabs").forEach((box) => {
    const sections = [...box.querySelectorAll(":scope > section[data-tab]")];
    if (!sections.length) return;
    const bar = document.createElement("div");
    bar.className = "tab-bar";
    sections.forEach((sec, i) => {
      const b = document.createElement("button");
      b.type = "button";
      b.textContent = sec.dataset.tab;
      b.addEventListener("click", () => select(i));
      bar.appendChild(b);
      sec.classList.toggle("active", i === 0);
    });
    box.prepend(bar);
    function select(i) {
      sections.forEach((s, j) => s.classList.toggle("active", i === j));
      [...bar.children].forEach((b, j) => b.classList.toggle("active", i === j));
    }
    select(0);
  });
})();

/* ---------- mermaid ---------- */
if (document.querySelector(".mermaid")) {
  const link = document.createElement("script");
  link.src = "https://cdn.jsdelivr.net/npm/mermaid@11/dist/mermaid.min.js";
  link.onload = () => {
    const dark = document.documentElement.classList.contains("dark");
    mermaid.initialize({
      startOnLoad: false,
      theme: dark ? "dark" : "default",
      fontFamily: "system-ui, sans-serif",
    });
    mermaid.run({ querySelector: ".mermaid" });
    window.addEventListener("theme-change", () => location.reload());
  };
  document.head.appendChild(link);
}

/* ---------- 下载列表（数据来自 mihomo GitHub Releases） ---------- */
(function () {
  const boxes = [...document.querySelectorAll(".download-list")];
  if (!boxes.length) return;
  const KEY = "metadocs-releases-cache";
  fetch("https://api.github.com/repos/MetaCubeX/mihomo/releases?per_page=100")
    .then((r) => (r.ok ? r.json() : Promise.reject(r.status)))
    .then((releases) => {
      localStorage.setItem(KEY, JSON.stringify(releases.map((r) => ({
        tag: r.tag_name, prerelease: r.prerelease,
        assets: r.assets.map((a) => ({ name: a.name, url: a.browser_download_url, size: a.size })),
      }))));
      render(boxes, releases.map((r) => ({
        tag: r.tag_name, prerelease: r.prerelease,
        assets: r.assets.map((a) => ({ name: a.name, url: a.browser_download_url, size: a.size })),
      })));
    })
    .catch(async () => {
      const cached = localStorage.getItem(KEY);
      if (cached) render(boxes, JSON.parse(cached));
    });

  function fmtSize(n) {
    if (n > 1048576) return (n / 1048576).toFixed(1) + " MB";
    if (n > 1024) return (n / 1024).toFixed(0) + " KB";
    return n + " B";
  }

  function render(boxes, releases) {
    boxes.forEach((box) => {
      const version = box.dataset.version; // release | alpha
      const keyword = (box.dataset.keyword || "").toLowerCase();
      const suffix = box.dataset.suffix || "";
      let rel;
      if (version === "alpha") {
        rel = releases.find((r) => /^alpha/i.test(r.tag));
      } else {
        rel = releases.find((r) => !r.prerelease) || releases.find((r) => !/^alpha/i.test(r.tag));
      }
      const ul = box.querySelector("ul");
      if (!ul) return;
      if (!rel) {
        ul.innerHTML = '<li>获取版本信息失败，请访问 <a href="https://github.com/MetaCubeX/mihomo/releases">Releases</a></li>';
        return;
      }
      const items = rel.assets.filter((a) => {
        const name = a.name.toLowerCase();
        return (!keyword || name.includes(keyword)) && (!suffix || name.endsWith("." + suffix));
      });
      if (!items.length) {
        ul.innerHTML = '<li>该版本下没有匹配的文件</li>';
        return;
      }
      ul.innerHTML = items
        .map((a) => '<li><a href="' + a.url + '" target="_blank" rel="noopener">' + a.name + '</a><span class="size">' + fmtSize(a.size) + "</span></li>")
        .join("");
    });
  }
})();

/* ---------- 目录滚动定位 ---------- */
(function () {
  const toc = document.querySelector(".toc ul");
  if (!toc) return;
  const links = [...toc.querySelectorAll("a[href^='#']")];
  const byId = new Map(links.map((a) => [a.getAttribute("href").slice(1), a]));
  const headings = [...document.querySelectorAll("main h2[id], main h3[id]")].filter((h) => byId.has(h.id));
  if (!headings.length) return;
  const active = () => {
    let cur = headings[0];
    for (const h of headings) {
      if (h.getBoundingClientRect().top <= 96) cur = h;
    }
    links.forEach((a) => a.parentElement.classList.remove("active"));
    const a = byId.get(cur.id);
    if (a) a.parentElement.classList.add("active");
  };
  document.addEventListener("scroll", active, { passive: true });
  active();
})();

/* ---------- 搜索 ---------- */
(function () {
  const btnHost = document.querySelector(".nav-actions");
  if (!btnHost) return;
  const btn = btnHost.querySelector(".nav-search");
  if (!btn) return;
  const dialog = document.createElement("div");
  dialog.className = "search-dialog";
  dialog.innerHTML =
    '<div class="search-panel"><input type="text" placeholder="搜索文档…" aria-label="搜索文档"><div class="search-results"></div></div>';
  document.body.appendChild(dialog);
  const input = dialog.querySelector("input");
  const results = dialog.querySelector(".search-results");
  let index = null;
  let items = [];
  let sel = 0;

  function load() {
    if (index) return Promise.resolve(index);
    const base = new URL(document.querySelector('link[rel="stylesheet"]').href);
    const url = new URL("search-index.json", base).href;
    return fetch(url).then((r) => r.json()).then((j) => (index = j));
  }

  function open() {
    dialog.classList.add("open");
    input.value = "";
    results.innerHTML = "";
    load().catch(() => {});
    input.focus();
  }
  function close() { dialog.classList.remove("open"); }
  btn.addEventListener("click", open);
  dialog.addEventListener("click", (e) => { if (e.target === dialog) close(); });
  document.addEventListener("keydown", (e) => {
    if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === "k") { e.preventDefault(); open(); }
    if (e.key === "Escape") close();
    if (!dialog.classList.contains("open")) return;
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      sel = Math.min(Math.max(sel + (e.key === "ArrowDown" ? 1 : -1), 0), items.length - 1);
      paint();
    }
    if (e.key === "Enter" && items[sel]) location.href = items[sel].url;
  });

  function paint() {
    [...results.children].forEach((el, i) => el.classList.toggle("selected", i === sel));
  }

  input.addEventListener("input", () => {
    const q = input.value.trim().toLowerCase();
    results.innerHTML = "";
    items = [];
    sel = 0;
    if (!index || !q) return;
    const scored = [];
    for (const p of index) {
      const t = p.title.toLowerCase();
      let score = t === q ? 100 : t.includes(q) ? 50 : 0;
      if (!score && p.text.toLowerCase().includes(q)) score = 10;
      if (score) scored.push({ p, score });
    }
    scored.sort((a, b) => b.score - a.score);
    items = scored.slice(0, 12).map((s) => s.p);
    if (!items.length) {
      results.innerHTML = '<div class="search-empty">没有找到匹配的页面</div>';
      return;
    }
    results.innerHTML = items
      .map((p) => '<a href="' + p.url + '"><div class="sr-title">' + p.title + '</div><div class="sr-text">' + p.text.slice(0, 120) + "</div></a>")
      .join("");
    paint();
  });
})();

/* ---------- 代码复制 ---------- */
(function () {
  const ICON = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect width="14" height="14" x="8" y="8" rx="2"/><path d="M4 16c-1.1 0-2-.9-2-2V4c0-1.1.9-2 2-2h10c1.1 0 2 .9 2 2"/></svg>';
  document.querySelectorAll(".prose pre").forEach((pre) => {
    const btn = document.createElement("button");
    btn.className = "copy-btn";
    btn.type = "button";
    btn.setAttribute("aria-label", "复制");
    btn.innerHTML = ICON;
    btn.addEventListener("click", async () => {
      try {
        await navigator.clipboard.writeText(pre.innerText.trimEnd());
        btn.innerHTML = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M20 6 9 17l-5-5"/></svg>';
        setTimeout(() => { btn.innerHTML = ICON; }, 1500);
      } catch (e) {}
    });
    pre.appendChild(btn);
  });
})();

/* ---------- 侧边栏文件夹折叠 ---------- */
(function () {
  document.querySelectorAll(".folder-toggle").forEach(function (btn) {
    btn.addEventListener("click", function (e) {
      e.preventDefault();
      var li = btn.closest(".sidebar-folder");
      if (!li) return;
      var open = li.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  });
})();
