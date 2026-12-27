"""One Kaggle round a day, the track chosen by weekday, so three tracks share the free 30 GPU hours a week.

Kaggle gives about 30 T4 hours a week and runs 2 GPU sessions at once. The picker alone, every 8 hours, would spend
more than that. So each day (UTC) belongs to one track: the coder 3 days, the picker and the tool track 2 each,
about 30 hours in all; the coder's practice round is pushed by hand (HOURS holds the measured or estimated length of a round). Every wake logs any finished round
of every track at once; only today's track may push, once a day (eval/kaggle-rotation.log remembers what was pushed
on which date, so a dropped cron run or a refused push is retried at the next wake, never doubled).

When her misses grow, the picker does not wait for its day: the misses the teacher labelled are committed to
training/teacher_batches, and GREW new rows there since the last picker round give the picker today. The track it
displaced gets the picker's next day that same week, so the week's GPU hours stay the same.

    python3 training/kaggle/rotate.py           # needs KAGGLE_API_TOKEN; run by .github/workflows/train.yml
    python3 training/kaggle/rotate.py coder     # push the coder now, whatever the day (still once, never over a running kernel)
    python3 training/kaggle/rotate.py coder again   # a second round today, beside a running one (Kaggle runs 2 at once)
    python3 training/kaggle/rotate.py --today   # print today's track (picker when her misses grew)
    python3 training/kaggle/rotate.py --check   # self-check, no network
"""
import datetime
import glob
import os
import sys

import nightly
import track as tracks

ROTATION = ("coder", "picker", "agent", "coder", "picker", "agent", "coder")  # Monday first
HOURS = {"coder": 4.0, "picker": 5.2, "agent": 3.7}  # picker: 01:51 to 07:04 on 2026-12-09; the others are estimates
WEEKLY_GPU_HOURS = 30
HOLD = datetime.date(2026, 12, 29)  # before this day nothing is pushed by itself: the week's hours go to 11.0's coder, sent by hand (docs/LOOP-HANDOFF.md)
STATE = os.path.join(nightly.ROOT, "eval", "kaggle-rotation.log")
BATCHES = os.path.join(nightly.ROOT, "training", "teacher_batches")
GREW = 25  # new labelled rows that earn an early picker round; fewer wait for its day


def today_track(day):
    """The track whose day this is."""
    return ROTATION[day.weekday()]


def read_state():
    """The rotation log's lines, [] before the first round."""
    return open(STATE).read().splitlines() if os.path.exists(STATE) else []


def labelled_rows():
    """How many labelled rows the teacher has committed so far."""
    return sum(1 for path in glob.glob(os.path.join(BATCHES, "*.jsonl")) for line in open(path) if line.strip())


def picker_marks(lines):
    """(date, kind, rows) of each picker push that noted its row count: 'YYYY-MM-DD rows N', or 'early N' for a swapped day."""
    parts = [line.split() for line in lines]
    return [(datetime.date.fromisoformat(p[0]), p[1], int(p[2])) for p in parts if len(p) == 3 and p[1] in ("rows", "early")]


def next_picker_day(day):
    """The picker's next day later in the same Monday to Sunday week, or None."""
    later = (day + datetime.timedelta(days=n) for n in range(1, 7 - day.weekday()))
    return next((d for d in later if today_track(d) == "picker"), None)


def want_track(day, lines, rows):
    """The track that may push on this day: the calendar's, unless her labelled misses grew by GREW since the last picker
    round. Then the picker swaps days with today's track, once per picker day, and only when that day is still to come this
    week and today's track has not been pushed yet."""
    marks = picker_marks(lines)
    early = [date for date, kind, _ in marks if kind == "early"]
    if early:
        owed = next_picker_day(early[-1])
        if day == early[-1]:
            return "picker"
        if day == owed:
            return today_track(early[-1])
        if owed and day < owed:
            return today_track(day)
    grew = marks and rows - marks[-1][2] >= GREW
    spent = today_track(day) in pushed_on(lines, day.isoformat())
    return "picker" if grew and not spent and next_picker_day(day) else today_track(day)


def pushed_on(lines, date):
    """The tracks pushed on this date (lines are 'YYYY-MM-DD track')."""
    return {line.split()[1] for line in lines if line.startswith(date + " ") and len(line.split()) == 2}


