"""Does Samantha's regex router recognize single-step commands correctly?

Every command has one right action. act() is a regex router, instant and
exact, not a model. This measures: for each input, WHICH tool fired, and
with WHAT argument. Mock every tool so nothing real runs. Track which tool
each case fired and what argument it got, then compare against expectations.
Failures here reveal commands that miswire or fall through to agent when
they should not.

Run: ./.venv/bin/python eval/actions.py [--verbose] [--min N]
"""
import os
import sys

os.environ["SAMANTHA_HEADLESS"] = "1"

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "app"))
import tools


# (command, expected_tool_or_None, expected_arg_substring_or_None)
CASES = [
    # the newer families (app/tools_more.py)
    ("undo that", "undo_last", None),
    ("undo the last move", "undo_last", None),
    ("when i say wrap up, flip a coin; roll a die", "save_routine", "wrap up\tflip a coin; roll a die"),
    ("save that as a routine called tidy", "keep_steps", "tidy"),
    ("list my routines", "list_routines", None),
    ("forget the wrap up routine", "forget_routine", "wrap up"),
    ("every weekday at 8am, what's the weather", "schedule_ask", "every weekday at 8am"),
    ("what's scheduled", "list_schedule", None),
    ("cancel scheduled task 1", "cancel_schedule", "1"),
    ("keep my chats", "keep_chats", "on"),
    ("stop keeping my chats", "keep_chats", "off"),
    ("search my chats for the wifi password", "search_chats", "the wifi password"),
    ("what did we talk about yesterday", "chats_on", "yesterday"),
    ("start a temporary chat", "temporary_chat", "on"),
    ("save this chat", "save_chat", None),
    ("delete my chats", "delete_chats", None),
    ("from now on, answer in one sentence", "add_instruction", "answer in one sentence"),
    ("call me Sam", "add_instruction", "call me Sam"),
    ("what are my instructions", "list_instructions", None),
    ("forget my instructions", "forget_instructions", None),
    ("what do you remember about me", "list_memories", None),
    ("forget everything", "forget_everything", None),
    ("export my memories", "export_memories", None),
    ("import memories from ~/other-ai.txt", "import_memories", "~/other-ai.txt"),
    ("watch example.com for sold out", "watch_page", "example.com\tsold out"),
    ("check my watched pages", "check_pages", None),
    ("what pages are you watching", "list_watched", None),
    ("stop watching example.com", "stop_watching", "example.com"),
    ("make flashcards from ~/bio.md", "make_flashcards", "~/bio.md"),
    ("quiz me on ~/bio.md", "start_quiz", "~/bio.md"),
    ("what can you undo", "can_undo", None),
    ("convert ~/notes.md to docx", "convert_file", "~/notes.md\tdocx"),
    ("turn ~/notes.md into a word document", "convert_file", "word document"),
    ("make a spreadsheet from ~/sales.csv", "convert_file", "~/sales.csv\tspreadsheet"),
    ("convert ~/sales.csv to json", "convert_file", "~/sales.csv\tjson"),
    ("make a presentation about whales", "make_slides", "whales"),
    ("combine ~/a.pdf and ~/b.pdf", "join_pdfs", "~/b.pdf"),
    ("turn ~/Desktop/receipt.jpg into a pdf", "join_pdfs", "receipt.jpg"),
    ("combine all the pictures in ~/Scans into a pdf", "join_pdfs", "~/Scans"),
    ("extract pages 2 to 5 of ~/report.pdf", "pdf_pages", "~/report.pdf\t2 to 5"),
    ("get the first 3 pages of ~/report.pdf", "pdf_pages", "first 3"),
    ("how many pages does ~/report.pdf have", "count_pages", "~/report.pdf"),
    ("compare ~/a.txt and ~/b.txt", "compare_files", "~/a.txt\t~/b.txt"),
    ("find duplicates in my downloads", "find_duplicates", "downloads"),
    ("search my documents for passport", "search_files", "passport\tdocuments"),
    ("which files in ~/Desktop mention rent", "search_files", "rent\t~/Desktop"),
    ("compress ~/Photos with pith", "pith_file", "~/Photos"),
    ("unpack ~/Photos.pith", "unpith_file", "~/Photos.pith"),
    ("if it's 3pm in vancouver what time is it in tokyo?", "convert_time", "3pm vancouver to tokyo"),
    ("what time is it in tokyo when it's 3pm in vancouver", "convert_time", "3pm vancouver to tokyo"),
    ("what's happening in the news?", "headlines", ""),
    ("technology headlines", "headlines", "technology"),
    ("will it rain tomorrow?", "forecast", "tomorrow"),
    ("what's the weather in paris tomorrow?", "forecast", "tomorrow in paris"),
    ("what's the news about ukraine?", "headlines", "ukraine"),
    ("when is easter 2027?", "days_until", "easter 2027"),
    ("what's the weather this week in paris", "forecast", "days in paris"),
    ("chart amount by month in ~/bank.csv", "make_chart", "by month"),
    ("bar chart of tea 3, coffee 5 and water 9", "make_chart", "tea 3"),
    ("total amount by category in ~/bank.csv", "table_answer", "by category"),
    ("what's the average amount in ~/bank.csv where status is paid", "table_answer", "where status is paid"),
    ("top 5 by price in ~/sales.csv", "table_answer", "top 5"),
    ("how many rows in ~/sales.csv", "table_answer", "~/sales.csv"),
    ("what columns are in ~/sales.csv", "table_answer", "columns"),
    ("define serendipity", "define_word", "serendipity"),
    ("look up laconic in the dictionary", "define_word", "laconic"),
    ("what is the definition of ephemeral", "define_word", "ephemeral"),
    # opening apps
    ("pull up the terminal app", "open_app", "terminal"),
    ("what is itunes", "about_app", "itunes"),
    ("what happened to iphoto", "about_app", "iphoto"),
    ("which app do i use to combine pdfs", "app_to_use", "combine pdfs"),
    ("how do i record my screen on my mac", "app_to_use", "record my screen"),
    ("open chrome", "open_app", "chrome"),
    ("launch safari", "open_app", "safari"),
    ("start pixelmator", "open_app", "pixelmator"),
    ("make me a logo for turing", "make_logo", "turing"),
    ("make me a complex logo for a surf school", "make_logo", "complex a surf school"),
    ("make me an original wordless logo for turing", "make_logo", "original wordless turing"),
    ("design an abstract icon for a bakery", "make_logo", "abstract a bakery"),

    # opening sites
    ("go to hacker news", "open_url", "hacker news"),
    ("visit github.com", "open_url", "github.com"),
    ("pull up reddit", "open_url", "reddit"),
    ("browse to youtube", "open_url", "youtube"),
    ("open x.com", "open_url", "x.com"),

    # search
    ("search for mlx lora", "web_search", "mlx"),
    ("google best pizza vancouver", "web_search", "pizza"),
    ("look up qwen3", "web_search", "qwen3"),
    ("search google for mlx lora", "web_search", "mlx lora"),
    ("google search for dogs", "web_search", "dogs"),
    ("search youtube for lofi hip hop", "open_url", "youtube.com/results?search_query=lofi+hip+hop"),
    ("go to youtube and search lofi", "open_url", "youtube.com/results?search_query=lofi"),
    ("search wireless mice on amazon", "open_url", "amazon.com/s?k=wireless+mice"),
    ("directions to stanley park", "open_url", "maps/dir/?api=1&destination=stanley+park"),
    ("get me directions from the airport to stanley park", "open_url", "destination=stanley+park&origin=the+airport"),
    ("show me directions to stanley park from the airport", "open_url", "destination=stanley+park&origin=the+airport"),
    ("show me stanley park on the map", "open_url", "maps/search/stanley+park"),
    ("where is lisbon on a map", "open_url", "maps/search/lisbon"),
    ("find coffee near me", "open_url", "maps/search/coffee+near+me"),
    ("whats the weather", "weather", None),
    ("look up the weather in vancouver", "weather", "vancouver"),
    ("what tabs do i have open", "list_tabs", None),

    ("read github.com/nulljosh/turing", "read_page", "github.com/nulljosh/turing"),
    ("what does news.ycombinator.com say", "read_page", "news.ycombinator.com"),
    ("read the file ~/notes.txt", "read_file", "notes.txt"),

    ("what is 100 days from now", "date_math", "100 days from"),
    ("what time is 3pm pst in tokyo", "convert_time", "3pm pst in tokyo"),
    ("ask claude why is the sky blue", "ask_llm", "claude\twhy is the sky blue"),
    ("log me into gmail", None, None),
    ("log into gmail and check my email", None, None),
    ("walk me through checkout", None, None),
    ("research the history of the printing press", "research", "the history of the printing press"),
    ("save that", "save_research", ""),
    ("save it to ~/Desktop/notes.md", "save_research", "~/Desktop/notes.md"),
    ("draft an email about the v3.1 release", "write_document", "the v3.1 release"),
    ("write a doc about the roadmap", "write_document", "the roadmap"),
    ("draft me a file for the meeting notes", "write_document", "the meeting notes"),
    ("write a note about the meeting", "new_note", "about the meeting"),  # "note" stays with new_note, never write_document
    ("do some research on kinship", "research", "kinship"),
    ("deep dive into mitochondria", "research", "mitochondria"),
    ("write me a brief on the silk road", "research", "the silk road"),
    ("stats on sales.csv", "run_code", "sales.csv"),
    ("average of the price column in sales.csv", "run_code", "sales.csv"),
    ("chart sales.csv", "run_code", "sales.csv"),
    ("plot column price of sales.csv", "run_code", "sales.csv"),
    ("look at my screen", "see_screen", ""),
    ("look at my screen and tell me what's wrong with this chart", "see_screen", "tell me what's wrong with this chart"),
    ("what do you see", "see_screen", ""),
    ("what's in ~/Desktop/cat.png", "see_image", "\t~/Desktop/cat.png"),
    ("look at ~/Pictures/trip.jpg and tell me where this is", "see_image", "tell me where this is\t~/Pictures/trip.jpg"),
    ("what's on my screen", "read_screen", ""),
    ("click Sign in", "click_text", "Sign in"),
    ("click on the Submit button", "click_text", "Submit"),
    ("tap \"Next\"", "click_text", "Next"),
    ("press return", "press_key", "return"),
    ("hit the tab key", "press_key", "tab"),
    ("press Continue", "click_text", "Continue"),
    ("type hello world", "type_text", "hello world"),
    ("claude, explain monads simply", "ask_llm", "claude\texplain monads simply"),
    ("have claude write a haiku about turing", "ask_llm", "claude\twrite a haiku about turing"),
    ("ask qwen what is a monad", "ask_llm", "qwen\twhat is a monad"),
    ("ask llama3.1:8b to name three rivers", "ask_llm", "llama3.1:8b\tname three rivers"),
    ("ask an llm why the sky is blue", "ask_llm", "an llm\twhy the sky is blue"),
    ("gemma, what is 2 to the 10th", "ask_llm", "gemma\twhat is 2 to the 10th"),
    ("convert 3pm pst to tokyo", "convert_time", "3pm pst to tokyo"),
    ("15:30 london to new york", "convert_time", "15:30 london to new york"),
    ("convert 5 km to miles", "convert_units", "5 km to miles"),
    ("what day of the week was july 4 1976", "date_math", "weekday july 4 1976"),
    ("how many days between 2026-01-01 and christmas", "date_math", "between 2026-01-01 and christmas"),
    ("3 weeks ago", "date_math", "3 weeks ago"),

    # photos, exact, no model needed
    ("make ~/Desktop/cat.png black and white", "grayscale_image", "~/Desktop/cat.png"),
    ("remove the background from ~/Desktop/cat.jpg", "remove_background", "~/Desktop/cat.jpg"),
    ("rotate the photo ~/a.png by 180", "rotate_image", "~/a.png by 180"),
    ("flip ~/a.png vertically", "flip_image", "~/a.png vertical"),
    ("resize ~/a.png to 500", "resize_image", "~/a.png to 500"),
    ("convert ~/a.png to jpg", "convert_image", "~/a.png to jpg"),
    ("crop ~/a.png to a square", "crop_square", "~/a.png"),
    ("upscale ~/a.heic", "upscale_image", "~/a.heic"),

    # tab
    ("what's in my current tab", "current_tab", None),
    ("what's on my tab", "current_tab", None),

    # screenshot
    ("take a screenshot", "screenshot", None),
    ("grab a screenshot", "screenshot", None),

    # clipboard
    ("what's on my clipboard", "clipboard", None),
    ("read my clipboard", "clipboard", None),

    # volume
    ("volume 30", "set_volume", "30"),
    ("set the volume to 50", "set_volume", "50"),
    ("mute", "set_volume", "0"),

    # battery
    ("how's my battery", "battery", None),
    ("battery level", "battery", None),
    ("what's my battery", "battery", None),

    # say
    ("say hello there", "say", "hello"),
    ("say test", "say", "test"),

    # files
    ("list the files in ~/Documents", "list_dir", "Documents"),
    ("show me the folder in ~/Desktop", "list_dir", "Desktop"),
    ("read the file ~/notes.txt", "read_file", "notes.txt"),
    ("show me the file ~/test.md", "read_file", "test.md"),

    # chrome + open url combined
    ("open chrome and go to youtube", "open_url", "youtube"),
    ("launch chrome then visit github.com", None, None),

    # negative cases: plain questions (should return None)
    ("what is turing", None, None),
    ("who is steve jobs", None, None),
    ("what is 17*23", None, None),
    ("what is the capital of japan", None, None),

    # negative cases: multi-step (agent work, not action)
    ("open chrome and poke around hacker news", None, None),
    ("go to github then tell me what tab is open", None, None),
    ("open pixelmator and read my clipboard", None, None),
    ("search for mlx lora and summarize", None, None),
    ("Summarize what Turing is in one sentence.", None, None),
    # 2026-09-20: how a person actually asks. 10 of these 16 missed before
    # tools._bare() stripped the politeness, and two fired the wrong tool.
    ("can you open chrome", "open_app", "chrome"),
    ("please open safari", "open_app", "safari"),
    ("open up spotify for me", "open_app", "spotify"),
    ("turn the volume down to 20", "set_volume", "20"),
    ("turn it up to 80", "set_volume", "80"),
    ("what's my battery at", "battery", None),
    ("how much battery do i have", "battery", None),
    ("take a screenshot please", "screenshot", None),
    ("show me what's on my clipboard", "clipboard", None),
    ("hey open github", "open_url", "github"),
    ("i want to go to youtube", "open_url", "youtube"),
    ("could you search for mlx lora", "web_search", "mlx lora"),
    # a phrase that is no app is something to look for, never a fake app name
    ("open the turing repo on github", "open_url", "turing repo"),
    ("can you tell me who alan turing was", None, None),
    # 2026-09-21: music and personal tools
    ("play some music", "music", "play"),
    ("pause the music", "music", "pause"),
    ("skip this song", "music", "next"),
    ("can you skip", "music", "next"),
    ("what's playing", "music", "playing"),
    ("what song is this", "music", "playing"),
    ("shuffle my music", "music", "shuffle"),
    ("turn off shuffle", "music", "shuffle off"),
    ("repeat this song", "music", "repeat"),
    ("stop repeating this song", "music", "repeat off"),
    ("play the song hello by adele", "music", "song\thello by adele"),
    ("play something by adele", "music", "artist\tadele"),
    ("play my workout playlist","music", "playlist\tworkout"),
    ("play the playlist called road trip", "music", "playlist\troad trip"),
    ("play the playlist", None, None),
    ("what's the weather", "weather", None),
    ("how's the weather in tokyo", "weather", "tokyo"),
    ("what's the weather in paris today", "weather", "paris"),
    ("weather in new york right now", "weather", "new york"),
    ("weather", "weather", None),
    ("set a timer for 5 minutes", "timer", "5"),
    ("set a 10 minute timer", "timer", "10"),
    ("timer 30 seconds", "timer", "0.5"),
    ("remind me to call mom", "new_reminder", "call mom"),
    ("add a reminder to buy milk", "new_reminder", "buy milk"),
    ("take a note buy milk", "new_note", "buy milk"),
    ("make a note that says the door code is 4417", "new_note", "door code"),
    ("what's on my calendar today", "calendar_today", None),
    ("what do i have today", "calendar_today", None),
    ("unread mail", "unread_mail", ""),
    ("do i have any new email", "unread_mail", ""),
    ("anything from the bank in my mail today", "unread_mail", "the bank"),
    ("email from amazon", "unread_mail", "amazon"),
    ("what needs my attention", "needs_attention", None),
    ("what needs me", "needs_attention", None),
    ("good morning", "morning_brief", None),
    ("morning brief", "morning_brief", None),
    ("am i free", "free_when", None),
    ("am i free thursday afternoon", "free_when", "thursday afternoon"),
    ("when am i free this week", "free_when", "this week"),
    ("do i have time thursday afternoon", "free_when", "thursday afternoon"),
    ("transcribe the video ~/Desktop/clip.mp4", "transcribe_video", "~/Desktop/clip.mp4"),
    ("summarize ~/Desktop/report.pdf", "summarize", "~/Desktop/report.pdf"),
    ("summarize this page", "summarize", ""),
    ("summarize my unread mail", "summarize", "mail"),
    ("summarize https://example.com/post", "summarize", "https://example.com/post"),
    ("summarize what turing is in one sentence", None, None),
    ("translate good morning to french", "translate", "good morning\tfrench"),
    ("translate the page github.com into spanish", "translate", "github.com\tspanish"),
    ("how do you say thank you in japanese", "translate", "thank you\tjapanese"),
    ("translate 5 km to miles", None, None),
    ("find report.pdf", "find_file", "report.pdf"),
    ("where is my resume.docx", "find_file", "resume.docx"),
    ("what's in my downloads", "recent_downloads", None),
    ("what did i just download", "recent_downloads", None),
    ("how big is ~/Documents", "folder_size", "~/Documents"),
    ("find milk in document ~/notes.pdf", "find_in_document", "milk"),
    ("find sign in on my screen", "read_screen", "sign in"),
    ("move ~/Desktop/a.txt to ~/Documents", "move_file", "~/Desktop/a.txt\t~/Documents"),
    ("copy the file ~/Desktop/a.txt into ~/Documents", "copy_file", "~/Desktop/a.txt\t~/Documents"),
    ("rename ~/Desktop/a.txt to b.txt", "rename_file", "~/Desktop/a.txt\tb.txt"),
    ("download https://example.com/a.pdf", "download_file", "https://example.com/a.pdf"),
    ("what is in ~/Documents/scene.blend", "blender_info", "~/Documents/scene.blend"),
    ("render ~/Documents/scene.blend", "render_blend", "~/Documents/scene.blend"),
    ("convert ~/Documents/model.glb to obj", "convert_3d", "~/Documents/model.glb\tobj"),
    ("make a cube at ~/Documents/box.glb", "make_3d", "cube\t~/Documents/box.glb"),
    ("make 3d text Turing at ~/Documents/logo.glb", "text_3d", "Turing\t~/Documents/logo.glb"),
    ("make a symbol for a surf school", "make_symbol", "a surf school"),
    ("make a wordmark for Wavecrest, a surf school", "make_wordmark", "Wavecrest, a surf school"),
    ("make an avatar for Alex", "make_avatar", "Alex"),
    ("how long is ~/Movies/a.mp4", "video_info", "~/Movies/a.mp4"),
    ("check ~/Sites/index.html", "check_page", "~/Sites/index.html"),
    ("why is ~/room.html black", "check_page", "~/room.html"),
    ("trim ~/Movies/a.mp4 from 0:10 to 0:25", "trim_video", "~/Movies/a.mp4\t0:10\t0:25"),
    ("make ~/Movies/a.mp4 vertical", "vertical_video", "~/Movies/a.mp4"),
    ("trim ~/Music/a.mp3 from 0:10 to 0:25", "trim_audio", "~/Music/a.mp3\t0:10\t0:25"),
    ("extract the audio from ~/Movies/a.mp4", "extract_audio", "~/Movies/a.mp4\tmp3"),
    ("mute ~/Movies/a.mp4", "mute_video", "~/Movies/a.mp4"),
    ("make a gif of ~/Movies/a.mp4 from 0:10 to 0:15", "make_gif", "~/Movies/a.mp4\t0:10\t0:15"),
    ("speed up ~/Movies/a.mp4 2x", "speed_video", "~/Movies/a.mp4\t2x"),
    ("remove 0:10 to 0:15 from ~/Movies/a.mp4", "cut_out_video", "~/Movies/a.mp4\t0:10\t0:15"),
    ("join ~/Movies/a.mp4 and ~/Movies/b.mp4", "join_videos", "~/Movies/a.mp4\t~/Movies/b.mp4"),
    ("add captions to ~/Movies/a.mp4", "caption_video", "~/Movies/a.mp4"),
    ("compress ~/Movies/a.mp4", "compress_video", "~/Movies/a.mp4"),
    ("grab a still from ~/Movies/a.mp4 at 0:12", "still_frame", "~/Movies/a.mp4\t0:12"),
    ("save a frame of my ~/Movies/a.mov", "still_frame", "~/Movies/a.mov"),
    ("add ~/Music/song.mp3 to ~/Movies/a.mp4", "add_music", "~/Movies/a.mp4\t~/Music/song.mp3"),
    ("add music to ~/Movies/a.mp4 using ~/Music/song.m4a", "add_music", "~/Movies/a.mp4\t~/Music/song.m4a"),
    ("make my ~/Movies/a.mov smaller", "compress_video", "~/Movies/a.mov"),
    ("add subtitles from ~/Movies/a.srt to ~/Movies/a.mp4", "caption_video", "~/Movies/a.mp4\t~/Movies/a.srt"),
    ("zip ~/Desktop/photos", "zip_file", "~/Desktop/photos"),
    ("unzip ~/Downloads/a.zip", "unzip_file", "~/Downloads/a.zip"),
    ("trash ~/Desktop/a.txt", "trash_file", "~/Desktop/a.txt"),
    ("delete the file ~/Desktop/a.txt", "trash_file", "~/Desktop/a.txt"),
    ("move on to the next song", None, None),
    ("delete my account", None, None),

    # the organizer family: reminders, calendar and notes past what tools_apps.py already covers
    ("what are my reminders", "list_reminders", ""),
    ("list my reminders", "list_reminders", ""),
    ("complete the reminder to buy milk", "complete_reminder", "buy milk"),
    ("mark buy milk as done", "complete_reminder", "buy milk"),
    ("add lunch with sam to my calendar tomorrow at noon", "add_event", "lunch with sam"),
    ("put dentist on friday at 3pm on my calendar", "add_event", "dentist"),
    ("what's on my calendar tomorrow", "calendar_tomorrow", None),
    ("my calendar for tomorrow", "calendar_tomorrow", None),
    ("search notes for eggs", "search_notes", "eggs"),
    ("find eggs in my notes", "search_notes", "eggs"),
    ("add eggs to my shopping note", "append_note", "eggs"),
    ("append call bob to the note todo", "append_note", "call bob"),

    # the system family: dark mode, running apps, quit, do not disturb, bluetooth
    ("turn on dark mode", "dark_mode", "on"),
    ("dark mode off", "dark_mode", "off"),
    ("toggle dark mode", "dark_mode", "toggle"),
    ("switch to light mode", "dark_mode", "off"),
    ("what apps are running", "running_apps", ""),
    ("list open apps", "running_apps", ""),
    ("quit spotify", "quit_app", "spotify"),
    ("i want to kill myself", None, None),
    ("kill my boss", None, None),
    ("my kid swallowed a battery", None, None),
    ("explain photosynthesis", None, None),
    ("make a shortcut that says good morning", "make_shortcut", "make a shortcut that says good morning"),
    ("keep my memory in icloud", "keep_memory", "icloud"),
    ("keep my memory on this mac", "keep_memory", "mac"),
    ("close the app slack", "quit_app", "slack"),
    ("turn on do not disturb", "do_not_disturb", "on"),
    ("turn off focus", "do_not_disturb", "off"),
    ("turn on bluetooth", "set_bluetooth", "on"),
    ("turn off bluetooth", "set_bluetooth", "off"),
    ("bluetooth status", "bluetooth_status", ""),
    ("is bluetooth on", "bluetooth_status", ""),
    # these must still route where they always did, not get stolen by the new system family
    ("close the github tab", "close_tab", "github"),
    ("open spotify", "open_app", "spotify"),
    ("set the volume to 30", "set_volume", "30"),

    # the dev family: git status, recent commits, run tests, open prs, open in the editor
    ("git status", "git_status", ""),
    ("git status of nimble", "git_status", "nimble"),
    ("what changed in turing", "git_status", "turing"),
    ("recent commits", "recent_commits", ""),
    ("last commits in cadence", "recent_commits", "cadence"),
    ("run the tests", "run_tests", ""),
    ("run turing's tests", "run_tests", "turing"),
    ("open prs", "open_prs", ""),
    ("any open pull requests on sidewise", "open_prs", "sidewise"),
    ("pretty print {\"a\": 1}", "json_pretty", "{\"a\": 1}"),
    ("how many words are in ~/Documents/essay.md?", "word_count", "~/Documents/essay.md"),
    ("5 feet in cm", "convert_units", "5 feet in cm"),
    ("how many ounces in a pound", "convert_units", "how many ounces in a pound"),
    ("how many km is 26.2 miles", "convert_units", "26.2 miles to km"),
    ("what's the square root of 16", "calculate", "square root of 16"),
    ("what's the date in 30 days", "date_math", "30 days from now"),
    ("what was the date 10 days ago", "date_math", "10 days ago"),
    ("how many letters in mississippi", "word_count", "mississippi"),
    ("roll two dice", "roll_dice", "2d6"),
    ("flip 3 coins", "flip_coin", "3"),
    ("what does ... --- ... mean in morse", "morse_code", "... --- ..."),
    (".... .. / - .... . .-. .", "morse_code", ".... .. / - .... . .-. ."),
    ("... --- ...", "morse_code", "... --- ..."),
    ("how many km in a light year", "convert_units", "how many km in a light year"),
    ("joshua tree status", "jt_status", ""),
    ("how is joshua tree doing?", "jt_status", ""),
    ("boot joshua tree", "jt_boot", ""),
    ("fire up jt headless", "jt_boot", ""),
    ("stop joshua tree", "jt_stop", ""),
    ("shut down joshua tree", "jt_stop", ""),
    ("what did joshua tree say", "jt_log", ""),
    ("jt log", "jt_log", ""),
    ("type ls into joshua tree", "jt_type", "ls"),
    ("type make run into jt and press enter", "jt_type", "make run\n"),
    ("press enter in joshua tree", "jt_type", "\n"),
    ("screenshot joshua tree", "jt_screenshot", ""),
    ("what's on joshua tree's screen?", "jt_screenshot", ""),
    ("what is joshua tree showing", "jt_look", ""),
    ("look at joshua tree", "jt_look", ""),
    ("open turing in the editor", "open_in_editor", "turing"),
    ("open the nimble repo in vs code", "open_in_editor", "nimble"),
    # these must still route where they always did, not get stolen by the new dev family
    ("open chrome", "open_app", "chrome"),
    ("run shortcut morning", "run_shortcut", "morning"),
    ("what apps are running", "running_apps", ""),

    ("summarize github.com", "summarize", "github.com"),
    # her character: voice and look
    ("what voices do you have", "list_voices", None),
    ("list your voices", "list_voices", None),
    ("change your voice to george", "set_voice", "george"),
    ("switch your voice to Sarah", "set_voice", "Sarah"),
    ("change your look: ginger with glasses", "restyle", "ginger with glasses"),
    ("make yourself a redhead in a green sweater", "restyle", "a redhead in a green sweater"),
    ("keep that look", "keep_look", None),
    # these look like the new commands and are not
    ("what is the weather system on jupiter", None, None),
    ("what is music theory", None, None),
    ("who plays the next james bond", None, None),
]


