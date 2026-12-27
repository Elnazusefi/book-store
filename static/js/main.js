document.addEventListener("DOMContentLoaded", () => {
  window.lucide?.createIcons({ attrs: { "stroke-width": 1.8 } });

  const themeToggle = document.querySelector("[data-theme-toggle]");
  const systemThemeQuery = window.matchMedia("(prefers-color-scheme: dark)");
  const readSavedTheme = () => {
    try { return window.localStorage.getItem("elibook-theme"); }
    catch (error) { return null; }
  };
  const applyTheme = (theme) => {
    const isDark = theme === "dark";
    document.documentElement.classList.toggle("dark", isDark);
    document.documentElement.style.colorScheme = theme;
    document.querySelector("[data-theme-color]")?.setAttribute("content", isDark ? "#121816" : "#F5F1E8");
    const nextThemeLabel = isDark ? "فعال‌کردن تم روشن" : "فعال‌کردن تم تاریک";
    themeToggle?.setAttribute("aria-label", nextThemeLabel);
    themeToggle?.setAttribute("title", nextThemeLabel);
    themeToggle?.setAttribute("aria-pressed", String(isDark));
  };
  applyTheme(document.documentElement.classList.contains("dark") ? "dark" : "light");
  themeToggle?.addEventListener("click", () => {
    const nextTheme = document.documentElement.classList.contains("dark") ? "light" : "dark";
    try { window.localStorage.setItem("elibook-theme", nextTheme); } catch (error) {}
    applyTheme(nextTheme);
  });
  systemThemeQuery.addEventListener("change", (event) => {
    if (!readSavedTheme()) applyTheme(event.matches ? "dark" : "light");
  });

  const header = document.querySelector("[data-site-header]");
  const updateHeader = () => header?.classList.toggle("shadow-soft", window.scrollY > 16);
  updateHeader(); window.addEventListener("scroll", updateHeader, { passive: true });

  const searchToggle = header?.querySelector("[data-search-toggle]");
  const searchForm = header?.querySelector("#site-search");
  const searchInput = searchForm?.querySelector("#global-search");
  const setSearchOpen = (open) => {
    searchToggle.setAttribute("aria-expanded", String(open));
    searchForm.classList.toggle("hidden", !open);
    if (open) searchInput.focus();
  };
  searchToggle?.addEventListener("click", () => setSearchOpen(searchToggle.getAttribute("aria-expanded") !== "true"));
  document.addEventListener("click", (event) => {
    if (searchToggle?.getAttribute("aria-expanded") === "true" &&
        !searchToggle.contains(event.target) && !searchForm.contains(event.target)) setSearchOpen(false);
  });
  header?.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && searchToggle?.getAttribute("aria-expanded") === "true") {
      event.preventDefault();
      setSearchOpen(false);
      searchToggle.focus();
    }
  });
  window.matchMedia("(min-width: 1024px)").addEventListener("change", () => {
    if (searchToggle) setSearchOpen(false);
  });

  // Also catch failures that happened before this deferred script ran.
  document.addEventListener("error", (event) => {
    if (event.target.matches?.("img[data-book-cover]")) event.target.remove();
  }, true);
  const prepareBookCovers = (root) => {
    root.querySelectorAll("img[data-book-cover]").forEach((cover) => {
      if (cover.complete) {
        if (!cover.naturalWidth) cover.remove();
      } else if (cover.matches(".home-book-cover")) {
        cover.classList.add("is-loading");
        cover.addEventListener("load", () => cover.classList.remove("is-loading"), { once: true });
      }
    });
  };
  prepareBookCovers(document);

  const menuButton = document.querySelector("[data-menu-button]");
  const menu = document.querySelector("[data-mobile-menu]");
  const menuClose = menu?.querySelector("[data-menu-close]");
  const menuBackdrop = menu?.querySelector("[data-menu-backdrop]");
  const menuPanel = menu?.querySelector("[data-menu-panel]");
  const setMenuOpen = (open, restoreFocus = true) => {
    if (!menu || !menuButton) return;
    menu.classList.toggle("is-open", open);
    menu.setAttribute("aria-hidden", String(!open));
    menuButton.setAttribute("aria-expanded", String(open));
    document.body.classList.toggle("mobile-menu-open", open);
    if (open) window.requestAnimationFrame(() => menuClose?.focus({ preventScroll: true }));
    else if (restoreFocus) menuButton.focus({ preventScroll: true });
  };
  menuButton?.addEventListener("click", () => setMenuOpen(menuButton.getAttribute("aria-expanded") !== "true", false));
  menuClose?.addEventListener("click", () => setMenuOpen(false));
  menuBackdrop?.addEventListener("click", () => setMenuOpen(false));
  menu?.querySelectorAll("a").forEach((link) => link.addEventListener("click", () => setMenuOpen(false, false)));
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && menu?.classList.contains("is-open")) setMenuOpen(false);
    if (event.key !== "Tab" || !menu?.classList.contains("is-open") || !menuPanel) return;
    const focusable = [...menuPanel.querySelectorAll('a[href], button:not([disabled]), input:not([disabled])')];
    if (!focusable.length) return;
    const first = focusable[0];
    const last = focusable[focusable.length - 1];
    if (event.shiftKey && document.activeElement === first) { event.preventDefault(); last.focus(); }
    else if (!event.shiftKey && document.activeElement === last) { event.preventDefault(); first.focus(); }
  });
  window.addEventListener("resize", () => {
    if (window.innerWidth >= 1024 && menu?.classList.contains("is-open")) setMenuOpen(false, false);
  }, { passive: true });

  const logoutDialog = document.querySelector("[data-logout-dialog]");
  const logoutCancelButtons = logoutDialog?.querySelectorAll("[data-logout-cancel]") || [];
  const logoutConfirmButton = logoutDialog?.querySelector("[data-logout-confirm]");
  const logoutConfirmLabel = logoutDialog?.querySelector("[data-logout-confirm-label]");
  let pendingLogoutForm;
  let logoutTrigger;
  let isLogoutSubmitting = false;

  const closeLogoutDialog = () => {
    if (!(logoutDialog instanceof HTMLDialogElement) || !logoutDialog.open || isLogoutSubmitting) return;
    logoutDialog.close("cancel");
  };

  document.querySelectorAll("form[action]").forEach((form) => {
    const action = new URL(form.action, window.location.origin);
    if (!action.pathname.endsWith("/logout/")) return;

    form.addEventListener("submit", (event) => {
      if (!(logoutDialog instanceof HTMLDialogElement) || isLogoutSubmitting) return;
      event.preventDefault();
      pendingLogoutForm = form;
      logoutTrigger = event.submitter || document.activeElement;
      logoutDialog.showModal();
      document.body.classList.add("logout-dialog-open");
      window.requestAnimationFrame(() => logoutDialog.querySelector("[data-logout-cancel]")?.focus({ preventScroll: true }));
    });
  });

  logoutCancelButtons.forEach((button) => button.addEventListener("click", closeLogoutDialog));
  logoutConfirmButton?.addEventListener("click", () => {
    if (!pendingLogoutForm || isLogoutSubmitting) return;
    isLogoutSubmitting = true;
    logoutConfirmButton.disabled = true;
    logoutConfirmButton.setAttribute("aria-busy", "true");
    if (logoutConfirmLabel) logoutConfirmLabel.textContent = "در حال خروج…";
    pendingLogoutForm.submit();
  });
  logoutDialog?.addEventListener("click", (event) => {
    if (event.target === logoutDialog) closeLogoutDialog();
  });
  logoutDialog?.addEventListener("cancel", (event) => {
    event.preventDefault();
    closeLogoutDialog();
  });
  logoutDialog?.addEventListener("close", () => {
    document.body.classList.remove("logout-dialog-open");
    pendingLogoutForm = undefined;
    if (!isLogoutSubmitting && logoutTrigger instanceof HTMLElement) logoutTrigger.focus({ preventScroll: true });
    logoutTrigger = undefined;
  });

  const editionDetailsDialogs = [...document.querySelectorAll("[data-edition-details-dialog]")];
  const reducedMotionQuery = window.matchMedia("(prefers-reduced-motion: reduce)");
  const syncEditionDetailsScrollLock = () => {
    const isOpen = editionDetailsDialogs.some((dialog) => dialog.open);
    if (isOpen && !document.documentElement.classList.contains("edition-details-open")) {
      const scrollbarWidth = Math.max(0, window.innerWidth - document.documentElement.clientWidth);
      document.documentElement.style.setProperty("--edition-scrollbar-compensation", `${scrollbarWidth}px`);
    }
    document.documentElement.classList.toggle("edition-details-open", isOpen);
    document.body.classList.toggle("edition-details-open", isOpen);
    if (!isOpen) document.documentElement.style.removeProperty("--edition-scrollbar-compensation");
  };

  document.querySelectorAll("[data-edition-details-open]").forEach((button) => {
    button.addEventListener("click", () => {
      const dialog = document.getElementById(button.dataset.editionDetailsOpen);
      if (!(dialog instanceof HTMLDialogElement)) return;
      dialog.showModal();
      syncEditionDetailsScrollLock();
      window.requestAnimationFrame(() => dialog.querySelector("[data-edition-details-close]")?.focus({ preventScroll: true }));
    });
  });

  editionDetailsDialogs.forEach((dialog) => {
    dialog.querySelector("[data-edition-details-close]")?.addEventListener("click", () => dialog.close());
    dialog.addEventListener("click", (event) => {
      if (event.target === dialog) dialog.close();
    });
    dialog.addEventListener("close", syncEditionDetailsScrollLock);
  });

  window.addEventListener("resize", () => {
    if (window.innerWidth < 1024) return;
    editionDetailsDialogs.filter((dialog) => dialog.open).forEach((dialog) => dialog.close());
  }, { passive: true });

  document.querySelectorAll("[data-password-toggle]").forEach((button) => {
    button.addEventListener("click", () => {
      const input = button.closest("[data-password-field]")?.querySelector("input");
      if (!input) return;
      const shouldShow = input.type === "password";
      input.type = shouldShow ? "text" : "password";
      button.setAttribute("aria-label", shouldShow ? "پنهان کردن رمز عبور" : "نمایش رمز عبور");
      button.setAttribute("aria-pressed", String(shouldShow));
      input.focus({ preventScroll: true });
    });
  });

  const toAsciiDigits = (value) => value
    .replace(/[۰-۹]/g, (digit) => String("۰۱۲۳۴۵۶۷۸۹".indexOf(digit)))
    .replace(/[٠-٩]/g, (digit) => String("٠١٢٣٤٥٦٧٨٩".indexOf(digit)))
    .replace(/[^0-9]/g, "");

  const validationMessage = (input) => {
    const kind = input.dataset.validationKind;
    if (!kind) return "";
    if (!input.value.trim()) {
      if (kind === "phone") return "وارد کردن شماره موبایل الزامی است.";
      if (kind === "otp") return "کد تأیید را وارد کنید.";
      return kind === "email" ? "وارد کردن ایمیل الزامی است." : "وارد کردن رمز عبور الزامی است.";
    }
    if (kind === "email" && input.validity.typeMismatch) {
      return "یک نشانی ایمیل معتبر وارد کنید.";
    }
    if (kind === "signup-password" && input.value.length < 8) {
      return "رمز عبور باید حداقل ۸ نویسه باشد.";
    }
    const digits = toAsciiDigits(input.value);
    if (kind === "phone" && !/^09\d{9}$/.test(digits)) {
      return "شماره موبایل را به‌صورت ۰۹xxxxxxxxx وارد کنید.";
    }
    if (kind === "otp" && !/^\d{6}$/.test(digits)) {
      return "کد تأیید باید ۶ رقم باشد.";
    }
    return "";
  };

  const initializeValidation = (root = document) => {
    root.querySelectorAll("[data-validation-kind]").forEach((input) => {
      if (input.dataset.validationBound === "true") return;
      input.dataset.validationBound = "true";
      const showValidation = () => {
        const container = input.closest("[data-field-container]");
        const serverError = container?.querySelector("[data-server-error]");
        const error = container?.querySelector("[data-client-error]");
        if (serverError) {
          input.setCustomValidity("");
          input.removeAttribute("data-validation-state");
          if (error) {
            error.textContent = "";
            error.classList.add("hidden");
          }
          return;
        }
        const message = validationMessage(input);
        input.setCustomValidity(message);
        input.toggleAttribute("data-validation-state", Boolean(message));
        if (message) input.dataset.validationState = "invalid";
        else delete input.dataset.validationState;
        if (error) {
          error.textContent = message;
          error.classList.toggle("hidden", !message);
        }
      };
      input.addEventListener("blur", showValidation);
      input.addEventListener("input", () => {
        input.closest("[data-field-container]")?.querySelectorAll("[data-server-error]").forEach((error) => error.remove());
        input.setCustomValidity("");
        if (input.hasAttribute("data-validate-on-input") || input.dataset.validationState === "invalid") {
          showValidation();
        }
      });
    });
  };

  const initializeNumericInputs = (root = document) => {
    root.querySelectorAll("[data-numeric-input]").forEach((input) => {
      if (input.dataset.numericBound === "true") return;
      input.dataset.numericBound = "true";
      const digitPattern = /^[0-9۰-۹٠-٩]+$/;
      const allowedControlKeys = new Set([
        "Backspace", "Delete", "Tab", "Enter", "Escape",
        "ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End",
      ]);

      input.addEventListener("keydown", (event) => {
        if (event.ctrlKey || event.metaKey || event.altKey || allowedControlKeys.has(event.key)) return;
        if (!digitPattern.test(event.key)) event.preventDefault();
      });

      input.addEventListener("beforeinput", (event) => {
        if (!event.inputType.startsWith("insert") || event.data === null) return;
        if (!digitPattern.test(event.data)) event.preventDefault();
      });

      input.addEventListener("paste", (event) => {
        const pastedValue = event.clipboardData?.getData("text") ?? "";
        const numericValue = toAsciiDigits(pastedValue);
        event.preventDefault();
        if (!numericValue) return;
        input.setRangeText(numericValue, input.selectionStart ?? input.value.length, input.selectionEnd ?? input.value.length, "end");
        input.dispatchEvent(new Event("input", { bubbles: true }));
      });

      input.addEventListener("input", () => {
        const numericValue = toAsciiDigits(input.value);
        if (numericValue !== input.value) input.value = numericValue;
      });
    });
  };

  const initializeOtpAutoSubmit = (root = document) => {
    root.querySelectorAll("[data-auto-submit-code]").forEach((form) => {
      if (form.dataset.autoSubmitBound === "true") return;
      form.dataset.autoSubmitBound = "true";
      const otpInput = form.querySelector("[data-otp-code]");
      if (!otpInput) return;
      let autoSubmitted = false;
      otpInput.addEventListener("input", () => {
        const code = toAsciiDigits(otpInput.value);
        if (code.length < 6) {
          autoSubmitted = false;
          return;
        }
        if (code.length === 6 && !autoSubmitted && form.checkValidity()) {
          autoSubmitted = true;
          form.requestSubmit();
        }
      });
    });
  };

  const formatCountdown = (totalSeconds) => {
    const minutes = Math.floor(totalSeconds / 60).toLocaleString("fa-IR", {
      minimumIntegerDigits: 2,
      useGrouping: false,
    });
    const seconds = (totalSeconds % 60).toLocaleString("fa-IR", {
      minimumIntegerDigits: 2,
      useGrouping: false,
    });
    return `${minutes}:${seconds}`;
  };

  const initializeResendTimers = (root = document) => {
    root.querySelectorAll("[data-resend-form]").forEach((form) => {
      if (form.dataset.timerBound === "true") return;
      form.dataset.timerBound = "true";
      const button = form.querySelector("[data-resend-button]");
      const label = form.querySelector("[data-resend-label]");
      let remaining = Number.parseInt(form.dataset.remainingSeconds || "0", 10);
      if (!button || !label || remaining <= 0) return;
      const update = () => {
        if (!button.isConnected) return;
        if (remaining <= 0) {
          button.disabled = false;
          label.textContent = "ارسال دوباره کد";
          return;
        }
        label.textContent = `ارسال مجدد تا ${formatCountdown(remaining)}`;
        remaining -= 1;
        window.setTimeout(update, 1000);
      };
      update();
    });
  };

  const initializeAuthPanel = (root = document) => {
    initializeValidation(root);
    initializeNumericInputs(root);
    initializeOtpAutoSubmit(root);
    initializeResendTimers(root);
    window.lucide?.createIcons({ attrs: { "stroke-width": 1.8 } });
  };

  initializeValidation();
  initializeNumericInputs();
  initializeOtpAutoSubmit();
  initializeResendTimers();

  const authPanel = document.querySelector("[data-auth-panel]");
  authPanel?.addEventListener("submit", async (event) => {
    const form = event.target.closest("form");
    if (!form || !authPanel.contains(form) || form.dataset.ajaxSubmitting === "true") return;
    event.preventDefault();
    form.dataset.ajaxSubmitting = "true";

    const button = event.submitter || form.querySelector('button[type="submit"], button:not([type])');
    const originalButtonText = button?.textContent;
    if (button) {
      button.disabled = true;
      button.setAttribute("aria-busy", "true");
      if (button.dataset.submittingLabel) button.textContent = button.dataset.submittingLabel;
    }

    try {
      const submitUrl = form.getAttribute("action") || window.location.href;
      const response = await fetch(submitUrl, {
        method: "POST",
        body: new FormData(form),
        headers: { "X-Requested-With": "XMLHttpRequest" },
      });
      if (!response.ok) throw new Error("Auth request failed");

      const html = await response.text();
      const nextDocument = new DOMParser().parseFromString(html, "text/html");
      const nextPanel = nextDocument.querySelector("[data-auth-panel]");
      if (!nextPanel) {
        window.location.assign(response.url);
        return;
      }

      authPanel.innerHTML = nextPanel.innerHTML;
      window.history.replaceState({}, "", response.url);
      initializeAuthPanel(authPanel);
      window.requestAnimationFrame(() => authPanel.querySelector("input:not([type='hidden'])")?.focus({ preventScroll: true }));
    } catch (error) {
      delete form.dataset.ajaxSubmitting;
      if (button) {
        button.disabled = false;
        button.removeAttribute("aria-busy");
        if (originalButtonText !== undefined) button.textContent = originalButtonText;
      }
      let requestError = form.querySelector("[data-auth-request-error]");
      if (!requestError) {
        requestError = document.createElement("p");
        requestError.className = "form-error mb-4 text-sm leading-6 text-error";
        requestError.setAttribute("role", "alert");
        requestError.dataset.authRequestError = "";
        form.prepend(requestError);
      }
      requestError.textContent = "ارتباط برقرار نشد. لطفاً دوباره تلاش کنید.";
    }
  });

  document.querySelectorAll("[data-wishlist-form]").forEach((form) => {
    form.addEventListener("submit", async (event) => {
      event.preventDefault();
      if (document.body.dataset.authenticated !== "true") {
        window.location.href = form.dataset.loginUrl;
        return;
      }

      const relatedForms = [...document.querySelectorAll(`[data-wishlist-form][data-edition-id="${form.dataset.editionId}"]`)];
      const relatedButtons = relatedForms.map((item) => item.querySelector("[data-wishlist-button]")).filter(Boolean);
      relatedButtons.forEach((button) => {
        button.disabled = true;
        button.setAttribute("aria-busy", "true");
      });

      try {
        const response = await fetch(form.action, {
          method: "POST",
          body: new FormData(form),
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        if (!response.ok) throw new Error("Wishlist request failed");
        const data = await response.json();
        relatedForms.forEach((item) => {
          const button = item.querySelector("[data-wishlist-button]");
          button?.setAttribute("aria-pressed", String(data.is_wishlisted));
          button?.setAttribute("aria-label", data.is_wishlisted ? "حذف کتاب از قفسه" : "افزودن کتاب به قفسه");
        });
        window.showToast(data.message, "success");
      } catch (error) {
        window.showToast("انجام عملیات ممکن نشد؛ دوباره تلاش کنید", "error");
      } finally {
        relatedButtons.forEach((button) => {
          button.disabled = false;
          button.removeAttribute("aria-busy");
        });
      }
    });
  });

  const cartPage = document.querySelector("[data-cart-page]");
  const cartStatus = cartPage?.querySelector("[data-cart-status]");
  const formatCartPrice = (value) => `${Number(value).toLocaleString("fa-IR")} تومان`;
  const formatPersianNumber = (value) => Number(value).toLocaleString("fa-IR", { useGrouping: false });

  const updateCartBadge = (count) => {
    const cartLink = document.querySelector("[data-cart-link]");
    if (!cartLink) return;
    cartLink.setAttribute("aria-label", `سبد خرید؛ ${formatPersianNumber(count)} کالا`);
    let badge = cartLink.querySelector("[data-cart-count]");
    if (count < 1) {
      badge?.remove();
      return;
    }
    if (!badge) {
      badge = document.createElement("span");
      badge.dataset.cartCount = "";
      badge.className = "absolute -end-1 -top-1 grid size-5 place-items-center rounded-full bg-accent-fill text-[10px] font-bold text-white";
      cartLink.append(badge);
    }
    badge.textContent = formatPersianNumber(count);
  };

  cartPage?.querySelectorAll("[data-cart-quantity-form]").forEach((form) => {
    const input = form.querySelector('input[name="quantity"]');
    const itemTotal = form.closest("article")?.querySelector("[data-cart-item-total]");
    let updateTimer;

    const updateQuantity = async () => {
      if (!input || form.getAttribute("aria-busy") === "true") return;
      const min = Number(input.min) || 1;
      const max = Number(input.max) || Number.MAX_SAFE_INTEGER;
      const quantity = Math.min(max, Math.max(min, Number.parseInt(input.value, 10) || min));
      input.value = String(quantity);
      if (String(quantity) === input.dataset.currentQuantity) return;
      const formData = new FormData(form);

      form.setAttribute("aria-busy", "true");
      form.classList.add("opacity-60");
      input.disabled = true;
      if (cartStatus) cartStatus.textContent = "در حال به‌روزرسانی سبد خرید";

      try {
        const response = await fetch(form.action, {
          method: "POST",
          body: formData,
          headers: { "X-Requested-With": "XMLHttpRequest" },
        });
        if (!response.ok) throw new Error("Cart update failed");
        const data = await response.json();
        input.value = String(data.quantity);
        input.dataset.currentQuantity = String(data.quantity);
        if (itemTotal) itemTotal.textContent = formatCartPrice(data.item_total);
        const cartTotal = cartPage.querySelector("[data-cart-total]");
        if (cartTotal) cartTotal.textContent = formatCartPrice(data.cart_total);
        updateCartBadge(data.cart_count);
        if (cartStatus) cartStatus.textContent = data.message;
      } catch (error) {
        input.value = input.dataset.currentQuantity;
        if (cartStatus) cartStatus.textContent = "به‌روزرسانی سبد خرید انجام نشد.";
        window.showToast("به‌روزرسانی سبد خرید ممکن نشد؛ دوباره تلاش کنید", "error");
      } finally {
        input.disabled = false;
        form.removeAttribute("aria-busy");
        form.classList.remove("opacity-60");
      }
    };

    input?.addEventListener("input", () => {
      window.clearTimeout(updateTimer);
      updateTimer = window.setTimeout(updateQuantity, 400);
    });
    input?.addEventListener("change", () => {
      window.clearTimeout(updateTimer);
      updateQuantity();
    });
    form.addEventListener("submit", (event) => {
      event.preventDefault();
      window.clearTimeout(updateTimer);
      updateQuantity();
    });
  });

  document.querySelectorAll("[data-avatar-input]").forEach((input) => {
    const filename = input.closest("[data-field-container]")?.querySelector("[data-avatar-filename]");
    input.addEventListener("change", () => {
      if (!filename) return;
      filename.textContent = input.files?.[0]?.name || filename.dataset.defaultText || "فایلی انتخاب نشده";
    });
  });

  const catalogPage = document.querySelector("[data-catalog-page]");
  const catalogForm = catalogPage?.querySelector("[data-catalog-filter-form]");
  const catalogResults = catalogPage?.querySelector("[data-catalog-results]");
  const catalogLoading = catalogForm?.querySelector("[data-catalog-loading]");
  const catalogStatus = catalogPage?.querySelector("[data-catalog-status]");
  let catalogSearchTimer;
  let catalogLoadingTimer;
  let catalogRequestController;

  const setCatalogBusy = (busy) => {
    if (!catalogResults) return;
    catalogResults.setAttribute("aria-busy", String(busy));
    catalogResults.classList.toggle("pointer-events-none", busy);
    window.clearTimeout(catalogLoadingTimer);
    catalogLoading?.classList.add("hidden");
    catalogLoading?.classList.remove("flex");
    if (busy) {
      catalogLoadingTimer = window.setTimeout(() => {
        if (catalogResults.getAttribute("aria-busy") !== "true") return;
        catalogLoading?.classList.remove("hidden");
        catalogLoading?.classList.add("flex");
      }, 300);
    }
  };

  const syncCatalogForm = (url) => {
    if (!catalogForm) return;
    const values = {
      q: url.searchParams.get("q") || "",
      category: url.searchParams.get("category") || "",
      sort: url.searchParams.get("sort") || "newest",
    };
    Object.entries(values).forEach(([name, value]) => {
      const field = catalogForm.elements.namedItem(name);
      if (field instanceof HTMLInputElement || field instanceof HTMLSelectElement) field.value = value;
    });
    if (searchInput) searchInput.value = values.q;
  };

  const loadCatalogResults = async (url, { updateHistory = true, moveFocus = false } = {}) => {
    if (!catalogResults) return;
    catalogRequestController?.abort();
    const requestController = new AbortController();
    catalogRequestController = requestController;
    setCatalogBusy(true);

    try {
      const response = await fetch(url, {
        headers: { "X-Requested-With": "XMLHttpRequest" },
        signal: requestController.signal,
      });
      if (!response.ok) throw new Error("Catalog request failed");
      const documentFragment = new DOMParser().parseFromString(await response.text(), "text/html");
      const nextResults = documentFragment.querySelector("[data-catalog-results]");
      if (!nextResults) throw new Error("Catalog results not found");

      catalogResults.innerHTML = nextResults.innerHTML;
      prepareBookCovers(catalogResults);
      window.lucide?.createIcons({ root: catalogResults, attrs: { "stroke-width": 1.8 } });
      syncCatalogForm(url);
      if (catalogStatus) catalogStatus.textContent = nextResults.querySelector("[data-catalog-count]")?.textContent.trim() || "فهرست کتاب‌ها به‌روزرسانی شد.";
      if (updateHistory) window.history.pushState({}, "", url);
      if (moveFocus) {
        catalogResults.scrollIntoView({ behavior: reducedMotionQuery.matches ? "auto" : "smooth", block: "start" });
        catalogResults.focus({ preventScroll: true });
      }
    } catch (error) {
      if (error.name !== "AbortError") window.showToast("نمایش کتاب‌ها ممکن نشد؛ دوباره تلاش کنید", "error");
    } finally {
      if (catalogRequestController === requestController) {
        catalogRequestController = undefined;
        setCatalogBusy(false);
      }
    }
  };

  const applyCatalogFilters = () => {
    if (!catalogForm) return;
    const url = new URL(catalogForm.action, window.location.origin);
    const formData = new FormData(catalogForm);
    formData.delete("page");
    formData.forEach((value, key) => {
      const normalizedValue = String(value).trim();
      if (normalizedValue) url.searchParams.set(key, normalizedValue);
    });
    loadCatalogResults(url);
  };

  catalogForm?.addEventListener("change", (event) => {
    if (!(event.target instanceof HTMLSelectElement)) return;
    window.clearTimeout(catalogSearchTimer);
    applyCatalogFilters();
  });

  catalogForm?.addEventListener("input", (event) => {
    if (!(event.target instanceof HTMLInputElement) || event.target.name !== "q") return;
    window.clearTimeout(catalogSearchTimer);
    catalogRequestController?.abort();
    catalogSearchTimer = window.setTimeout(applyCatalogFilters, 450);
  });

  catalogForm?.addEventListener("submit", (event) => {
    event.preventDefault();
    window.clearTimeout(catalogSearchTimer);
    applyCatalogFilters();
  });

  catalogResults?.addEventListener("click", (event) => {
    const link = event.target.closest("nav[aria-label='صفحه‌بندی'] a");
    if (!link) return;
    event.preventDefault();
    loadCatalogResults(new URL(link.href), { moveFocus: true });
  });

  if (catalogPage) {
    window.addEventListener("popstate", () => {
      loadCatalogResults(new URL(window.location.href), { updateHistory: false });
    });
  }

  const spotlight = document.querySelector("[data-spotlight]");
  const controls = spotlight?.querySelector("[data-spotlight-controls]");
  if (controls) {
    const covers = spotlight.querySelectorAll(".spotlight-volume");
    const descriptions = spotlight.querySelectorAll("[data-spotlight-copy]");
    const links = spotlight.querySelectorAll("[data-spotlight-link]");
    const dots = controls.querySelectorAll(".spotlight-dot");
    const announcement = spotlight.querySelector("[data-spotlight-announcement]");
    const interval = 5000;
    let timer;
    let hovering = false;
    let active = 0;
    let turning = false;
    let pendingSteps = 0;
    const coverPath = (from, to) => {
      // Three positions on an ellipse. For two books, pass through the empty
      // right slot on the way back so the covers never cross in front.
      let arc = to === (from + 1) % 3 ? 1 : -1;
      if (covers.length === 2 && from === 0) arc = -2;
      const slotAngle = 2 * Math.PI / 3;
      const samples = 24;
      return Array.from({ length: samples + 1 }, (_, index) => {
        const angle = (from + arc * index / samples) * slotAngle;
        const depth = Math.cos(angle);
        // Normalize the resting side positions to +/-1 horizontally and 1 back.
        const side = -Math.sin(angle) / Math.sin(slotAngle);
        const back = (1 - depth) / (1 - Math.cos(slotAngle));
        const scale = 1 - .2 * back;
        // Spread the covers apart before the nearer one takes the lead.
        const x = side * (45 + 7 * (depth + .5));
        const tilt = side * (14 - 8 * (depth + .5));
        return {
          transform: `translate(${x}%, ${-4 * back}%) rotate(${tilt}deg) scale(${scale})`,
          zIndex: Math.round(100 * (1 + depth)),
          filter: `brightness(${scale})`,
        };
      });
    };
    const schedule = () => {
      window.clearTimeout(timer);
      const canRotate = !reducedMotionQuery.matches && !document.hidden &&
        !hovering && !spotlight.querySelector(":focus-visible");
      announcement.setAttribute("aria-live", canRotate ? "off" : "polite");
      if (canRotate) timer = window.setTimeout(() => turnPage(1), interval);
    };
    const turnPage = async (step) => {
      if (turning) {
        pendingSteps = (pendingSteps + step) % covers.length;
        return;
      }
      const animations = [];
      active = (active + step + covers.length) % covers.length;
      covers.forEach((cover, index) => {
        const from = Number(cover.dataset.position);
        const to = (index - active + covers.length) % covers.length;
        cover.dataset.position = to;
        if (!reducedMotionQuery.matches && cover.animate) {
          const motion = cover.animate(coverPath(from, to), {
            duration: 720,
            easing: "cubic-bezier(.42, 0, .58, 1)",
          });
          animations.push(motion.finished);
        }
        descriptions[index].classList.toggle("invisible", index !== active);
        links[index].classList.toggle("hidden", index !== active);
        dots[index].classList.toggle("is-current", index === active);
      });
      schedule();
      if (!animations.length) return;
      turning = true;
      await Promise.allSettled(animations);
      turning = false;
      if (pendingSteps) {
        const next = Math.sign(pendingSteps);
        pendingSteps -= next;
        turnPage(next);
      }
    };
    schedule();
    controls.classList.remove("hidden");
    document.addEventListener("visibilitychange", schedule);
    reducedMotionQuery.addEventListener("change", schedule);
    spotlight.addEventListener("focusin", schedule);
    spotlight.addEventListener("focusout", schedule);
    spotlight.addEventListener("pointerover", (event) => {
      if (event.pointerType !== "mouse") return;
      const overContent = !controls.contains(event.target);
      if (hovering === overContent) return;
      hovering = overContent;
      schedule();
    });
    spotlight.addEventListener("pointerleave", (event) => {
      if (event.pointerType !== "mouse") return;
      hovering = false;
      schedule();
    });
    controls.querySelectorAll("[data-step]").forEach((button) => {
      button.addEventListener("click", () => turnPage(Number(button.dataset.step)));
    });
  }

  const profileDashboard = document.querySelector("[data-profile-dashboard]");
  if (profileDashboard) {
    profileDashboard.querySelectorAll("[data-order-details-open]").forEach((link) => {
      const dialog = document.getElementById(link.getAttribute("aria-controls"));
      if (!dialog?.showModal) return;

      link.addEventListener("click", (event) => {
        if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
        event.preventDefault();
        dialog.showModal();
        dialog.scrollTop = 0;
      });
      dialog.addEventListener("click", (event) => {
        if (event.target === dialog) dialog.close();
      });
    });

    profileDashboard.querySelectorAll("[data-order-items-toggle]").forEach((toggle) => {
      const items = document.getElementById(toggle.getAttribute("aria-controls"));
      toggle.addEventListener("click", () => {
        items.hidden = !items.hidden;
        toggle.setAttribute("aria-expanded", String(!items.hidden));
      });
    });

    const addressForm = profileDashboard.querySelector("[data-address-form]");
    if (addressForm) {
      const provinceSelect = addressForm.querySelector("[name='province']");
      const citySelect = addressForm.querySelector("[name='city']");
      const citiesUrl = addressForm.dataset.citiesUrl;

      const replaceCityOptions = (cities, placeholder) => {
        citySelect.replaceChildren(new Option(placeholder, ""));
        cities.forEach((city) => citySelect.add(new Option(city, city)));
      };

      const loadCities = async () => {
        const province = provinceSelect.value;
        citySelect.disabled = true;
        replaceCityOptions([], province ? "در حال دریافت شهرها…" : "ابتدا استان را انتخاب کنید");
        if (!province) return;

        try {
          const response = await fetch(`${citiesUrl}?province=${encodeURIComponent(province)}`, {
            headers: { Accept: "application/json" },
          });
          if (!response.ok) throw new Error("Could not load cities");
          const { cities } = await response.json();
          replaceCityOptions(cities, "شهر را انتخاب کنید");
          citySelect.disabled = false;
        } catch (error) {
          replaceCityOptions([], "دریافت شهرها ناموفق بود؛ دوباره تلاش کنید");
          citySelect.disabled = true;
        }
      };

      provinceSelect?.addEventListener("change", loadCities);
    }

    const addressDeleteDialog = profileDashboard.querySelector("[data-address-delete-dialog]");
    const addressDeleteTitle = addressDeleteDialog?.querySelector("[data-address-delete-title]");
    const addressDeleteConfirm = addressDeleteDialog?.querySelector("[data-address-delete-confirm]");
    const addressDeleteConfirmLabel = addressDeleteDialog?.querySelector("[data-address-delete-confirm-label]");
    const addressDeleteCancelButtons = addressDeleteDialog?.querySelectorAll("[data-address-delete-cancel]") || [];
    let pendingAddressDeleteForm;
    let addressDeleteTrigger;
    let isAddressDeleteSubmitting = false;

    const closeAddressDeleteDialog = () => {
      if (!(addressDeleteDialog instanceof HTMLDialogElement) || !addressDeleteDialog.open || isAddressDeleteSubmitting) return;
      addressDeleteDialog.close("cancel");
    };

    profileDashboard.querySelectorAll("[data-address-delete-form]").forEach((form) => {
      form.addEventListener("submit", (event) => {
        if (isAddressDeleteSubmitting) return;
        event.preventDefault();
        const addressTitle = form.dataset.addressTitle || "انتخاب‌شده";

        if (!(addressDeleteDialog instanceof HTMLDialogElement)) {
          if (window.confirm(`آیا از حذف آدرس «${addressTitle}» مطمئن هستید؟`)) form.submit();
          return;
        }

        pendingAddressDeleteForm = form;
        addressDeleteTrigger = event.submitter || document.activeElement;
        if (addressDeleteTitle) addressDeleteTitle.textContent = `«${addressTitle}»`;
        addressDeleteDialog.showModal();
        document.body.classList.add("address-delete-dialog-open");
        window.requestAnimationFrame(() => addressDeleteDialog.querySelector("[data-address-delete-cancel]")?.focus({ preventScroll: true }));
      });
    });

    addressDeleteCancelButtons.forEach((button) => button.addEventListener("click", closeAddressDeleteDialog));
    addressDeleteConfirm?.addEventListener("click", () => {
      if (!pendingAddressDeleteForm || isAddressDeleteSubmitting) return;
      isAddressDeleteSubmitting = true;
      addressDeleteConfirm.disabled = true;
      addressDeleteConfirm.setAttribute("aria-busy", "true");
      if (addressDeleteConfirmLabel) addressDeleteConfirmLabel.textContent = "در حال حذف…";
      pendingAddressDeleteForm.submit();
    });
    addressDeleteDialog?.addEventListener("click", (event) => {
      if (event.target === addressDeleteDialog) closeAddressDeleteDialog();
    });
    addressDeleteDialog?.addEventListener("cancel", (event) => {
      event.preventDefault();
      closeAddressDeleteDialog();
    });
    addressDeleteDialog?.addEventListener("close", () => {
      document.body.classList.remove("address-delete-dialog-open");
      pendingAddressDeleteForm = undefined;
      if (!isAddressDeleteSubmitting && addressDeleteTrigger instanceof HTMLElement) addressDeleteTrigger.focus({ preventScroll: true });
      addressDeleteTrigger = undefined;
    });

    if (window.jalaliDatepicker && profileDashboard.querySelector("[data-birth-date-picker]")) {
      window.jalaliDatepicker.startWatch({
        selector: "[data-birth-date-picker]",
        maxDate: "today",
        targetValueInput: "attr",
        targetValueType: "attr",
        persianDigits: true,
        position: "right",
        showTodayBtn: false,
        showEmptyBtn: false,
        showCloseBtn: true,
        autoReadOnlyInput: true,
      });
    }

    const tabs = [...profileDashboard.querySelectorAll("[data-profile-tab]")];
    const panels = [...profileDashboard.querySelectorAll("[data-profile-panel]")];
    const validTabs = new Set(tabs.map((tab) => tab.dataset.profileTab));

    const activateProfileTab = (name, { focus = false, updateHash = true } = {}) => {
      const activeName = validTabs.has(name) ? name : "info";
      tabs.forEach((tab) => {
        const isActive = tab.dataset.profileTab === activeName;
        tab.classList.toggle("is-active", isActive);
        tab.setAttribute("aria-selected", String(isActive));
        tab.tabIndex = isActive ? 0 : -1;
        if (isActive && focus) tab.focus({ preventScroll: true });
      });
      panels.forEach((panel) => panel.classList.toggle("hidden", panel.dataset.profilePanel !== activeName));
      if (updateHash) window.history.replaceState({}, "", `#${activeName}`);
    };

    tabs.forEach((tab, index) => {
      tab.addEventListener("click", () => activateProfileTab(tab.dataset.profileTab));
      tab.addEventListener("keydown", (event) => {
        if (!["ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown", "Home", "End"].includes(event.key)) return;
        event.preventDefault();
        let nextIndex = index;
        if (event.key === "Home") nextIndex = 0;
        else if (event.key === "End") nextIndex = tabs.length - 1;
        else if (event.key === "ArrowLeft" || event.key === "ArrowDown") nextIndex = (index + 1) % tabs.length;
        else nextIndex = (index - 1 + tabs.length) % tabs.length;
        activateProfileTab(tabs[nextIndex].dataset.profileTab, { focus: true });
      });
    });

    const requestedTab = window.location.hash.slice(1);
    activateProfileTab(validTabs.has(requestedTab) ? requestedTab : "info", { updateHash: false });
    window.addEventListener("hashchange", () => activateProfileTab(window.location.hash.slice(1), { updateHash: false }));
  }

});

window.showToast = (title, icon = "success") => Swal.fire({ toast: true, position: "bottom-start", icon, title, showConfirmButton: false, timer: 3500, timerProgressBar: true, showCloseButton: true });

