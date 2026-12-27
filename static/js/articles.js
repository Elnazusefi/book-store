document.addEventListener("DOMContentLoaded", () => {
  const page = document.querySelector("[data-article-page]");
  const form = page?.querySelector("[data-article-search-form]");
  const input = form?.querySelector('input[name="q"]');
  const results = page?.querySelector("[data-article-results]");
  const loading = form?.querySelector("[data-article-loading]");
  const status = page?.querySelector("[data-article-status]");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  let searchTimer;
  let loadingTimer;
  let requestController;

  if (!form || !input || !results) return;

  const setBusy = (busy) => {
    results.setAttribute("aria-busy", String(busy));
    results.classList.toggle("pointer-events-none", busy);
    window.clearTimeout(loadingTimer);
    loading?.classList.add("hidden");
    loading?.classList.remove("flex");
    if (busy) {
      loadingTimer = window.setTimeout(() => {
        if (results.getAttribute("aria-busy") !== "true") return;
        loading?.classList.remove("hidden");
        loading?.classList.add("flex");
      }, 350);
    }
  };

  const loadResults = async (url, { updateHistory = true, moveFocus = false, syncInput = false } = {}) => {
    requestController?.abort();
    const controller = new AbortController();
    requestController = controller;
    setBusy(true);

    try {
      const response = await fetch(url, {
        cache: "no-store",
        headers: {
          "Accept": "text/html",
          "X-Requested-With": "XMLHttpRequest",
        },
        signal: controller.signal,
      });
      if (!response.ok) throw new Error("Article search failed");

      const nextDocument = new DOMParser().parseFromString(await response.text(), "text/html");
      const nextResults = nextDocument.querySelector("[data-article-results]");
      if (!nextResults) throw new Error("Article results not found");

      results.innerHTML = nextResults.innerHTML;
      window.lucide?.createIcons({ root: results, attrs: { "stroke-width": 1.8 } });
      if (status) {
        status.textContent = results.querySelector("[data-article-count]")?.textContent.trim() || "فهرست مقاله‌ها به‌روزرسانی شد.";
      }
      if (syncInput) input.value = url.searchParams.get("q") || "";
      if (updateHistory) window.history.pushState({}, "", url);
      if (moveFocus) {
        results.scrollIntoView({ behavior: reducedMotion.matches ? "auto" : "smooth", block: "start" });
        results.focus({ preventScroll: true });
      }
    } catch (error) {
      if (error.name !== "AbortError") window.showToast("جست‌وجوی مقاله‌ها ممکن نشد؛ دوباره تلاش کنید", "error");
    } finally {
      if (requestController === controller) {
        requestController = undefined;
        setBusy(false);
      }
    }
  };

  const search = () => {
    const url = new URL(form.action, window.location.origin);
    const query = input.value.trim();
    if (query) url.searchParams.set("q", query);
    loadResults(url);
  };

  input.addEventListener("input", () => {
    window.clearTimeout(searchTimer);
    requestController?.abort();
    searchTimer = window.setTimeout(search, 350);
  });

  form.addEventListener("submit", (event) => {
    event.preventDefault();
    window.clearTimeout(searchTimer);
    search();
  });

  results.addEventListener("click", (event) => {
    const link = event.target.closest("nav[aria-label='صفحه‌بندی'] a");
    if (!link) return;
    event.preventDefault();
    loadResults(new URL(link.href), { moveFocus: true });
  });

  window.addEventListener("popstate", () => {
    loadResults(new URL(window.location.href), { updateHistory: false, syncInput: true });
  });
});
