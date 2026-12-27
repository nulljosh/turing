"""Writes web/macapps.js from app/mac_apps.py (what each Apple app is, and which one does a job), and web/langs.js from the tables in app/langs.py, so the landing page's demo understands the same Spanish, French,
German, Portuguese and Italian as she does, and knows which tools Windows and Linux lack. The rows of app/urgent.py go into web/samantha.js, between two marks, because the phones carry only that file.
Run it after a change to the tables; --check fails when a file is old."""
import json
import os
import re
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO, "app"))
import desktop  # noqa: E402
import langs  # noqa: E402
import mac_apps  # noqa: E402
import urgent  # noqa: E402

CODE = """
  function word(g) { var low = (g || '').toLowerCase(); return D.words[low] || D.words[low.replace(new RegExp('^' + D.article), '')] || g || ''; }
  function one(text, lang) {
    var t = text.replace(/^[ .!?¿¡]+|[ .!?¿¡]+$/g, '').replace(new RegExp('^(?:' + D.lead[lang] + ')+', 'i'), '').replace(new RegExp('(?:' + D.tail[lang] + ')$', 'i'), '');
    for (var i = 0; i < D.says[lang].length; i++) {
      var m = new RegExp('^(?:' + D.says[lang][i][0] + ')$', 'i').exec(t);
      if (m) return D.says[lang][i][1].replace(/\\$(\\d)/g, function (_, d) {
        var g = word(m[+d]);
        if (/^calculate/.test(D.says[lang][i][1])) D.sums[lang].forEach(function (s) { g = g.replace(new RegExp(s[0], 'gi'), s[1]); });
        return g;
      });
    }
    return null;
  }
  // the English command for a sentence in one of her languages, as [command, language], or null (app/langs.py english())
  function english(query) {
    var q = query.trim(), best = null;
    if (!q || q.length > 400) return null;
    Object.keys(D.says).forEach(function (lang) {
      var parts = q.split(new RegExp('\\\\s*[,;]\\\\s*(?:(?:' + D.join[lang] + ')\\\\s+)?|\\\\s+(?:' + D.join[lang] + ')\\\\s+', 'i'));
      if (!one(parts[0], lang)) return;
      var held = [parts[0]], rest = q.slice(parts[0].length);
      parts.slice(1).forEach(function (p) {
        var at = rest.indexOf(p);
        if (one(p, lang)) held.push(p); else held[held.length - 1] += rest.slice(0, at) + p;
        rest = rest.slice(at + p.length);
      });
      var out = held.map(function (h) { return one(h, lang); });
      if (!out.every(Boolean)) return;
      var len = out.join('').length;
      if (!best || out.length > best.n || out.length === best.n && len < best.len) best = { n: out.length, len: len, said: [out.join(', then '), lang] };
    });
    return best && best.said;
  }
  // a place, an app, the sky, a date or a clock time the way that language writes it
  function own(g, lang) {
    var clock = /^(\\d+):(\\d\\d) ([AP])M$/.exec(g), day = new RegExp('^(' + D.months.en.replace(/ /g, '|') + ') (\\\\d+)(?:, (\\\\d{4}))?$').exec(g);
    if (clock) return ('0' + (+clock[1] % 12 + (clock[3] === 'P' ? 12 : 0))).slice(-2) + ':' + clock[2];
    if (day) return D.day[lang].replace('{0}', day[2]).replace('{1}', D.months[lang].split(' ')[D.months.en.split(' ').indexOf(day[1])]) + (day[3] ? (/es|pt/.test(lang) ? ' de ' : ' ') + day[3] : '');
    return Object.prototype.hasOwnProperty.call(D.back[lang], g.toLowerCase()) ? D.back[lang][g.toLowerCase()] : g;
  }
  function reply(text, lang) {
    return text.split('\\n').map(function (line) {
      for (var i = 0; i < D.replies.length; i++) {
        var m = new RegExp('^(?:' + D.replies[i][0] + ')$').exec(line);
        if (m) return D.replies[i][1][lang].replace(/\\{(\\d)\\}/g, function (_, d) { return own(m[+d + 1], lang); });
      }
      return line;
    }).join('\\n');
  }
  root.SamanthaLangs = { names: D.names, english: english, reply: reply, notHere: D.notHere };
})(typeof window === 'undefined' ? globalThis : window);
"""


