(function () {
  var root = document.documentElement;
  try { var saved = localStorage.getItem("theme"); if (saved) root.setAttribute("data-theme", saved); } catch (e) {}

  document.addEventListener("DOMContentLoaded", function () {
    // light or dark
    var theme = document.querySelector(".theme-btn");
    theme.addEventListener("click", function () {
      var dark = root.getAttribute("data-theme") === "dark" ||
        (!root.getAttribute("data-theme") && matchMedia("(prefers-color-scheme: dark)").matches);
      var next = dark ? "light" : "dark";
      root.setAttribute("data-theme", next);
      try { localStorage.setItem("theme", next); } catch (e) {}
    });

    // menu on phones
    var btn = document.querySelector(".menu-btn"), menu = document.getElementById("menu");
    btn.addEventListener("click", function () {
      btn.setAttribute("aria-expanded", menu.classList.toggle("open"));
    });

    // enlarge a picture
    var pics = document.querySelectorAll(".gallery button");
    if (pics.length) {
      var box = document.createElement("dialog"), big = document.createElement("img");
      box.className = "lightbox"; box.appendChild(big); document.body.appendChild(box);
      box.addEventListener("click", function () { box.close(); });
      pics.forEach(function (b) {
        var img = b.querySelector("img");
        b.setAttribute("aria-label", "Enlarge: " + img.alt);
        b.addEventListener("click", function () { big.src = img.src; big.alt = img.alt; box.showModal(); });
      });
    }

    // copy a command
    document.querySelectorAll("pre.cmd").forEach(function (pre) {
      if (!navigator.clipboard) return;
      var text = pre.textContent, b = document.createElement("button");
      b.type = "button"; b.textContent = "Copy";
      b.addEventListener("click", function () {
        navigator.clipboard.writeText(text).then(function () {
          b.textContent = "Copied"; setTimeout(function () { b.textContent = "Copy"; }, 1500);
        });
      });
      pre.appendChild(b);
    });

    // Point the download links at the newest release. If GitHub cannot be asked,
    // the links written into the page stay as they are, and they work too.
    var repos = {};
    document.querySelectorAll("[data-repo]").forEach(function (a) { repos[a.dataset.repo] = 1; });
    Object.keys(repos).forEach(function (repo) {
      var key = "release:" + repo, kept = null;
      try { kept = JSON.parse(sessionStorage.getItem(key)); } catch (e) {}
      if (kept) return show(repo, kept);
      fetch("https://api.github.com/repos/imdsafi09/" + repo + "/releases/latest")
        .then(function (r) { if (!r.ok) throw r.status; return r.json(); })
        .then(function (d) {
          var rel = { version: d.tag_name.replace(/^v/, ""), files: d.assets.map(function (a) {
            return { name: a.name, size: a.size, url: a.browser_download_url }; }) };
          try { sessionStorage.setItem(key, JSON.stringify(rel)); } catch (e) {}
          show(repo, rel);
        }).catch(function () {});
    });

    function show(repo, rel) {
      var all = true;
      document.querySelectorAll('[data-repo="' + repo + '"]').forEach(function (a) {
        var want = new RegExp(a.dataset.asset);
        var file = rel.files.filter(function (f) { return want.test(f.name); })[0];
        if (!file) { all = false; return; }
        var size = Math.round(file.size / 1048576) + " MB";
        a.href = file.url;
        var small = a.querySelector("small");
        if (small) small.textContent = "Version " + rel.version + " · " + size;
        var tr = a.closest("tr");
        if (tr) tr.querySelector("[data-size]").textContent = size;
      });
      if (all) document.querySelectorAll('[data-version="' + repo + '"]').forEach(function (s) { s.textContent = rel.version; });
    }
  });
})();
