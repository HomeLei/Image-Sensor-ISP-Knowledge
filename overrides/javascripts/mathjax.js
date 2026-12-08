// MathJax configuration for pymdownx.arithmatex (generic mode).
//
// Typesetting is started only after MathJax has finished loading, and again
// after every Material page change, so the two never run at the same time.
(function () {
  var ready = false;

  function typeset() {
    if (!ready) return;
    MathJax.startup.output.clearCache();
    MathJax.typesetClear();
    MathJax.texReset();
    MathJax.typesetPromise().catch(function (err) {
      console.error("MathJax typeset failed:", err);
    });
  }

  window.MathJax = {
    tex: {
      inlineMath: [["\\(", "\\)"]],
      displayMath: [["\\[", "\\]"]],
      processEscapes: true,
      processEnvironments: true
    },
    options: {
      ignoreHtmlClass: ".*|",
      processHtmlClass: "arithmatex"
    },
    startup: {
      typeset: false,
      pageReady: function () {
        return MathJax.startup.defaultPageReady().then(function () {
          ready = true;
          typeset();
        });
      }
    }
  };

  // Material for MkDocs emits document$ on the first load and on page changes.
  document$.subscribe(typeset);
})();
