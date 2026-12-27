"""The newer tool families in one list, so a new family is one line here and nothing in tools_registry.py or tools_routes.py,
both at their size limit. Each family module says for itself what it holds: TOOLS, ROUTES (pattern, name, argument), WRITES (asks
first) and HIDDEN (only your own words run it: her picker was never trained on these, so no model and no MCP client is offered them).
"""
import re

import tools_about
import tools_chart
import tools_chats
import tools_compare
import tools_make
import tools_news
import tools_pdf
import tools_pith
import tools_routines
import tools_schedule
import tools_study
import tools_table
import tools_undo
import tools_watch

FAMILIES = (tools_undo, tools_routines, tools_schedule, tools_chats, tools_about, tools_watch, tools_study, tools_pdf, tools_make, tools_chart, tools_table, tools_compare, tools_news, tools_pith)
WRITES = set().union(*(m.WRITES for m in FAMILIES))
HIDDEN = set().union(*(m.HIDDEN for m in FAMILIES))
ROUTES = tuple(r for m in FAMILIES for r in m.ROUTES)
# one command whose words hold other commands ("when I say wrap up, pause the music; lock the screen"): never cut into steps
WHOLE = re.compile("|".join(f"(?:{re.sub(chr(92) + 'A', '', p.pattern)})" for p in (tools_routines.TEACH, tools_schedule.WHEN)), re.I | re.S)


def before(session, said):
    """What the newer families answer before the router sees a sentence, or None: the next answer in a quiz, or a routine you taught
    her, step by step. Every step is asked the way you would have typed it, so one that writes still waits for its own yes."""
    quiz = tools_study.turn(said)
    if quiz is not None:
        return quiz
    steps = tools_routines.steps(said)
    if not steps:
        return None
    return "\n".join(session.ask(s) for s in steps)


def after(said, result):
    """Note a command that worked, for "save that as a routine". A refusal, a no or a broken tool is not one."""
    if not result.startswith(("Okay, I will not", "I tried ", "I could not")):
        tools_routines.ran(said)
