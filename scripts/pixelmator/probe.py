#!/usr/bin/env python3
"""probe: time different ways of making shape layers in the real Pixelmator Pro.

    python3 probe.py --layers 200
    python3 probe.py --dry-run      print the AppleScript, touch nothing

Each way builds the same squares in a throwaway document that is never saved. A way only counts
if the app accepts it and reports the same layer count and fill as the way pxm.py builds today.
"""
import argparse
import time

import pxm

FILL = pxm.parse_color("#336699")
BASELINE = "fill after make"  # what pxm.build_script does
WAYS = (BASELINE, "fill inside make", "group layer")


def probe_script(way, layers, timeout=120):
    """AppleScript that builds the squares one way and returns the layers made and the last one's fill."""
    inside = way == "fill inside make"
    props = "position:{i, i}, width:20, height:20" + (", styles:{fill color:%s}" % pxm._rgb(FILL) if inside else "")
    body = ["set startCount to count of layers", "repeat with i from 1 to %d" % layers,
            "set L to make new rectangle shape layer at the beginning of layers with properties {%s}" % props]
    if not inside:
        body.append("set fill color of styles of L to %s" % pxm._rgb(FILL))
    body += ["end repeat", "set madeCount to (count of layers) - startCount", "set c to (get fill color of styles of L)"]
    if way == "group layer":
        body = ["set G to make new group layer at the beginning of layers", "tell G"] + body + ["end tell"]
    return "\n".join(
        ["with timeout of %d seconds" % timeout, 'tell application "%s"' % pxm.APP,
         "set d to make new document with properties {width:1000, height:1000}", "try", "tell d"] + body +
        ["end tell", "on error m number n", "close d saving no", "error m number n", "end try", "close d saving no",
         'return "" & madeCount & " " & (item 1 of c) & " " & (item 2 of c) & " " & (item 3 of c)',
         "end tell", "end timeout"]) + "\n"


def probe(layers, timeout=120):
    """Run every way once. Returns (way, seconds or None, note) rows, the baseline first."""
    pxm.run_applescript('tell application "%s" to get version' % pxm.APP, timeout=60)  # launch time is not layer time
    rows, want = [], None
    for way in WAYS:
        start = time.monotonic()
        try:
            got = pxm.run_applescript(probe_script(way, layers, timeout), timeout=timeout)
        except pxm.PxmError as e:
            if way == BASELINE or e.code == pxm.EXIT_ENV or e.number == -1712:
                raise  # nothing to compare with, or an app that is not answering
            rows.append((way, None, "refused: %s" % e.message))
            continue
        seconds = time.monotonic() - start
        if way == BASELINE:
            want = got
            if got.split()[:1] != [str(layers)]:
                raise pxm.PxmError("expected %d layers, Pixelmator reports %r" % (layers, got), code=pxm.EXIT_VERIFY)
        if got != want:
            rows.append((way, None, "built something else: %r, not %r" % (got, want)))
        else:
            rows.append((way, seconds, "%.1f layers a second" % (layers / max(seconds, 0.001))))
    return rows


def keep(rows):
    """The quickest way that counted. Today's stays unless another is at least a tenth faster: one run is noisy."""
    timed = {way: seconds for way, seconds, _ in rows if seconds is not None}
    best = min(timed, key=timed.get)
    return best if timed[best] <= timed[BASELINE] * 0.9 else BASELINE


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--layers", type=int, default=200)
    ap.add_argument("--timeout", type=int, default=600, help="seconds allowed for each way")
    ap.add_argument("--dry-run", action="store_true", help="print the AppleScript and stop")
    ap.add_argument("--wait", action="store_true", help="queue behind a running build instead of failing")
    o = ap.parse_args()
    if o.layers < 1:
        ap.error("--layers must be at least 1")
    if o.dry_run:
        print("\n".join("-- %s\n%s" % (way, probe_script(way, o.layers, o.timeout)) for way in WAYS), end="")
        raise SystemExit(0)
    try:
        with pxm.build_lock("probe", wait=o.wait):
            results = probe(o.layers, o.timeout)
        for name, took, note in results:
            print("%-18s %8s  %s" % (name, "-" if took is None else "%.2fs" % took, note))
        print("keep: %s" % keep(results))
    except pxm.PxmError as e:
        raise SystemExit("error: %s\n%s" % (e.message, e.hint)) from None
