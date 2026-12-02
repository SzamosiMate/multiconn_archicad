# Command catalogue

Find a Unified API command by name, across all Official and Tapir command groups.
Use the namespace and group filters to narrow the results.

Entries labelled **Reference** open a command's documentation. Other entries
are labelled **Source** and open its Python implementation at this site's commit.
The catalogue is assembled automatically when the site is built.

<section class="reference-controls" data-command-catalogue data-index-url="../../assets/command-catalogue.json" hidden>
  <label for="catalogue-query">Find commands by name</label>
  <div class="reference-query-row">
    <input id="catalogue-query" type="search" placeholder="For example: get_elements or selected" autocomplete="off" />
    <button type="button" data-clear>Clear filters</button>
  </div>
  <div class="reference-select-row">
    <div><label for="command-namespace">Namespace</label>
      <select id="command-namespace"><option value="">All namespaces</option><option>Official</option><option>Tapir</option></select>
    </div>
    <div><label for="command-group">Group</label>
      <select id="command-group"><option value="">All command groups</option></select>
    </div>
  </div>
  <p data-catalogue-status role="status" aria-live="polite">Loading commands…</p>
  <ul class="reference-results" data-catalogue-results></ul>
  <div class="reference-pagination" aria-label="Command catalogue pages">
    <button type="button" data-previous>Previous</button>
    <button type="button" data-next>Next</button>
  </div>
</section>

<noscript>
The interactive catalogue needs JavaScript. You can still browse the
<a href="official/element-listing/">Element listing commands</a> or use
your browser's Find command on any reference page.
</noscript>