def week_hours():
    """GPU hours a full week of the rotation spends."""
    return sum(HOURS[t] for t in ROTATION)


def may_push(name, want, done, again=False):
    """Whether this track may push now: only the wanted one, and once a day unless a second round was asked for."""
    return name == want and (again or name not in done)


def run(name, may_launch, beside=False):
    """Log and maybe push one track; a broken track prints why and never stops the others."""
    try:
        return nightly.main(may_launch) if name == "picker" else tracks.main(name, may_launch, beside)
    except Exception as e:  # noqa: BLE001 (a Kaggle CLI timeout or bad output must not block the other tracks)
        print(f"{name}: failed: {type(e).__name__}: {e}")
        return False


def main(force=None, again=False):
    """Log every track's finished round, push today's (or the forced) track once; again pushes a forced track a second time."""
    date = datetime.datetime.now(datetime.timezone.utc).date()
    lines, rows = read_state(), labelled_rows()
    planned = want_track(date, lines, rows)
    want = force or (planned if date >= HOLD else None)
    done = pushed_on(lines, date.isoformat())
    print(f"{date} is {planned}'s day" + (", held for 11.0's coder" if date < HOLD else "") + (f" (swapped with {today_track(date)})" if planned != today_track(date) else "") + (f", {force} forced" if force else "") + (f"; pushed today: {', '.join(sorted(done))}" if done else ""))
    for name in ("picker", "practice", "coder", "score", "agent", "talk"):
        if run(name, may_push(name, want, done, again), again and name == force):
            lines.append(f"{date.isoformat()} {name}")
            if name == "picker":
                swapped = not force and today_track(date) != "picker"
                lines.append(f"{date.isoformat()} {'early' if swapped else 'rows'} {rows}")
    with open(STATE, "w") as f:
        f.write("\n".join(lines) + "\n")


def demo():
    """Self-check of the calendar, the once-a-day rule and the budget, no network."""
    wed = datetime.date(2026, 12, 9)
    assert today_track(wed) == "agent" and today_track(wed + datetime.timedelta(days=5)) == "coder"
    assert sorted(ROTATION.count(t) for t in HOURS) == [2, 2, 3]
    assert pushed_on(["2026-12-09 coder", "2026-12-08 picker", "junk"], "2026-12-09") == {"coder"}
    assert pushed_on([], "2026-12-09") == set()
    assert may_push("coder", "coder", set()) and not may_push("coder", "coder", {"coder"}) and not may_push("agent", "coder", set(), True)
    assert may_push("coder", "coder", {"coder"}, again=True) and not may_push("agent", None, set())  # held: nobody's day
    assert week_hours() <= WEEKLY_GPU_HOURS, week_hours()
    day = lambda n: wed + datetime.timedelta(days=n)  # noqa: E731
    tue = ["2026-12-08 picker", "2026-12-08 rows 100"]
    assert want_track(wed, [], 999) == "agent" and want_track(wed, tue, 99 + GREW) == "agent"  # no count yet, or too few
    assert want_track(wed, tue, 100 + GREW) == "picker" and want_track(day(3), tue, 100 + GREW) == "agent"  # Saturday: no picker day left
    assert want_track(wed, tue + ["2026-12-09 agent"], 999) == "agent"  # today's round is already out: no swap
    swap = tue + ["2026-12-09 picker", f"2026-12-09 early {100 + GREW}"]
    assert pushed_on(swap, "2026-12-09") == {"picker"}
    assert [want_track(day(n), swap, 999) for n in range(3)] == ["picker", "coder", "agent"]  # Friday pays Wednesday back
    assert want_track(day(5), swap, 100 + GREW) == "coder" and want_track(day(5), swap, 999) == "picker"  # next week starts clean
    assert labelled_rows() > 0
    print(f"rotate ok ({week_hours():.1f} GPU hours a week)")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "--check":
        demo()
    elif arg == "--today":
        print(want_track(datetime.datetime.now(datetime.timezone.utc).date(), read_state(), labelled_rows()))
    elif arg in (None, "picker", *tracks.TRACKS):
        main(arg, bool(arg) and sys.argv[2:] == ["again"])
    else:
        sys.exit(f"unknown track {arg}: one of picker, {', '.join(tracks.TRACKS)}")
