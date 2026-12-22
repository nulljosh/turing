# Joshua Tree, a Picture Book

The Joshua Tree book: what Joshua Tree is, for anyone from ten to ninety. scripts/gen_book.py turns each page below into one page of web/book/joshua-tree.html. The facts come from the Joshua Tree docs (README, WHITEPAPER, ARCHITECTURE). One idea a page, plain words, at most 80 words each.

## Joshua Trommel
art: quote

Every computer I have ever used was someone else's decisions, stacked a thousand deep, none of which I could see. I wanted one machine where I understand the whole thing.

## Meet Joshua Tree.
art: bulb

Joshua Tree is an operating system: a whole computer, built from scratch. It has its own windows, dock, fonts, sound, internet and 31 apps.

It has no Linux underneath it and no libc. Nothing else is doing the work for it.

## Built from nothing.
art: toolbox

It is written in C, with a little assembly, for 32-bit Intel PCs and for the Raspberry Pi 4.

It has its own bootloader, memory manager, filesystem, network stack, window system and typeface renderer.

## Try it in a browser.
art: stairs

Open joshuatree.heyitsmejosh.com in a browser tab. It runs live there: the same kernel, not a recording.

To run it as the real OS on a PC, write the ISO from GitHub Releases to a USB stick and boot from it.

## Your apps, in one folder.
art: stars

Every app lives in the Apps folder. Mail reads and sends email. Calendar shows the month and each day's events. Notes keeps folders and many notes.

Reminders is a to-do list you can tick off. Terminal is the same shell the machine boots into.

## Games and fun.
art: stars

Minesweeper is there. So is Conway's Life on a torus, Hamurapi (the 1968 game Hamurabi, rebuilt with a living city) and Keyrate, a typing test.

## Ask Samantha.
art: question

Samantha is the assistant inside. Ask her a question, or ask her to open an app.

She answers from Turing, Joshua's own model, through a small relay on his Mac. There is no cloud API key.

## Accounts and locking.
art: lock

Add a user in Settings and the password is salted and hashed. It is never stored in the clear.

With an account, Lock Screen in the tree-logo menu locks the machine, the same way a reboot does.

## Not done yet.
art: cloud

On a PC it uses wired networking. On the Raspberry Pi it joins Wi-Fi itself, and a Bluetooth mouse is being added.

Many windows at once on the Pi are not done yet.

## Who made it.
art: heart

Joshua Trommel is building it. It is licensed Apache License 2.0. The code is free and open source on GitHub at github.com/nulljosh/joshuatree.