APPS_CODE = """
  function key(name) { return name.trim().toLowerCase().replace(/[?!.]+$/, '').replace(/\\s+/g, ' ').replace(/^(?:the |my |apple(?:'s)? )(?!tv|remote|config)|(?: app| application| program| for mac| on mac)$/g, '').trim(); }
  function find(name) { var k = key(name); return D.apps[k] || D.apps[D.old[k]] || null; }
  function title(name) { var n = name.trim(); return n !== n.toLowerCase() ? n : n[0] === 'i' ? 'i' + n[1].toUpperCase() + n.slice(2) : n.replace(/\\b[a-z]/g, function (c) { return c.toUpperCase(); }); }
  function became(name) { var a = find(name); return !a ? '' : a[4] ? a[0] + ' ended in ' + a[1].split('-').pop() + '.' : D.old[key(name)] ? title(name) + ' is called ' + a[0] + ' now.' : ''; }
  function about(name) {
    var a = find(name); if (!a) return '';
    var y = a[1].split('-'), said = (D.old[key(name)] ? became(name) + ' ' : '') + a[0] + ' ' + a[3] + '.', now = a[4];
    if (y[1]) said += ' It was on the Mac from ' + y[0] + ' to ' + y[1] + '.' + (now ? ' Use ' + (now.split(',').length < 3 ? now.replace(', ', ' or ') : now) + ' now.' : ' Nothing from Apple replaced it.');
    else if (y[0]) said += ' On the Mac since ' + y[0] + '.';
    var how = D.jobs.filter(function (j) { return j[1] === a[0]; })[0];
    return said + (how && !y[1] ? ' To start: ' + how[2] : '');
  }
  function job(q) {
    var words = (q.toLowerCase().match(/[a-z'-]+/g) || []).filter(function (w, i, all) { return D.little.indexOf(w) < 0 && all.indexOf(w) === i; }), forms = {}, best = [0, 0, null];
    words.forEach(function (w) { [w, w.replace(/(?:ing|ed|es|s)$/, ''), w.replace(/s$/, ''), w.replace(/ing$/, 'e'), w.replace(/(.)\\1ing$/, '$1')].forEach(function (f) { forms[f] = 1; }); });
    if (!words.length) return null;
    D.jobs.forEach(function (j) {
      var keys = j[0].split(' '), hit = keys.filter(function (k) { return forms[k]; });
      if (!hit.some(function (k) { return D.doing.indexOf(k) >= 0; })) return;
      var score = hit.length / words.length + .1 * hit.length; if (score > best[0] + 1e-9) best = [score, 0, j];
    });
    return best[0] >= .75 ? best[2] : null;
  }
  // [pattern, tool, does it only count when the table has the job]: the same rows as mac_apps.ROUTES
  function route(q) {
    for (var i = 0; i < D.routes.length; i++) {
      var m = new RegExp(D.routes[i][0], 'i').exec(q);
      if (m && (!D.routes[i][2] || job(m[1]))) return [D.routes[i][1], m[1]];
    }
    return null;
  }
  root.SamanthaApps = {
    route: route, became: became, find: find,
    about_app: function (n) { return about(n) || "I don't know an app called " + n.trim() + ", and it isn't on this computer."; },
    app_to_use: function (t) { var j = job(t); return j ? j[1] + '. ' + j[2] : "None of Apple's own apps comes to mind for that."; }
  };
})(typeof globalThis !== 'undefined' ? globalThis : this);
"""


def build_apps():
    """web/macapps.js as text."""
    rows = {k: [a["name"], a["years"], "", a["does"], a["now"]] for k, a in mac_apps.APPS.items()}
    data = {"apps": rows, "old": mac_apps.OLD, "jobs": [row.split("|") for row in mac_apps._JOBS.splitlines()], "doing": sorted(mac_apps.DOING), "little": sorted(mac_apps._LITTLE),
            "routes": [[getattr(p, "pattern", None) or p.shape.pattern, name, isinstance(p, mac_apps._Job)] for p, name, _ in mac_apps.ROUTES]}
    return ("// Generated by scripts/gen_langs_js.py from app/mac_apps.py. Edit the tables there.\n(function (root) {\n  var D = "
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";" + APPS_CODE)


def build():
    """The whole file as text."""
    data = {"names": langs.NAMES, "join": langs.JOIN, "lead": langs.LEAD, "tail": langs.TAIL, "says": langs.SAYS, "words": langs.WORDS,
            "article": langs.ARTICLE, "replies": langs.REPLIES, "sums": langs.SUMS, "back": langs.BACK, "months": {"en": langs._EN_MONTHS, **langs.MONTHS}, "day": langs.DAY,
            "notHere": sorted(desktop.NOT_HERE)}
    return ("// Generated by scripts/gen_langs_js.py from app/langs.py. Edit the tables there.\n(function (root) {\n  var D = "
            + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + ";" + CODE)


def build_urgent():
    """web/samantha.js with the rows of app/urgent.py between its two marks."""
    with open(os.path.join(REPO, "web", "samantha.js"), encoding="utf-8") as f:
        old = f.read()
    rows = json.dumps([[p.pattern, said] for p, said in urgent.ROWS], ensure_ascii=False, separators=(",", ":"))
    new, n = re.subn(r"(?<=// URGENT, from app/urgent\.py\n).*?(?=\n  // URGENT ends)", lambda m: f"  var URGENT = {rows};", old, flags=re.S)
    if n != 1:
        sys.exit("web/samantha.js has lost the marks around URGENT")
    return new


if __name__ == "__main__":
    for name, text in (("langs.js", build()), ("macapps.js", build_apps()), ("samantha.js", build_urgent())):
        path = os.path.join(REPO, "web", name)
        if "--check" in sys.argv:
            with open(path, encoding="utf-8") as f:
                if f.read() != text:
                    sys.exit(f"web/{name} is old: python3 scripts/gen_langs_js.py")
            continue
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        print(f"wrote web/{name}")
