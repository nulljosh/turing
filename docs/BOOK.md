# Samantha, a Field Guide

The Turing Book: what Samantha is, how she works and how to use her, for anyone from ten to ninety. scripts/gen_book.py turns each page below into one page of turing.jaybulb.com/book. One idea a page, plain words, at most MAX_WORDS each. A page whose art is `quote` is the opening quote: its heading is who said it.

## Alan Turing, 1950
art: quote

We can only see a short distance ahead, but we can see plenty there that needs to be done.

## Meet Samantha.
art: robot

Samantha is a small AI assistant that lives on your Mac. You type, or talk, and she does the job: opens an app, sets a reminder, does the math, looks something up.

She is the first model of the Turing project. Free, open source, and built to run on your own computer instead of someone else's.

## What she can do.
art: stars

She has 169 tools. A few favourites: the time, dates and countdowns, math and unit conversion, the weather, definitions, your notes and reminders, music and volume, your files and disk space, web search.

She is learning bigger jobs too: writing code, building small apps, and planning tasks with several steps.

## How she works.
art: toolbox

Every request goes to a tiny model called the picker. Its only job is to choose the right tool, like a good receptionist routing a call.

The tool does the real work, exactly and quickly. A bigger language model only steps in to talk, explain, or handle what no tool covers.

## Your words stay yours.
art: lock

Her models run on your Mac. What you say is not sent to a server, stored in a cloud account, or used to train anyone's AI.

She only goes online when the job needs it, like checking the weather or searching the web.

## She asks first.
art: hand

Anything that writes, sends or deletes waits for your yes. Add a reminder and she shows exactly what she is about to do:

Run new_reminder(call dad at 5pm)? [y/N]

Say no and nothing happens. A check on every build makes sure no tool that changes your things can skip the question.

## She says when she doesn't know.
art: question

A wrong answer said confidently is worse than no answer. So she answers from sources she can point to: this project's own docs, Wikipedia, the web.

When none of them has it, she tells you. On her test set, confidently wrong answers went from 18 to 0.

## Get started.
art: bulb

Download SamanthaGUI.zip from the project's GitHub Releases page, unzip it, and open Samantha. Type into the box at the bottom.

Prefer the terminal? From the project folder:

./.venv/bin/python app/chat.py

Type exit to quit. Runs on macOS 13 Ventura and newer, Intel or Apple Silicon.

## Things to try.
art: stars

what is 15 percent of 240

convert 5 miles to km

how many days until new year

weather in vancouver

define serendipity

remind me to call dad at 5pm (she asks first)

list your tools

## Older or smaller Mac?
art: cloud

Her full chat model wants about 16 GB of memory. Her smallest one, which only picks the right tool, runs on a computer with 500 MB. A built-in guard loads only what fits, so the computer never freezes, and she still answers everything her tools cover.

To run that way on purpose:

SAMANTHA_NO_LLM=1 ./.venv/bin/python app/chat.py

## How she learns.
art: stairs

Her models train on free cloud GPUs, one round a day, from scripts anyone can read. Each round practises on thousands of examples, then takes a sealed test it has never seen.

A new model only ships when it beats the one you have. No better score, no update.

## What's next.
art: ladder

Three skills are in training: picking tools for requests she has never seen, writing working code, and handling jobs with many steps.

The goal: an assistant that can build a small app or fix a bug on its own, still on your Mac, still asking first.

## Where she comes from.
art: bulb

The project is named after Alan Turing, who asked in 1950 whether machines can think. Her name and warmth come from Samantha in the film Her.

This book borrows the friendly, hands-on spirit of the No Starch Press computer books.

## Come say hi.
art: heart

Read the code at github.com/nulljosh/turing and open an issue when something breaks or could be better.

The docs folder has the deeper guides: Architecture, Training, Safety and the FAQ.
