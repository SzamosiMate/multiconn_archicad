/* Local reference filters. The catalogue renders at most 50 results at once. */
(() => {
  "use strict";
  const normalize = (text) => text
    .replace(/([a-z0-9])([A-Z])/g, "$1 $2")
    .replace(/[_\-.]+/g, " ")
    .toLowerCase();
  const matches = (text, query) => normalize(query).trim().split(/\s+/)
    .every((word) => text.includes(word));

  function pageFilter(control) {
    const article = control.closest("article");
    const category = control.dataset.referenceFilter;
    const selector = category === "types" ? ".doc-class" : ".doc-function";
    const commands = Array.from(article.querySelectorAll(selector)).map((node) => ({
      node,
      id: node.querySelector(".doc-heading[id]")?.id,
      text: (() => {
        const name = node.querySelector(".doc-heading[id]")?.id.split(".").pop() || "";
        return normalize(name) + " " + name.toLowerCase();
      })(),
    }));
    if (!commands.length) return;
    const input = control.querySelector("input");
    const status = control.querySelector("[data-filter-status]");
    const empty = article.querySelector("[data-command-empty], [data-filter-empty]");
    const toc = Array.from(document.querySelectorAll(".md-nav--secondary a[href]"));
    const groups = category === "types" ? Array.from(article.querySelectorAll("h2")).map((heading) => {
      const nodes = [];
      for (let node = heading.nextElementSibling; node && node.tagName !== "H2"; node = node.nextElementSibling) nodes.push(node);
      return { heading, nodes, commands: commands.filter((command) => nodes.some((node) => node === command.node || node.contains(command.node))) };
    }).filter((group) => group.commands.length) : [];
    function render() {
      let count = 0;
      for (const command of commands) {
        const visible = matches(command.text, input.value);
        command.node.hidden = !visible;
        if (visible) count += 1;
        for (const link of toc) {
          if (new URL(link.href).hash === `#${command.id}`) {
            link.closest("li").hidden = !visible;
          }
        }
      }
      for (const group of groups) {
        const visible = group.commands.some((command) => !command.node.hidden);
        group.heading.hidden = !visible;
        for (const node of group.nodes) {
          if (!node.matches(selector)) node.hidden = !visible;
        }
        for (const link of toc) {
          if (new URL(link.href).hash === `#${group.heading.id}`) link.closest("li").hidden = !visible;
        }
      }
      status.textContent = `${count} of ${commands.length} ${category}`;
      empty.hidden = count !== 0;
    }
    input.addEventListener("input", render);
    control.querySelector("[data-clear]").addEventListener("click", () => {
      input.value = "";
      render();
      input.focus();
    });
    window.addEventListener("hashchange", () => {
      const target = document.getElementById(decodeURIComponent(location.hash.slice(1)));
      if (target?.closest(`${selector}[hidden]`)) {
        input.value = "";
        render();
        target.scrollIntoView();
      }
    });
    control.hidden = false;
    render();
  }

  async function commandCatalogue(control) {
    const input = control.querySelector("input");
    const namespace = control.querySelector("#command-namespace");
    const group = control.querySelector("#command-group");
    const results = control.querySelector("[data-catalogue-results]");
    const status = control.querySelector("[data-catalogue-status]");
    const previous = control.querySelector("[data-previous]");
    const next = control.querySelector("[data-next]");
    const initial = new URL(location.href).searchParams;
    input.value = initial.get("filter") || "";
    namespace.value = initial.get("namespace") || "";
    if (namespace.selectedIndex < 0) namespace.selectedIndex = 0;
    const indexUrl = new URL(control.dataset.indexUrl, location.href);
    const siteRoot = new URL("../", indexUrl);
    let entries = [];
    let page = 0;
    const pageSize = 50;
    control.hidden = false;
    previous.disabled = next.disabled = true;

    function updateGroups(preferred = group.value) {
      const all = document.createElement("option");
      all.value = "";
      all.textContent = "All command groups";
      group.replaceChildren(all);
      const available = entries.filter((entry) => !namespace.value || entry.namespace === namespace.value);
      for (const name of Array.from(new Set(available.map((entry) => entry.group))).sort()) {
        const option = document.createElement("option");
        option.value = option.textContent = name;
        group.append(option);
      }
      group.value = preferred;
      if (group.selectedIndex < 0) group.selectedIndex = 0;
    }

    function render() {
      const filtered = entries.filter((entry) =>
        (!namespace.value || entry.namespace === namespace.value) &&
        (!group.value || entry.group === group.value) && matches(entry.search, input.value));
      const nameQuery = normalize(input.value).replace(/\s+/g, "");
      if (nameQuery) {
        const rank = (entry) => {
          const name = entry.name.toLowerCase();
          if (name === nameQuery) return 0;
          if (name.startsWith(nameQuery)) return 1;
          return name.includes(nameQuery) ? 2 : 3;
        };
        filtered.sort((left, right) => rank(left) - rank(right));
      }
      const start = page * pageSize;
      results.replaceChildren();
      for (const entry of filtered.slice(start, start + pageSize)) {
        const item = document.createElement("li");
        const link = document.createElement("a");
        link.href = new URL(entry.url, siteRoot).href;
        link.textContent = entry.call;
        const meta = document.createElement("span");
        meta.className = "reference-result-meta";
        meta.textContent = `${entry.namespace} · ${entry.group} · ${entry.destination}`;
        item.append(link, meta);
        if (entry.summary) {
          const description = document.createElement("p");
          description.textContent = entry.summary;
          item.append(description);
        }
        results.append(item);
      }
      status.textContent = filtered.length
        ? `${filtered.length.toLocaleString()} of ${entries.length.toLocaleString()} commands · showing ${start + 1}–${Math.min(start + pageSize, filtered.length)}`
        : "No commands match. Try another name or clear the filters.";
      previous.disabled = page === 0;
      next.disabled = start + pageSize >= filtered.length;
      const url = new URL(location.href);
      for (const [name, value] of [["filter", input.value], ["namespace", namespace.value], ["group", group.value]]) {
        if (value) url.searchParams.set(name, value);
        else url.searchParams.delete(name);
      }
      history.replaceState(history.state, "", url);
    }
    function resetPage() { page = 0; render(); }
    try {
      const response = await fetch(indexUrl);
      if (!response.ok) throw new Error("Catalogue request failed");
      entries = (await response.json()).map((entry) => ({
        ...entry,
        search: normalize(entry.name) + " " + entry.name.toLowerCase(),
      }));
      updateGroups(initial.get("group") || "");
      input.addEventListener("input", resetPage);
      namespace.addEventListener("change", () => { updateGroups(); resetPage(); });
      group.addEventListener("change", resetPage);
      control.querySelector("[data-clear]").addEventListener("click", () => {
        input.value = namespace.value = group.value = "";
        updateGroups();
        resetPage();
        input.focus();
      });
      previous.addEventListener("click", () => { if (page > 0) { page -= 1; render(); } });
      next.addEventListener("click", () => { if (!next.disabled) { page += 1; render(); } });
      render();
    } catch (error) {
      status.textContent = "Could not load the command catalogue. Reload the page to retry; the reference pages are still available.";
    }
  }

  function initialize() {
    for (const control of document.querySelectorAll("[data-reference-filter], [data-command-catalogue]")) {
      if (control.dataset.initialized) continue;
      control.dataset.initialized = "true";
      if (control.hasAttribute("data-reference-filter")) pageFilter(control);
      else commandCatalogue(control);
    }
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", initialize);
  else initialize();
  if (typeof document$ !== "undefined") document$.subscribe(initialize);
})();