def main():
    """Test the regex action router against known commands and expected tool firings."""
    verbose = "--verbose" in sys.argv
    minimum = None
    for i, arg in enumerate(sys.argv):
        if arg == "--min" and i + 1 < len(sys.argv):
            minimum = int(sys.argv[i + 1])

    # Mock all tools. Each returns a recorder appended to this list.
    calls = []

    def make_recorder(name):
        """Create a mock tool that records when it was called."""
        def recorder(*args, **kwargs):
            """Record this mock tool call and return ok."""
            calls.append((name, args, kwargs))
            return "ok"
        return recorder

    original_tools = {}
    for tool_name in tools.TOOLS:
        original_tools[tool_name] = getattr(tools, tool_name)
        setattr(tools, tool_name, make_recorder(tool_name))

    passed = 0
    failed = 0
    failures = []

    for cmd, expected_tool, expected_arg in CASES:
        calls.clear()
        result = tools.act(cmd)

        if expected_tool is None:
            # Expect None (no action matched, or multi-step)
            if result is None and not calls:
                status = "PASS"
                passed += 1
            else:
                status = "FAIL"
                failed += 1
                what_fired = calls[0][0] if calls else "None"
                failures.append((cmd, expected_tool, what_fired))
        else:
            # Expect a specific tool to fire
            if not calls:
                status = "FAIL"
                failed += 1
                failures.append((cmd, expected_tool, "None"))
            else:
                tool_name, args, kwargs = calls[0]
                if tool_name == expected_tool:
                    # Check if expected_arg is in the arguments
                    if expected_arg is None:
                        status = "PASS"
                        passed += 1
                    else:
                        combined_args = " ".join(str(a) for a in args) + " " + " ".join(str(v) for v in kwargs.values())
                        if expected_arg.lower() in combined_args.lower():
                            status = "PASS"
                            passed += 1
                        else:
                            status = "FAIL"
                            failed += 1
                            failures.append((cmd, expected_tool, tool_name))
                else:
                    status = "FAIL"
                    failed += 1
                    failures.append((cmd, expected_tool, tool_name))

        if verbose or status == "FAIL":
            print(f"[{status}] {cmd}")
            if calls:
                tool_name, args, kwargs = calls[0]
                print(f"        fired: {tool_name}({args})")

    # Restore original tools
    for tool_name, original in original_tools.items():
        setattr(tools, tool_name, original)

    total = len(CASES)
    print(f"\n{passed}/{total} passed")

    if failures:
        print("\nFailing commands:")
        for cmd, expected, actual in failures:
            print(f"  {cmd!r}")
            print(f"    expected: {expected}, got: {actual}")

    if minimum is not None and passed < minimum:
        print(f"REGRESSION: {passed} passed is below the required minimum {minimum}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
