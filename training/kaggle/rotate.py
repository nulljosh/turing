"""One Kaggle round a day, the track chosen by weekday, so three tracks share the free 30 GPU hours a week.

Kaggle gives about 30 T4 hours a week and runs 2 GPU sessions at once. The picker alone, every 8 hours, would spend
more than that. So each day (UTC) belongs to one track: the coder 3 days, the picker and the tool track 2 each,
about 30 hours in all; the coder's practice round is pushed by hand (HOURS holds the measured or estimated length of a round). Every wake logs any finished round
of every track at once; only today's track may push, once a day (eval/kaggle-rotation.log remembers what was pushed
on which date, so a dropped cron run or a refused push is retried at the next wake, never doubled).

    python3 training/kaggle/rotate.py           # needs KAGGLE_API_TOKEN; run by .github/workflows/train.yml
    python3 training/kaggle/rotate.py coder     # push the coder now, whatever the day (still once, never over a running kernel)
    python3 training/kaggle/rotate.py coder again   # a second round today, beside a running one (Kaggle runs 2 at once)
    python3 training/kaggle/rotate.py --today   # print today's track
    python3 training/kaggle/rotate.py --check   # self-check, no network
"""
import datetime
import os
import sys

import nightly
import track as tracks

ROTATION = ("coder", "picker", "agent", "coder", "picker", "agent", "coder")  # Monday first
HOURS = {"coder": 4.0, "picker": 5.2, "agent": 3.7}  # picker: 01:51 to 07:04 on 2026-12-09; the others are estimates
WEEKLY_GPU_HOURS = 30
STATE = os.path.join(nightly.ROOT, "eval", "kaggle-rotation.log")


def today_track(day):
    """The track whose day this is."""
    return ROTATION[day.weekday()]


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
    want = force or today_track(date)
    lines = open(STATE).read().splitlines() if os.path.exists(STATE) else []
    done = pushed_on(lines, date.isoformat())
    print(f"{date} is {today_track(date)}'s day" + (f", {force} forced" if force else "") + (f"; pushed today: {', '.join(sorted(done))}" if done else ""))
    for name in ("picker", "practice", "coder", "agent"):
        if run(name, may_push(name, want, done, again), again and name == force):
            lines.append(f"{date.isoformat()} {name}")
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
    assert may_push("coder", "coder", {"coder"}, again=True)
    assert week_hours() <= WEEKLY_GPU_HOURS, week_hours()
    print(f"rotate ok ({week_hours():.1f} GPU hours a week)")


if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else None
    if arg == "--check":
        demo()
    elif arg == "--today":
        print(today_track(datetime.datetime.now(datetime.timezone.utc).date()))
    elif arg in (None, "picker", *tracks.TRACKS):
        main(arg, bool(arg) and sys.argv[2:] == ["again"])
    else:
        sys.exit(f"unknown track {arg}: one of picker, {', '.join(tracks.TRACKS)}")
