"use strict";

(() => {
  const APP_BASE = new URL("./", document.baseURI);
  const byId = (id) => document.getElementById(id);
  const urlFor = (path) => new URL(path, APP_BASE);
  const routeHref = (route, anchor = "") => {
    const base = route === "/" ? "#/" : `#/${route}`;
    return anchor ? `${base}?seccion=${encodeURIComponent(anchor)}` : base;
  };

  const elements = {
    body: document.body,
    menuButton: byId("menu-button"),
    sidebar: byId("sidebar"),
    backdrop: byId("drawer-backdrop"),
    moduleNavigation: byId("module-navigation"),
    documentCount: byId("document-count"),
    manualVersion: byId("manual-version"),
    productNavigation: byId("product-navigation"),
    productVersion: byId("product-version"),
    productFaq: byId("product-faq"),
    coverageLink: byId("coverage-link"),
    breadcrumbs: byId("breadcrumbs"),
    documentCard: byId("document-card"),
    documentContent: byId("document-content"),
    pageNavigation: byId("page-navigation"),
    toc: byId("page-toc-list"),
    mobileToc: byId("mobile-page-toc"),
    mobileTocList: byId("mobile-toc-list"),
    progress: byId("reading-progress-bar"),
    backToTop: byId("back-to-top"),
    connectionChip: byId("connection-chip"),
    connectionLabel: byId("connection-label"),
    textSizeButton: byId("text-size-button"),
    searchTrigger: byId("search-trigger"),
    searchDialog: byId("search-dialog"),
    searchClose: byId("search-close"),
    searchInput: byId("search-input"),
    searchModuleFilter: byId("search-module-filter"),
    searchProductFilter: byId("search-product-filter"),
    searchResults: byId("search-results"),
    searchHint: byId("search-hint"),
    installButton: byId("install-button"),
    sidebarInstallButton: byId("sidebar-install-button"),
    installDialog: byId("install-dialog"),
    installClose: byId("install-close"),
    installInstructions: byId("install-instructions"),
    updatePanel: byId("update-panel"),
    updateButton: byId("update-button"),
    toast: byId("toast"),
  };

  const ACCENTS = {
    blue: ["#d6ebff", "#1565c0"],
    indigo: ["#e0e7ff", "#4f46e5"],
    sky: ["#e0f2fe", "#0369a1"],
    cyan: ["#cffafe", "#0e7490"],
    violet: ["#ede9fe", "#6d28d9"],
    teal: ["#ccfbf1", "#0f766e"],
    mint: ["#d1fae5", "#047857"],
    orange: ["#ffedd5", "#c2410c"],
    green: ["#dcfce7", "#15803d"],
    purple: ["#f3e8ff", "#7e22ce"],
    gold: ["#fef3c7", "#a16207"],
    coral: ["#ffe4e6", "#be123c"],
  };

  const state = {
    catalog: null,
    searchIndex: null,
    currentRoute: "/",
    currentPage: null,
    currentModule: null,
    searchSelection: -1,
    installPrompt: null,
    waitingWorker: null,
    toastTimer: null,
    headingObserver: null,
    routeRequest: 0,
    activeProduct: "pms",
  };

  const normalize = (value) => value
    .toLocaleLowerCase("es-MX")
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/\s+/g, " ")
    .trim();

  const create = (tag, className = "", text = "") => {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text) node.textContent = text;
    return node;
  };

  const showToast = (message, timeout = 3200) => {
    clearTimeout(state.toastTimer);
    elements.toast.textContent = message;
    elements.toast.classList.add("visible");
    state.toastTimer = setTimeout(() => elements.toast.classList.remove("visible"), timeout);
  };

  const parseLocation = () => {
    const raw = window.location.hash.startsWith("#") ? window.location.hash.slice(1) : "";
    const [rawPath, rawQuery = ""] = (raw || "/").split("?", 2);
    const path = decodeURIComponent(rawPath).replace(/^\/+|\/+$/g, "");
    const route = path || "/";
    const params = new URLSearchParams(rawQuery);
    return { route, section: params.get("seccion") || "" };
  };

  const setDrawer = (open) => {
    elements.body.classList.toggle("drawer-open", open);
    elements.menuButton.setAttribute("aria-expanded", String(open));
  };

  const closeDialogs = () => {
    if (elements.searchDialog.open) elements.searchDialog.close();
    if (elements.installDialog.open) elements.installDialog.close();
    elements.body.classList.remove("dialog-open");
  };

  const setInstallButtonsVisible = (visible) => {
    elements.installButton.hidden = !visible;
    elements.sidebarInstallButton.hidden = !visible;
  };

  const renderSidebar = () => {
    const fragment = document.createDocumentFragment();
    const modules = state.catalog.modules.filter((module) => module.product === state.activeProduct || module.product === "shared");
    for (const module of modules) {
      const group = create("div", "module-group");
      group.dataset.module = module.id;

      const link = create("a", "module-link");
      link.href = routeHref(module.route);
      link.dataset.title = module.title;
      link.setAttribute("aria-label", `${module.number} · ${module.title}`);
      const [background, foreground] = ACCENTS[module.accent] || ACCENTS.blue;
      link.style.setProperty("--module-bg", background);
      link.style.setProperty("--module-fg", foreground);

      const number = create("span", "module-number", module.number);
      number.setAttribute("aria-hidden", "true");
      const title = create("span", "module-title", module.title);
      const chevron = create("span", "module-chevron", "⌄");
      chevron.setAttribute("aria-hidden", "true");
      link.append(number, title, chevron);

      const pages = create("div", "module-pages");
      pages.id = `module-pages-${module.id}`;
      for (const page of module.pages) {
        const pageLink = create("a", "", page.title);
        pageLink.href = routeHref(page.route);
        pageLink.dataset.route = page.route;
        pages.append(pageLink);
      }
      group.append(link, pages);
      fragment.append(group);
    }
    elements.moduleNavigation.replaceChildren(fragment);
    const count = Object.values(state.catalog.pages).filter((page) => page.product === state.activeProduct || page.product === "shared").length;
    const product = state.catalog.products[state.activeProduct];
    elements.documentCount.textContent = `${count} documentos`;
    elements.manualVersion.textContent = `Edición del manual: ${state.catalog.version}`;
    elements.productVersion.textContent = `${product.name} · versión cubierta ${product.coveredVersion}`;
    elements.productFaq.href = state.activeProduct === "pos" ? "#/15-restaurante/09-problemas-frecuentes" : "#/17-referencia/preguntas-frecuentes";
    elements.coverageLink.href = state.activeProduct === "pos" ? "#/15-restaurante/matriz-cobertura" : "#/17-referencia/matriz-cobertura-global";
    for (const link of elements.productNavigation.querySelectorAll("a")) {
      const active = link.dataset.product === state.activeProduct;
      if (active) link.setAttribute("aria-current", "page");
      else link.removeAttribute("aria-current");
    }

    elements.searchModuleFilter.replaceChildren(new Option("Todos los módulos", ""));
    for (const module of modules) {
      elements.searchModuleFilter.add(new Option(`${module.number} · ${module.title}`, module.id));
    }
  };

  const updateSidebarSelection = () => {
    document.querySelectorAll(".module-group").forEach((group) => {
      const selected = group.dataset.module === state.currentPage?.module;
      group.classList.toggle("expanded", selected);
      const moduleLink = group.querySelector(".module-link");
      moduleLink.classList.toggle("active", selected);
      moduleLink.setAttribute("aria-current", selected && state.currentRoute === state.currentPage?.module ? "page" : "false");
      group.querySelectorAll(".module-pages a").forEach((link) => {
        const active = link.dataset.route === state.currentRoute;
        link.classList.toggle("active", active);
        if (active) link.setAttribute("aria-current", "page");
        else link.removeAttribute("aria-current");
      });
      if (selected) requestAnimationFrame(() => moduleLink.scrollIntoView({ block: "nearest" }));
    });
  };

  const renderBreadcrumbs = () => {
    const nodes = [];
    const home = create("a", "", "Inicio");
    home.href = "#/";
    nodes.push(home);
    if (state.currentPage.module) {
      nodes.push(create("span", "breadcrumb-separator", "›"));
      const module = state.catalog.modules.find((item) => item.id === state.currentPage.module);
      const moduleNode = create("a", "", module?.title || state.currentPage.moduleTitle);
      moduleNode.href = routeHref(module?.route || state.currentPage.module);
      nodes.push(moduleNode);
      if (state.currentRoute !== module?.route) {
        nodes.push(create("span", "breadcrumb-separator", "›"));
        const current = create("span", "", state.currentPage.title);
        current.setAttribute("aria-current", "page");
        nodes.push(current);
      }
    }
    elements.breadcrumbs.replaceChildren(...nodes);
  };

  const renderToc = () => {
    const build = () => {
      const fragment = document.createDocumentFragment();
      for (const heading of state.currentPage.headings) {
        const item = create("li");
        const link = create("a", `level-${heading.level}`, heading.title);
        link.href = routeHref(state.currentRoute, heading.anchor);
        link.dataset.anchor = heading.anchor;
        item.append(link);
        fragment.append(item);
      }
      return fragment;
    };
    elements.toc.replaceChildren(build());
    elements.mobileTocList.replaceChildren(build());
    elements.mobileToc.hidden = state.currentPage.headings.length === 0;
    if (state.currentPage.headings.length === 0) return;

    if (state.headingObserver) state.headingObserver.disconnect();
    const headingNodes = state.currentPage.headings
      .map((heading) => document.getElementById(heading.anchor))
      .filter(Boolean);
    state.headingObserver = new IntersectionObserver((entries) => {
      const visible = entries
        .filter((entry) => entry.isIntersecting)
        .sort((a, b) => a.boundingClientRect.top - b.boundingClientRect.top);
      if (!visible.length) return;
      const anchor = visible[0].target.id;
      document.querySelectorAll(".page-toc a").forEach((link) => {
        link.classList.toggle("active", link.dataset.anchor === anchor);
      });
    }, { rootMargin: "-80px 0px -70% 0px", threshold: [0, 1] });
    headingNodes.forEach((heading) => state.headingObserver.observe(heading));
  };

  const renderPageNavigation = () => {
    const routes = Object.keys(state.catalog.pages).filter((route) => {
      const page = state.catalog.pages[route];
      return page.product === state.activeProduct || page.product === "shared";
    });
    const currentIndex = routes.indexOf(state.currentRoute);
    const links = [];
    const makeLink = (route, direction) => {
      if (!route) return null;
      const page = state.catalog.pages[route];
      if (!page) return null;
      const link = create("a", `page-nav-link ${direction}`);
      link.href = routeHref(route);
      const label = create("span", "page-nav-label", direction === "prev" ? "← Anterior" : "Siguiente →");
      const title = create("span", "page-nav-title", page.title);
      link.append(label, title);
      return link;
    };
    const previous = makeLink(routes[currentIndex - 1], "prev");
    const next = makeLink(routes[currentIndex + 1], "next");
    if (previous) links.push(previous);
    else links.push(create("span"));
    if (next) links.push(next);
    elements.pageNavigation.replaceChildren(...links);
  };

  const showPageError = (message) => {
    const wrapper = create("div", "error-state");
    wrapper.innerHTML = `<span class="dialog-eyebrow">No disponible</span><h1>No pudimos abrir el documento</h1>`;
    wrapper.append(create("p", "", message));
    const link = create("a", "button button-primary", "Volver al inicio");
    link.href = "#/";
    wrapper.append(link);
    elements.documentContent.replaceChildren(wrapper);
    elements.documentCard.classList.add("loaded");
    elements.documentCard.setAttribute("aria-busy", "false");
  };

  const scrollToSection = (section) => {
    if (!section) {
      window.scrollTo({ top: 0, behavior: "instant" });
      return;
    }
    requestAnimationFrame(() => {
      const target = document.getElementById(section);
      if (target) target.scrollIntoView({ block: "start", behavior: "instant" });
    });
  };

  const renderRoute = async () => {
    if (!state.catalog) return;
    const { route, section } = parseLocation();
    const page = state.catalog.pages[route];
    if (!page) {
      if (route !== "/") {
        history.replaceState(null, "", "#/");
        return renderRoute();
      }
      showPageError("La ruta solicitada no existe en esta versión del manual.");
      return;
    }

    const requestId = ++state.routeRequest;
    state.currentRoute = route;
    state.currentPage = page;
    state.currentModule = page.module;
    if (page.product !== "shared") state.activeProduct = page.product;
    renderSidebar();
    elements.searchProductFilter.value = state.activeProduct;
    elements.documentCard.classList.remove("loaded");
    elements.documentCard.setAttribute("aria-busy", "true");
    elements.documentContent.replaceChildren();
    setDrawer(false);
    closeDialogs();

    try {
      const response = await fetch(urlFor(page.content));
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      const markup = await response.text();
      if (requestId !== state.routeRequest) return;
      elements.documentContent.innerHTML = markup;
      elements.documentCard.classList.add("loaded");
      elements.documentCard.setAttribute("aria-busy", "false");
      document.title = `${page.title} · ${state.catalog.products[state.activeProduct].name}`;
      renderBreadcrumbs();
      renderToc();
      renderPageNavigation();
      updateSidebarSelection();
      scrollToSection(section);
      localStorage.setItem("she-manual-last-route", routeHref(route, section));
    } catch (error) {
      console.error("No se pudo cargar el documento", error);
      showPageError(navigator.onLine
        ? "Actualice la página. Si el problema continúa, verifique que la carpeta content se haya publicado completa."
        : "El documento todavía no está disponible sin conexión. Recupere la conexión y abra el manual una vez.");
    }
  };

  const openSearch = async () => {
    setDrawer(false);
    if (elements.searchDialog.open) {
      elements.searchInput.focus();
      return;
    }
    if (!state.searchIndex) {
      try {
        const response = await fetch(urlFor("content/search-index.json"));
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        state.searchIndex = await response.json();
      } catch (error) {
        elements.searchHint.textContent = "No fue posible cargar el índice de búsqueda.";
      }
    }
    elements.searchDialog.showModal();
    elements.body.classList.add("dialog-open");
    requestAnimationFrame(() => {
      elements.searchInput.focus();
      elements.searchInput.select();
      runSearch();
    });
  };

  const scoreEntry = (entry, normalizedQuery, tokens) => {
    const title = normalize(entry.title);
    const heading = normalize(entry.heading || "");
    if (!tokens.every((token) => entry.text.includes(token) || title.includes(token) || heading.includes(token))) return -1;
    let score = 0;
    if (title === normalizedQuery) score += 80;
    else if (title.includes(normalizedQuery)) score += 36;
    if (heading === normalizedQuery) score += 50;
    else if (heading.includes(normalizedQuery)) score += 24;
    for (const token of tokens) {
      if (title.includes(token)) score += 12;
      if (heading.includes(token)) score += 8;
      const matches = entry.text.split(token).length - 1;
      score += Math.min(matches, 8);
    }
    if (!entry.heading) score += 3;
    return score;
  };

  const appendHighlighted = (element, text, query) => {
    const rawQuery = query.trim();
    if (!rawQuery) {
      element.textContent = text;
      return;
    }
    const index = normalize(text).indexOf(normalize(rawQuery));
    if (index < 0 || normalize(text.slice(0, index)) !== normalize(text).slice(0, index)) {
      element.textContent = text;
      return;
    }
    element.append(document.createTextNode(text.slice(0, index)));
    const mark = create("mark", "", text.slice(index, index + rawQuery.length));
    element.append(mark, document.createTextNode(text.slice(index + rawQuery.length)));
  };

  const runSearch = () => {
    const query = elements.searchInput.value.trim();
    const normalizedQuery = normalize(query);
    const moduleFilter = elements.searchModuleFilter.value;
    const productFilter = elements.searchProductFilter.value;
    state.searchSelection = -1;
    if (!state.searchIndex || normalizedQuery.length < 2) {
      elements.searchResults.replaceChildren();
      elements.searchHint.textContent = "Escriba al menos dos caracteres. La búsqueda funciona sin conexión.";
      return;
    }
    const tokens = normalizedQuery.split(" ").filter(Boolean);
    const results = state.searchIndex
      .filter((entry) => !productFilter || entry.product === productFilter || entry.product === "shared")
      .filter((entry) => !moduleFilter || entry.module === moduleFilter)
      .map((entry) => ({ entry, score: scoreEntry(entry, normalizedQuery, tokens) }))
      .filter((item) => item.score >= 0)
      .sort((a, b) => b.score - a.score || a.entry.title.localeCompare(b.entry.title, "es"))
      .slice(0, 40);

    elements.searchHint.textContent = `${results.length}${results.length === 40 ? "+" : ""} resultado${results.length === 1 ? "" : "s"}`;
    if (!results.length) {
      const empty = create("div", "search-empty", "No encontramos coincidencias. Pruebe con menos palabras o seleccione otro módulo.");
      elements.searchResults.replaceChildren(empty);
      return;
    }

    const fragment = document.createDocumentFragment();
    for (const { entry } of results) {
      const link = create("a", "search-result");
      link.href = routeHref(entry.route, entry.anchor);
      link.setAttribute("role", "option");
      link.setAttribute("aria-selected", "false");
      const productName = state.catalog.products[entry.product]?.name || "Guía compartida";
      const meta = create("span", "search-result-meta", `${productName} · ${entry.moduleTitle}`);
      const title = create("span", "search-result-title");
      appendHighlighted(title, entry.title, query);
      link.append(meta, title);
      if (entry.heading) {
        const heading = create("span", "search-result-heading");
        appendHighlighted(heading, entry.heading, query);
        link.append(heading);
      }
      const excerpt = create("span", "search-result-excerpt");
      appendHighlighted(excerpt, entry.excerpt || "Abrir este resultado", query);
      link.append(excerpt);
      fragment.append(link);
    }
    elements.searchResults.replaceChildren(fragment);
  };

  const moveSearchSelection = (direction) => {
    const results = [...elements.searchResults.querySelectorAll(".search-result")];
    if (!results.length) return;
    if (state.searchSelection >= 0) results[state.searchSelection]?.setAttribute("aria-selected", "false");
    state.searchSelection = (state.searchSelection + direction + results.length) % results.length;
    const selected = results[state.searchSelection];
    selected.setAttribute("aria-selected", "true");
    selected.scrollIntoView({ block: "nearest" });
  };

  const updateConnection = () => {
    const online = navigator.onLine;
    elements.connectionChip.classList.toggle("offline", !online);
    elements.connectionLabel.textContent = online ? "En línea" : "Sin conexión";
  };

  const updateReadingProgress = () => {
    const article = elements.documentCard;
    const start = article.offsetTop;
    const length = Math.max(1, article.offsetHeight - window.innerHeight * .45);
    const progress = Math.max(0, Math.min(1, (window.scrollY - start + 90) / length));
    elements.progress.style.width = `${progress * 100}%`;
    elements.backToTop.classList.toggle("visible", window.scrollY > 560);
  };

  const applyTextScale = () => {
    const scales = [0.94, 1, 1.08, 1.16];
    const stored = Number(localStorage.getItem("she-manual-text-scale"));
    const scale = scales.includes(stored) ? stored : 1;
    document.documentElement.style.setProperty("--reading-scale", scale);
    elements.textSizeButton.title = `Tamaño del texto: ${Math.round(scale * 100)}%`;
    return { scales, scale };
  };

  const cycleTextScale = () => {
    const { scales, scale } = applyTextScale();
    const next = scales[(scales.indexOf(scale) + 1) % scales.length];
    localStorage.setItem("she-manual-text-scale", String(next));
    applyTextScale();
    showToast(`Tamaño del texto: ${Math.round(next * 100)}%`);
  };

  const isStandalone = () => window.matchMedia("(display-mode: standalone)").matches || window.navigator.standalone === true;
  const isIOS = () => /iphone|ipad|ipod/i.test(navigator.userAgent);

  const showInstallHelp = () => {
    elements.installInstructions.replaceChildren();
    const text = create("p", "", isIOS()
      ? "En Safari puede agregar este manual a la pantalla de inicio:"
      : "Si el navegador no muestra la instalación automática, use su menú para instalar o crear un acceso directo:");
    const list = create("ol");
    const steps = isIOS()
      ? ["Pulse Compartir.", "Seleccione Agregar a pantalla de inicio.", "Confirme con Agregar."]
      : ["Abra el menú del navegador.", "Busque Instalar aplicación o Crear acceso directo.", "Confirme la instalación."];
    steps.forEach((step) => list.append(create("li", "", step)));
    const note = create("p", "", "La instalación y el modo sin conexión requieren HTTPS. El manual web funciona normalmente aunque el navegador no ofrezca instalación.");
    elements.installInstructions.append(text, list, note);
    elements.installDialog.showModal();
    elements.body.classList.add("dialog-open");
  };

  const handleInstall = async () => {
    if (!state.installPrompt) {
      showInstallHelp();
      return;
    }
    state.installPrompt.prompt();
    const result = await state.installPrompt.userChoice;
    if (result.outcome === "accepted") showToast("El manual se está instalando.");
    state.installPrompt = null;
    setInstallButtonsVisible(false);
  };

  const showUpdate = (worker) => {
    state.waitingWorker = worker;
    elements.updatePanel.hidden = false;
  };

  const registerServiceWorker = async () => {
    if (!("serviceWorker" in navigator) || location.protocol === "file:") return;
    try {
      const registration = await navigator.serviceWorker.register(urlFor("sw.js"), {
        scope: APP_BASE.href,
        updateViaCache: "none",
      });
      if (registration.waiting) showUpdate(registration.waiting);
      registration.addEventListener("updatefound", () => {
        const worker = registration.installing;
        if (!worker) return;
        worker.addEventListener("statechange", () => {
          if (worker.state === "installed" && navigator.serviceWorker.controller) showUpdate(worker);
          if (worker.state === "installed" && !navigator.serviceWorker.controller) {
            showToast("El manual quedó disponible sin conexión.", 4200);
          }
        });
      });
      registration.update().catch(() => undefined);
      let refreshing = false;
      navigator.serviceWorker.addEventListener("controllerchange", () => {
        if (refreshing) return;
        refreshing = true;
        location.reload();
      });
    } catch (error) {
      console.warn("El modo sin conexión no pudo activarse", error);
    }
  };

  const bindEvents = () => {
    window.addEventListener("hashchange", renderRoute);
    window.addEventListener("online", updateConnection);
    window.addEventListener("offline", updateConnection);
    window.addEventListener("scroll", updateReadingProgress, { passive: true });

    elements.menuButton.addEventListener("click", () => setDrawer(!elements.body.classList.contains("drawer-open")));
    elements.backdrop.addEventListener("click", () => setDrawer(false));
    elements.moduleNavigation.addEventListener("click", (event) => {
      if (event.target.closest("a")) setDrawer(false);
    });

    elements.searchTrigger.addEventListener("click", openSearch);
    elements.searchClose.addEventListener("click", closeDialogs);
    elements.searchDialog.addEventListener("close", () => elements.body.classList.remove("dialog-open"));
    elements.searchDialog.addEventListener("click", (event) => {
      if (event.target === elements.searchDialog) closeDialogs();
    });
    elements.searchInput.addEventListener("input", runSearch);
    elements.searchModuleFilter.addEventListener("change", runSearch);
    elements.searchProductFilter.addEventListener("change", () => {
      const product = elements.searchProductFilter.value;
      elements.searchModuleFilter.replaceChildren(new Option("Todos los módulos", ""));
      for (const module of state.catalog.modules.filter((item) => !product || item.product === product || item.product === "shared")) {
        elements.searchModuleFilter.add(new Option(`${module.number} · ${module.title}`, module.id));
      }
      runSearch();
    });
    elements.searchResults.addEventListener("click", (event) => {
      if (event.target.closest("a")) closeDialogs();
    });
    elements.searchInput.addEventListener("keydown", (event) => {
      if (event.key === "ArrowDown") { event.preventDefault(); moveSearchSelection(1); }
      if (event.key === "ArrowUp") { event.preventDefault(); moveSearchSelection(-1); }
      if (event.key === "Enter" && state.searchSelection >= 0) {
        event.preventDefault();
        elements.searchResults.querySelectorAll(".search-result")[state.searchSelection]?.click();
      }
    });

    document.addEventListener("keydown", (event) => {
      const target = event.target;
      const typing = target instanceof HTMLInputElement || target instanceof HTMLTextAreaElement || target instanceof HTMLSelectElement || target?.isContentEditable;
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "k") {
        event.preventDefault();
        openSearch();
      } else if (event.key === "/" && !typing && !elements.searchDialog.open) {
        event.preventDefault();
        openSearch();
      } else if (event.key === "Escape") {
        setDrawer(false);
      }
    });

    elements.textSizeButton.addEventListener("click", cycleTextScale);
    elements.backToTop.addEventListener("click", () => window.scrollTo({ top: 0, behavior: "smooth" }));
    elements.mobileToc.querySelector("button").addEventListener("click", (event) => {
      const open = event.currentTarget.getAttribute("aria-expanded") === "true";
      event.currentTarget.setAttribute("aria-expanded", String(!open));
      elements.mobileTocList.hidden = open;
    });

    window.addEventListener("beforeinstallprompt", (event) => {
      event.preventDefault();
      state.installPrompt = event;
      if (!isStandalone()) setInstallButtonsVisible(true);
    });
    window.addEventListener("appinstalled", () => {
      setInstallButtonsVisible(false);
      showToast("Manual instalado correctamente.");
    });
    elements.installButton.addEventListener("click", handleInstall);
    elements.sidebarInstallButton.addEventListener("click", handleInstall);
    elements.installClose.addEventListener("click", closeDialogs);
    elements.installDialog.addEventListener("close", () => elements.body.classList.remove("dialog-open"));

    elements.updateButton.addEventListener("click", () => {
      if (!state.waitingWorker) return;
      elements.updateButton.disabled = true;
      elements.updateButton.querySelector(".update-button-label").textContent = "Actualizando…";
      state.waitingWorker?.postMessage({ type: "SKIP_WAITING" });
    });
  };

  const init = async () => {
    bindEvents();
    updateConnection();
    applyTextScale();
    if (isIOS() && !isStandalone()) setInstallButtonsVisible(true);

    try {
      const response = await fetch(urlFor("content/catalog.json"));
      if (!response.ok) throw new Error(`HTTP ${response.status}`);
      state.catalog = await response.json();
      renderSidebar();
      if (!window.location.hash) history.replaceState(null, "", "#/");
      await renderRoute();
    } catch (error) {
      console.error("No se pudo iniciar el manual", error);
      showPageError("No se encontró el catálogo del manual. Publique completa la carpeta content y vuelva a intentar.");
    }
    registerServiceWorker();
  };

  init();
})();
