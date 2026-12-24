# Frontier gaps

What Claude, ChatGPT and Gemini let a person do that Samantha can't, checked against their own release notes on 2026-12-23. "Today" is what she really did when asked, with every model off. Built means there is a tool, a route, a twin on the website and a test. The aim is to do these honestly in a small assistant on your own computer, not to copy them.

## The table

| Gap | Who has it | Samantha before this | Buildable here | State |
| --- | --- | --- | --- | --- |
| Finished files: Word, PDF, slides, spreadsheets | [ChatGPT Slides and Work](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini for Mac](https://9to5google.com/2026/12/15/gemini-mac-messages-mail/) | "convert notes.md to docx" went to the unit converter | Yes, with no packages and no model | Built: `convert_file`, `make_slides` |
| Reading .pptx and .xlsx | [Gemini documents](https://gemini.google/release-notes/) | "I do not read .xlsx files" | Yes | Built, inside every document tool |
| Undo what the assistant did to a file | [Claude Code checkpoints](https://code.claude.com/docs/en/checkpointing) | Only inside `samantha code` | Yes | Built: `undo_last`, `can_undo` |
| Combine, split and make PDFs, scan pages into one | [ChatGPT document scanning](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Told you which app to use | Yes, on a Mac | Built: `join_pdfs`, `pdf_pages`, `count_pages`. The camera button is an app screen, still open |
| Exact answers and charts from a table | [ChatGPT data and interactive charts](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Needed a big local model | Yes, with no model | Built: `table_answer`, `make_chart` |
| Flashcards and quizzes from your notes | [ChatGPT flashcards](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini practice quizzes](https://gemini.google/release-notes/) | Nothing | Yes | Built: `make_flashcards`, `start_quiz` |
| Skills: teach it a routine once, run it by name | [Gemini Skills](https://gemini.google/release-notes/), [Claude Code skills](https://code.claude.com/docs/en/skills), [ChatGPT Record and Replay](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Nothing | Yes | Built: `save_routine`, `keep_steps` |
| Scheduled tasks | [ChatGPT Scheduled Tasks](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini scheduled actions](https://gemini.google/release-notes/) | One reminder at a time | Partly: only while she is open, because nothing of hers runs in the background | Built: `schedule_ask`. It answers when you next talk to her |
| Watch a page and say when it changes | [ChatGPT Scheduled page](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Nothing | Yes, when you ask or open her | Built: `watch_page`, `check_pages` |
| Search past chats, save a chat, a temporary chat | [Gemini chat search](https://gemini.google/release-notes/), [ChatGPT temporary chat](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Searched the web for "my chats" | Yes, off until you turn it on | Built: `keep_chats`, `search_chats`, `save_chat`, `temporary_chat` |
| Standing instructions | [ChatGPT custom instructions](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | Kept as a fact, used only when the words matched | Yes | Built: `add_instruction` |
| See, export and import everything it remembers | [Claude memory](https://support.claude.com/en/articles/12138966-release-notes), [Gemini import](https://gemini.google/release-notes/) | One fact at a time | Yes | Built: `list_memories`, `export_memories`, `import_memories`, `forget_everything` |
| Messages, contacts and calls | [ChatGPT Messages plugin](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini for Mac](https://9to5google.com/2026/12/15/gemini-mac-messages-mail/) | Mail only | Yes, on a Mac, always asking first | Open |
| Any day on the calendar, move and delete events | [ChatGPT iCloud Calendar](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | "On Friday" answered with today's events, which was wrong | Yes, on a Mac | Open |
| Live money rates and headlines | [ChatGPT search](https://help.openai.com/en/articles/6825453-chatgpt-release-notes) | "100 usd to cad" said it did not know the unit | Yes, from free public sources | Open |
| Search inside your files, compare two, find duplicates, tidy a folder | [Gemini for Windows folders](https://9to5google.com/2026/12/15/gemini-mac-messages-mail/) | File names only | Yes | Open |
| A document as audio | [Gemini Audio Overview](https://gemini.google/release-notes/) | Spoke 500 characters aloud | Yes: her voice reading it, not a two-person podcast | Open |
| Plan first, resume a session, your own commands in the coding agent | [Claude Code](https://code.claude.com/docs/en/overview) | Not checked yet | To check | Open |

## Not gaps she can close in code

| What they have | Why not here |
| --- | --- |
| Raw intelligence: long reasoning, big codebases, expert answers | It takes a model hundreds of times her size. She looks things up and says when she does not know. |
| Made pictures, video and music ([Gemini Omni](https://gemini.google/release-notes/), [ChatGPT Images](https://help.openai.com/en/articles/6825453-chatgpt-release-notes)) | Good image models need more memory than the 1 to 8 GB she is built for. She draws logos, paints from a photo and edits video instead. |
| Always-on agents that work while your computer is off ([ChatGPT dots](https://help.openai.com/en/articles/6825453-chatgpt-release-notes), [Gemini Spark](https://gemini.google/release-notes/)) | They run in someone's cloud. She runs on your computer and nothing of hers stays on in the background. |
| Buying things, phoning shops, linked bank and health records | They need company agreements, paid accounts and a server holding your details. |
| Shared workspaces, published sites, team accounts | There is no server and no account, on purpose. |

## Still true of what was built

- The new tools run only on your own words. Her picker was never trained on them, so looser wording can miss, and no MCP client is offered them. The next retrain should add them.
- Scheduled asks and watched pages wait until you talk to her. Only a lookup can be scheduled.
- "Stats on sales.csv" and "chart sales.csv" (no column named) still need a local model.
- The apps have no buttons for any of this yet: it is all typed or said.
