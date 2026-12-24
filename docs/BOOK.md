# Samantha, a Field Guide

The Turing Book: what Samantha is, how she works and how to use her, for anyone from ten to ninety. scripts/gen_book.py turns each page below into one page of turing.jaybulb.com/book. One idea a page, plain words, at most MAX_WORDS each. A page whose art is `quote` is the opening quote: its heading is who said it.

## Alan Turing, 1950
art: quote

We can only see a short distance ahead, but we can see plenty there that needs to be done.

## Meet Samantha.
art: robot

Samantha is a small AI that lives on your computer. You type, or talk, and she does the job.

She opens your apps, uses websites, sets reminders, does the math, draws pictures and keeps you company.

She is free, and every line of her is open for you to read.

## What she can do.
art: stars

She has 208 tools, and each one does one thing well.

The time, the weather, sums and units. Your notes, reminders and calendar. Music and volume. Your files, photos, PDFs and videos. Web searches, definitions and facts.

You don't need to learn their names. Say what you want in your own words.

## She does the clicking.
art: cursor

Try this one: "open wikipedia, search for alan turing and tell me when he was born".

She shows you every step first. Say yes once, and she opens the page, types, clicks and reads you the answer.

She works websites on Mac, Windows and Linux, and apps on Mac and Windows. If something looks wrong, she stops and tells you.

## She draws.
art: paint

"Draw a fox in the snow." "Make me a logo for a surf school."

Then change it by talking: "make it night time".

She can also crop, resize and caption the photos you already have.

## She speaks yours.
art: globe

Ask in English, Spanish, French, German, Portuguese or Italian, and she answers the same way.

abre es.wikipedia.org

quelle heure est-il à Londres

wie ist das Wetter in Berlin

## How she works.
art: toolbox

Every request goes to a small model called the picker. Its one job is to choose the right tool, like a good receptionist passing on a call.

Then plain rules check the choice. If the tool doesn't match what you said, it doesn't run.

The tool does the real work. A bigger model steps in to chat, or to write code.

## Your words stay yours.
art: lock

Her models run on your own computer. What you say isn't sent to a company, kept in an account, or used to train anybody's AI.

She goes online only when the job needs it, like the weather or a web page.

The demo on her website is different: it runs in the cloud, so don't type secrets there.

## She asks first.
art: hand

Anything that writes, sends or deletes waits for your yes. Ask for a reminder and she shows you exactly what she is about to do:

Run new_reminder(call dad at 5pm)? [y/N]

Say no and nothing happens.

It is one of her 16 laws, and a version that breaks one never ships.

## She says when she doesn't know.
art: question

A wrong answer said with confidence is worse than no answer.

So she answers from things she can point to: her own docs, Wikipedia, the web, and a library that works offline.

When none of them has it, she tells you.

## Any computer will do.
art: devices

Mac, Windows, Linux, iPhone and Android.

She also lives inside Joshua Tree, an operating system written from scratch, where a tiny copy of her runs with the network switched off.

Your phone can talk to your Mac, so you can ask from the couch.

## Small, medium, large.
art: sizes

Her picker comes in three sizes, and she takes the one that fits your computer.

Small runs in 500 MB of memory. Large needs 4 GB, and picks the right tool about nine times in ten.

A guard checks for room before it loads anything, so your computer never freezes.

## Get started.
art: rocket

On a Mac, download her from turing.jaybulb.com, open the zip, then open Samantha.

On Android, there is a file to download on the same page.

In a terminal, on a Mac or Linux:

brew install nulljosh/tap/turing

Then type samantha, and say hello.

## Things to try.
art: chat

what is 15 percent of 240

how many days until new year

weather in vancouver

open python.org and tell me the latest version

which app combines pdfs

who painted the mona lisa

i had a long day

## How she learns.
art: stairs

Her models train on free computers in the cloud, from scripts anyone can read.

Each round practises on thousands of examples, then sits a sealed test it has never seen. The picker on the Mac got 94% on its last one.

A new model has to beat the old one, or it stays home.

## What's next.
art: ladder

Talking with a model that is all her own. Getting better at terminal jobs and longer pieces of code. Knowing your messages and your week.

And always asking first.

## Where she comes from.
art: tape

In 1936 Alan Turing imagined a machine that reads a long tape, one square at a time. It could work out anything a computer can.

That machine is her logo, and his name is on the project. Hers comes from Samantha in the film Her.

This book borrows its hands-on spirit from the No Starch Press computer books.

## Come say hi.
art: wave

The code is at github.com/nulljosh/turing. Tell us when something breaks, or when you wish she could do something new.

The docs folder has the deeper guides: Architecture, Training, Safety and the questions people ask.
