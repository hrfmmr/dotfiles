(function () {
  'use strict';
  document.documentElement.classList.add('vh-js');

  var toc = document.querySelector('.vh-toc');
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
    for (var d = target.closest('details'); d; d = d.parentElement && d.parentElement.closest('details')) d.open = true;
    target.scrollIntoView();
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

  var links = toc ? Array.prototype.slice.call(toc.querySelectorAll('a[href^="#"]')) : [];
  function mark() {
    var current = null;
    links.forEach(function (a) {
      var el = document.getElementById(decodeURIComponent(a.getAttribute('href').slice(1)));
      if (el && el.getBoundingClientRect().top <= 90) current = a;
    });
    links.forEach(function (a) { a.classList.toggle('cur', a === (current || links[0])); });
  }
  window.addEventListener('scroll', mark, { passive: true });
  document.addEventListener('scroll', mark, { passive: true, capture: true });
  mark();
})();
