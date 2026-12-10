(function() {
  var style = getComputedStyle(document.documentElement);
  var font = style.getPropertyValue('--font').trim();
  var ink = style.getPropertyValue('--ink').trim();
  var muted = style.getPropertyValue('--muted').trim();
  var rule = style.getPropertyValue('--rule').trim();
  var surface = style.getPropertyValue('--surface').trim();
  var bg2 = style.getPropertyValue('--bg2').trim();
  var accent = style.getPropertyValue('--accent').trim();
  var accentSoft = style.getPropertyValue('--accent-soft').trim();
  var params = new URLSearchParams(window.location.search);
  var exportId = params.get('figure');

  if (exportId) {
    document.body.classList.add('export-mode');
    var found = false;
    document.querySelectorAll('.diagram').forEach(function(figure) {
      var selected = figure.dataset.figureId === exportId;
      figure.hidden = !selected;
      if (selected) {
        figure.dataset.exportTarget = 'true';
        found = true;
      }
    });
    if (!found) {
      window.__diagramsError = 'Unknown figure: ' + exportId;
      return;
    }
  }

  mermaid.initialize({
    startOnLoad: false,
    theme: 'neutral',
    securityLevel: 'loose',
    flowchart: {
      htmlLabels: true,
      curve: 'linear',
      useMaxWidth: false,
      padding: 16
    },
    er: {
      useMaxWidth: false,
      diagramPadding: 24
    },
    themeVariables: {
      fontFamily: font,
      fontSize: '15px',
      primaryColor: surface,
      primaryTextColor: ink,
      primaryBorderColor: muted,
      lineColor: muted,
      secondaryColor: accentSoft,
      tertiaryColor: bg2,
      clusterBkg: bg2,
      clusterBorder: rule,
      edgeLabelBackground: surface,
      nodeTextColor: ink,
      accentColor: accent
    }
  });

  async function render() {
    try {
      await document.fonts.ready;
      var nodes = exportId
        ? document.querySelectorAll('[data-export-target] .mermaid')
        : document.querySelectorAll('.mermaid');
      if (nodes.length > 0) {
        await mermaid.run({ nodes: nodes });
      }
      var tableNamesZh = window.DATABASE_TABLE_NAMES_ZH || {};
      document.querySelectorAll('.mermaid text').forEach(function(text) {
        var englishName = text.textContent.trim();
        var chineseName = tableNamesZh[englishName.toLowerCase()];
        if (chineseName && !text.dataset.chineseNameAdded) {
          text.textContent = englishName + ' · ' + chineseName;
          text.dataset.chineseNameAdded = 'true';
        }
      });
      await new Promise(function(resolve) {
        requestAnimationFrame(function() {
          requestAnimationFrame(resolve);
        });
      });
      document.documentElement.dataset.diagramsReady = 'true';
      window.__diagramsReady = true;
    } catch (error) {
      console.error(error);
      window.__diagramsError = error && error.message ? error.message : String(error);
    }
  }

  render();
})();
