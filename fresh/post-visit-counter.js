// Per-post read counter for fresh/posts/*.html
// Primary backend: same-origin Cloudflare Pages Function (/api/visit?slug=).
// Fallback: public Abacus counter (CORS-enabled, no key needed).
// Counts every page load/reload.

(function () {
  var ABACUS_NS = "atharvk-pages-dev";
  var ABACUS = "https://abacus.jasoncameron.dev";

  function ready(fn) {
    if (document.readyState === "loading") {
      document.addEventListener("DOMContentLoaded", fn);
    } else {
      fn();
    }
  }

  function num(v) {
    return typeof v === "number" && isFinite(v) && v >= 0 ? v : null;
  }

  function currentSlug() {
    return location.pathname
      .split("/")
      .pop()
      .replace(/\.html?$/i, "")
      .toLowerCase()
      .replace(/[^a-z0-9-_]/g, "")
      .slice(0, 80);
  }

  async function primary(slug) {
    try {
      var res = await fetch(
        "/api/visit?slug=" + encodeURIComponent(slug),
        { method: "POST", cache: "no-store" }
      );
      if (!res.ok) return null;
      var data = await res.json();
      return num(data && data.visits);
    } catch (e) {
      return null;
    }
  }

  async function abacus(slug) {
    try {
      var res = await fetch(
        ABACUS + "/hit/" + ABACUS_NS + "/post-" + slug,
        { cache: "no-store" }
      );
      if (!res.ok) return null;
      var data = await res.json();
      return num(data && data.value);
    } catch (e) {
      return null;
    }
  }

  ready(async function () {
    var counter = document.getElementById("readCounter");
    if (!counter) return;

    var slug = currentSlug();
    if (!slug) return;

    var reads = await primary(slug);
    if (reads === null) reads = await abacus(slug);

    if (reads !== null) {
      // Cache briefly so returning to blog.html isn't masked by KV's ~60s propagation delay.
      try {
        sessionStorage.setItem(
          "read-latest:" + slug,
          JSON.stringify({ v: reads, ts: Date.now() })
        );
      } catch (e) {}
    }

    counter.textContent =
      reads === null ? "-- reads" : reads.toLocaleString() + " READS";
  });
})();
