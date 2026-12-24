// Computer use on the landing page, the small copy of app/tools_navigate.py: a sentence becomes steps, the steps run one
// by one, and she stops at the first thing that is not there. A web page may not drive other sites, so here she walks the
// real, live Wikipedia through its public API, and the stand-in computer's own apps. On your computer it is any site.
(function (root) {
  var VERB = /^(?:(click|press|tap|choose|pick|open)(?: on)?|(search|look)(?: for| up)?|(type|write|enter|put)|(scroll)|(go back|back)|(read|look around|tell me|find|show me))\b\s*/i;
  var CUT = /\s*(?:,\s*(?:and\s+)?(?:then\s+)?|\s+and\s+then\s+|\s+then\s+|\s+and\s+)(?=(?:click|press|tap|choose|pick|open|search|look|type|write|enter|put|scroll|go back|read|tell me|find|show me)\b)/i;

  function step(text) {
    var t = text.trim().replace(/[.!?]+$/, ''), m = VERB.exec(t);
    if (!m) return null;
    var rest = t.slice(m[0].length).replace(/^(?:the |on )/i, '').replace(/ (?:button|link|tab)$/i, '').trim();
    if (m[1]) return rest ? ['click', rest] : null;
    if (/^look around/i.test(t)) return ['read', ''];
    if (m[2]) return rest ? ['search', rest.replace(/^for /i, '')] : null;
    if (m[3]) return rest ? ['type', rest.replace(/^["']|["']$/g, '')] : null;
    if (m[4]) return ['scroll', ''];
    if (m[5]) return ['back', ''];
    if (/^read/i.test(t)) return ['read', ''];
    return rest ? ['find', rest] : null;
  }

  // {kind: 'site' or 'app', target, steps} for "open wikipedia, search for alan turing and tell me when he was born", or null
  function plan(q, appMatch) {
    var t = q.trim().replace(/^(?:please |can you |could you |samantha,? )+/i, '').replace(/[.!?]+$/, '');
    var m = /^(?:open|go to|visit|on|in|using|use)\s+(?:the\s+)?(?:site\s+|app\s+)?([\w.\-]+(?: [\w]+)?)(?: app)?\s*(?=,|\band\b|\bthen\b)/i.exec(t);
    if (!m) return null;
    var rest = t.slice(m[0].length).replace(/^\s*,?\s*(?:and\s+)?(?:then\s+)?/i, '');
    var steps = rest.split(CUT).map(step), target = m[1];
    if (!steps.length || !steps.every(Boolean)) return null;
    if (/\.[a-z]{2,}$/i.test(target) || /^wikipedia$/i.test(target)) return { kind: 'site', target: target.toLowerCase(), steps: steps };
    var app = appMatch(target);
    if (!app || /Chrome|Safari/.test(app) || !steps.every(function (s) { return /^(?:click|type|read)$/.test(s[0]); })) return null;
    return { kind: 'app', target: app, steps: steps };
  }

  var NAME = { click: 'Click', search: 'Search', type: 'Type', scroll: 'Scroll', back: 'Go back', read: 'Read it', find: 'Find' };
  function words(s) { return s[1] ? NAME[s[0]] + ' ' + s[1] : NAME[s[0]]; }

  var STOP = /^(?:the|a|an|of|to|in|on|at|is|was|were|are|did|do|does|he|she|it|they|his|her|its|their|when|where|who|what|which|how|and|for|by|me|page|about|that|this)$/;
  function keys(s) { return (s.toLowerCase().match(/[\p{L}\d]+/gu) || []).filter(function (w) { return !STOP.test(w); }).map(function (w) { return w.length > 4 ? w.replace(/(?:ings?|ed|es|s|e|ion|or)$/, '') : w; }); }

  // how people ask for a number, and the word a page prints beside it: _SAME in app/tools_navigate.py
  var SAME = {"high": "elevation height", "tall": "height elevation", "big": "area size", "large": "area size", "long": "length", "far": "distance", "deep": "depth", "heavy": "weight mass", "fast": "speed", "old": "age born founded", "people": "population", "cost": "price", "much": "price"};
  SAME.peopl = SAME.people;  // keys() trims it
  var COUNTS = /^(?:how (?:high|tall|big|large|long|far|deep|heavy|fast|old|people|cost|much|many)|(?:the )?(?:population|height|elevation|area|length|price|cost|age))\b/i;

  // the sentence on the page that answers, or ''. A "when" needs a year or a date in it; nothing is made up
  function passage(paras, ask) {
    var want = keys(ask).filter(function (w) { return w !== 'many'; }), best = '', top = 0, when = /^when\b|\byear\b|\bdate\b/i.test(ask), count = COUNTS.test(ask);
    paras.forEach(function (p, at) {
      p.split(/(?<=[.!?])\s+(?=[\p{Lu}"])/u).forEach(function (s) {
        if (s.length < 12 || when && !/\d{3,4}/.test(s) || count && !/\d/.test(s)) return;
        var have = keys(s), hit = want.filter(function (w) { return [w].concat(SAME[w] ? keys(SAME[w]) : []).some(function (k) { return have.some(function (h) { return h === k || k.length > 3 && h.indexOf(k) === 0; }); }); }).length;
        var score = hit / (want.length || 1) - at * .002 - s.length * .0002;
        if (hit && score > top) { top = score; best = s; }
      });
    });
    return top >= .3 ? best : '';
  }

  // the live Wikipedia, one language at a time. Its HTML is parsed into an inert document and only its text is ever used
  function Wiki(lang) {
    var api = 'https://' + (lang || 'en') + '.wikipedia.org/w/api.php?format=json&formatversion=2&origin=*&';
    var get = function (q) { return fetch(api + q).then(function (r) { return r.json(); }); };
    this.load = function (title) {
      return get('action=parse&redirects=1&prop=text&page=' + encodeURIComponent(title)).then(function (d) {
        if (!d.parse) return null;
        var doc = new DOMParser().parseFromString(d.parse.text, 'text/html');
        doc.querySelectorAll('style, script, sup, .mw-editsection, .navbox, .hatnote, .metadata, [style*="display:none"], [style*="display: none"]').forEach(function (n) { n.remove(); });
        // a page's own breaks are spaces here: a heading cell, a new line, a list inside a cell
        doc.querySelectorAll('.infobox th').forEach(function (n) { n.append(': '); });
        doc.querySelectorAll('br, .infobox td div, .infobox td li').forEach(function (n) { n.before(n.closest('.infobox td') ? ', ' : ' '); });
        var paras = [], links = [], over = '';
        doc.querySelectorAll('p, li, .infobox tr').forEach(function (n) {
          var row = n.matches('.infobox tr');
          var t = n.textContent.replace(/\s+/g, ' ').replace(/ ?([,:])(?: ?[,:])+/g, '$1').replace(/ ([,:])/g, '$1').replace(/[,:] ?$/, '').trim();
          // "Population (2021)" sits on a row over "City: 662,248": read them as one
          if (row && !n.querySelector('td')) { over = t.replace(/[:, ]+$/, ''); return; }
          if (row && /^[•–]/.test(t) && over) t = over + ', ' + t.replace(/^[•– ]+/, '');
          if (t.length < (row ? 8 : 25)) return;
          paras.push(t);
          n.querySelectorAll('a[href^="/wiki/"]').forEach(function (a) {
            var to = decodeURIComponent(a.getAttribute('href').slice(6)).replace(/_/g, ' ');
            if (to.indexOf(':') < 0 && a.textContent.trim()) links.push({ name: a.textContent.trim(), to: to, para: t });
          });
        });
        return { title: d.parse.title, paras: paras, links: links, url: (lang || 'en') + '.wikipedia.org/wiki/' + d.parse.title.replace(/ /g, '_') };
      });
    };
    this.home = function () { var me = this; return get('action=query&meta=siteinfo').then(function (d) { return me.load(d.query.general.mainpage); }); };
    this.search = function (q) { var me = this; return get('action=query&list=search&srlimit=1&srsearch=' + encodeURIComponent(q)).then(function (d) { var hit = (d.query && d.query.search || [])[0]; return hit ? me.load(hit.title) : null; }); };
  }

  // the link a name means: the same words, then one that starts with them, then one that holds them all
  function link(page, name) {
    var n = name.toLowerCase(), all = page.links, find = function (f) { return all.filter(f)[0]; };
    if (/^first(?: link| result)?$/.test(n)) return all[0];
    return find(function (l) { return l.name.toLowerCase() === n || l.to.toLowerCase() === n; }) || find(function (l) { return l.name.toLowerCase().indexOf(n) === 0; }) ||
           find(function (l) { return n.split(/\s+/).every(function (w) { return (l.name + ' ' + l.to).toLowerCase().indexOf(w) >= 0; }); });
  }

  // walk a plan on Wikipedia. show(page, at, note) draws, wait() paces. Resolves to what she says
  function walk(p, lang, show, wait) {
    var wiki = new Wiki(lang), back = [], page = null, said = '';
    var home = /^search$/.test(p.steps[0][0]) ? Promise.resolve(null) : wiki.home();
    return p.steps.reduce(function (chain, s, i) {
      return chain.then(function (stop) {
        if (stop) return stop;
        var miss = function (why) { return 'I stopped at step ' + (i + 1) + ', ' + words(s) + '. ' + why; }, next;
        if (s[0] === 'search') next = wiki.search(s[1]);
        else if (s[0] === 'click') {
          var l = page && link(page, s[1]);
          if (!l) return miss('There is no "' + s[1] + '" on this page' + (page && page.links.length ? '. I see ' + page.links.slice(0, 3).map(function (x) { return x.name; }).join(', ') + '.' : '.'));
          show(page, i, l);
          next = wait().then(function () { return wiki.load(l.to); });
        } else if (s[0] === 'back') next = Promise.resolve(back.pop() || page);
        else {
          if (s[0] === 'find') { said = page ? passage(page.paras, s[1]) : ''; if (!said) return miss('I read "' + (page ? page.title : 'nothing') + '" and it does not say.'); }
          if (s[0] === 'read') said = page ? page.paras.filter(function (t) { return t.length > 80; })[0] || page.paras[0] : '';
          show(page, i, { para: said, name: '' });
          return wait().then(function () { return null; });
        }
        return next.then(function (got) {
          if (!got) return miss('Nothing came back for that.');
          if (page && s[0] !== 'back') back.push(page);
          page = got; show(page, i); return wait().then(function () { return null; });
        });
      });
    }, home.then(function (h) { page = h; if (h) show(h, -1); return wait().then(function () { return null; }); })).then(function (stop) {
      return { text: stop || (said ? said.slice(0, 420) : 'Done. I am on "' + page.title + '".'), source: page ? page.url : '' };
    }).catch(function () { return { text: "I couldn't reach Wikipedia just now." }; });
  }

  root.SamanthaNavigate = { plan: plan, words: words, passage: passage, link: link, walk: walk };
})(typeof window === 'undefined' ? globalThis : window);
