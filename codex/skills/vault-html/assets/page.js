(function () {
  'use strict';
  document.documentElement.classList.add('vh-js');

  var toc = document.querySelector('.vh-toc');
  var main = document.querySelector('.vh-main');
  function all(selector, root) { return Array.prototype.slice.call((root || document).querySelectorAll(selector)); }

  // panes (kinds of material) and topics: one of each is open; the rest wait hidden. Each pane
  // keeps its own open topic, so going back to a pane shows the topic left open there.
  var panes = all('.vh-main .vh-pane');
  var topics = all('.vh-main .vh-topic');
  function siblings(el, cls) {
    return Array.prototype.filter.call(el.parentElement.children, function (c) { return c.classList.contains(cls); });
  }
  function markTabs() {
    var pane = panes.filter(function (p) { return p.classList.contains('on'); })[0];
    var paneId = pane ? pane.id : null;
    all('.vh-panetabs a').forEach(function (a) { a.classList.toggle('cur', a.getAttribute('href').slice(1) === paneId); });
    all('.vh-topictabs').forEach(function (row) {
      var mine = !row.hasAttribute('data-pane') || row.getAttribute('data-pane') === paneId;
      row.classList.toggle('cur', mine);
      all('a', row).forEach(function (a) {
        var t = document.getElementById(a.getAttribute('href').slice(1));
        a.classList.toggle('cur', !!t && t.classList.contains('on'));
      });
    });
    // on a narrow screen a row of tabs scrolls sideways: keep the open tab in sight
    all('.vh-tabrow a.cur').forEach(function (a) {
      var row = a.parentElement;
      if (a.offsetLeft < row.scrollLeft || a.offsetLeft + a.offsetWidth > row.scrollLeft + row.clientWidth) {
        row.scrollLeft = Math.max(0, a.offsetLeft - 12);
      }
    });
    all('.vh-toc-pane').forEach(function (g) { g.classList.toggle('cur', g.getAttribute('data-pane') === paneId); });
  }
  // open the pane and topic that hold el; true when something that was hidden opened
  function reveal(el) {
    var changed = false;
    var topic = el.closest && el.closest('.vh-topic');
    var pane = el.closest && el.closest('.vh-pane');
    if (topic && !topic.classList.contains('on')) {
      siblings(topic, 'vh-topic').forEach(function (t) { t.classList.toggle('on', t === topic); });
      changed = true;
    }
    if (pane && !pane.classList.contains('on')) {
      panes.forEach(function (p) { p.classList.toggle('on', p === pane); });
      changed = true;
    }
    if (changed) markTabs();
    return changed;
  }
  if (panes.length) panes[0].classList.add('on');
  topics.forEach(function (t) {
    if (!siblings(t, 'vh-topic').some(function (s) { return s.classList.contains('on'); })) t.classList.add('on');
  });
  markTabs();
  var narrow = window.matchMedia('(max-width: 899px)');
  function fitToc() { if (toc) toc.open = !narrow.matches; }
  fitToc();
  if (narrow.addEventListener) narrow.addEventListener('change', fitToc);

  // a heading or block link opens the note but stays at its top (seen on iPad): the new tab is not
  // laid out yet when Obsidian scrolls, so set the position again once it is
  function openPlace(app, name, subpath) {
    var leaf = app.workspace.getLeaf(true);
    Promise.resolve(leaf.openLinkText(name, '')).then(function () {
      [400, 1500].forEach(function (ms) {
        setTimeout(function () { leaf.setEphemeralState({ subpath: subpath }); }, ms);
      });
    });
  }

  function openNote(name) {
    try {
      var app = (window.parent && window.parent !== window) ? window.parent.app : null;
      if (app && app.workspace && app.workspace.openLinkText) {
        var at = name.indexOf('#');
        if (at > 0 && app.workspace.getLeaf) openPlace(app, name, name.slice(at));
        else app.workspace.openLinkText(name, '', true);
        return true;
      }
    } catch (e) { /* not inside Obsidian: let the obsidian:// href work */ }
    return false;
  }

  document.addEventListener('click', function (ev) {
    var a = ev.target.closest && ev.target.closest('a');
    if (!a) return;
    if (a.classList.contains('wl')) {
      if (openNote(a.getAttribute('data-note'))) ev.preventDefault();
      return;
    }
    var href = a.getAttribute('href') || '';
    if (href.charAt(0) !== '#') return;
    var target = document.getElementById(decodeURIComponent(href.slice(1)));
    if (!target) return;
    // HTML Reader loads the page as srcdoc with a base href, so scroll by hand
    ev.preventDefault();
    if (toc && narrow.matches) toc.open = false;
    reveal(target);
    if (target.classList.contains('vh-pane') || target.classList.contains('vh-topic')) {
      // a tab: show what is open there from its top
      main.scrollTop = 0;
      var first = all('.vh-topic', target).filter(function (t) { return t.classList.contains('on'); })[0] || target;
      first.scrollIntoView();
      mark();
      return;
    }
    for (var d = target.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true;
    target.scrollIntoView();
    mark();
  });

  // figures with several states: buttons to pick one, or previous/next for data-steps
  Array.prototype.forEach.call(document.querySelectorAll('figure.vh-states'), function (figure) {
    var states = Array.prototype.filter.call(figure.children, function (c) { return c.classList.contains('vh-state'); });
    if (!states.length) return;
    var steps = figure.hasAttribute('data-steps');
    var bar = document.createElement('div');
    bar.className = 'vh-controls';
    var current = 0;
    var picks = [];
    function button(label, onClick) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = label;
      b.addEventListener('click', onClick);
      bar.appendChild(b);
      return b;
    }
    var back, next, where;
    function show(i) {
      current = Math.max(0, Math.min(states.length - 1, i));
      states.forEach(function (s, k) { s.classList.toggle('on', k === current); });
      picks.forEach(function (b, k) { b.classList.toggle('cur', k === current); });
      if (steps) {
        back.disabled = current === 0;
        next.disabled = current === states.length - 1;
        where.textContent = (current + 1) + ' / ' + states.length + '  ' + states[current].getAttribute('data-label');
      }
    }
    if (steps) {
      back = button('← 前へ', function () { show(current - 1); });
      next = button('次へ →', function () { show(current + 1); });
      where = document.createElement('span');
      where.style.cssText = 'align-self:center;font-size:13px;font-weight:700';
      bar.appendChild(where);
    } else {
      states.forEach(function (s, k) { picks.push(button(s.getAttribute('data-label'), function () { show(k); })); });
    }
    figure.insertBefore(bar, figure.firstChild);
    show(0);
  });

  var links = toc ? all('a[href^="#"]:not(.vh-toc-g)', toc) : [];
  function mark() {
    var current = null, first = null;
    links.forEach(function (a) {
      var el = document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
      if (!el || el.offsetParent === null) return;  // in a closed pane or topic
      if (!first) first = a;
      if (el.getBoundingClientRect().top <= 90 + (main ? main.getBoundingClientRect().top : 0)) current = a;
    });
    links.forEach(function (a) { a.classList.toggle('cur', a === (current || first)); });
  }
  window.addEventListener('scroll', mark, { passive: true });
  document.addEventListener('scroll', mark, { passive: true, capture: true });
  // a link from outside (another page, a reload) to a place, maybe in a closed pane or topic
  function decoded(hash) { try { return decodeURIComponent(hash); } catch (e) { return hash; } }
  if (location.hash.length > 1) {
    var start = document.getElementById(decoded(location.hash.slice(1)));
    if (start) {
      reveal(start);
      for (var o = start.closest('details'); o; o = o.parentElement && o.parentElement.closest('details')) o.open = true;
      start.scrollIntoView();
    }
  }
  mark();
})();
