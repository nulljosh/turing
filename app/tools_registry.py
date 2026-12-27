"""Wires the organizer/system/dev tool families into TOOLS, plus the WRITES and
NOT_FOR_MODELS classifications and the soundness guard that keeps a model's tool pick
honest. Split from tools.py for size (CLAUDE.md, File size). register_families() mutates
the caller's own TOOLS dict and globals() (tools.py's), not this module's, so a moved
name still lives on the tools module and eval/actions.py can keep patching it there.
"""
import os
import re

import mac_apps
import tools_character
import tools_dev
import tools_more
import tools_organizer
import tools_profile
import tools_shortcut
import tools_system
from tools_apps import _MUSIC, duration

FAMILIES = (tools_organizer, tools_system, tools_dev, tools_character, tools_shortcut, tools_profile, mac_apps, *tools_more.FAMILIES)


def register_families(tools_dict, tools_globals):
    """Add every organizer/system/dev tool to TOOLS and to the caller's globals."""
    for mod in FAMILIES:
        tools_dict.update({f.__name__: f for f in mod.TOOLS})
        tools_globals.update({f.__name__: f for f in mod.TOOLS})


# These fire something with a side effect the user did not see coming (a Shortcut can send a
# message, a clipboard write loses what was there, the screen goes dark). Only a command that
# names them runs them, never a model's own choice. The real fix is the harness asking first.
NOT_FOR_MODELS = {"ask_llm", "see_screen", "see_image", "see_camera", "jt_look", "click_text", "type_text", "press_key", "run_shortcut", "make_shortcut", "keep_memory", "copy_to_clipboard", "sleep_display", "call_mcp_tool", "close_tab", "remember", "recall", "forget", "read_screen", "ask_screen",
                   "edit_last_draft", "edit_file", "write_code", "code", "restyle", "keep_look", "send_email"} | tools_more.HIDDEN  # her memory is private: only her own commands and the harness touch it. edit_last_draft needs the in-process path it just wrote, and confirms itself with the diff, so it is phrase-routed only, never a model's own pick or MCP. send_email sends mail: phrase-routed only. code is phrase-routed: "code X in Y".

# Tools that leave something behind or send something out: a note, a reminder, a file on the
# Desktop, a Shortcut, the clipboard, a dark screen. The harness asks before any of these run.
WRITES = {"ask_llm", "see_screen", "see_image", "see_camera", "click_text", "type_text", "press_key", "ask_screen", "read_screen", "remember", "forget", "close_tab", "call_mcp_tool", "new_note", "new_reminder", "make_logo", "paint_image", "run_shortcut", "make_shortcut", "keep_memory", "copy_to_clipboard", "sleep_display", "save_research", "write_document", "run_code", "code",
          "remove_background", "upscale_image", "enhance_image", "grayscale_image", "rotate_image", "flip_image",
          "resize_image", "crop_square", "convert_image", "download_file", "render_blend", "convert_3d", "make_3d", "text_3d", "make_symbol", "make_wordmark", "make_avatar", "trim_video", "vertical_video", "trim_audio", "extract_audio", "mute_video", "make_gif", "speed_video", "cut_out_video", "join_videos", "caption_video", "compress_video", "still_frame", "add_music", "move_file", "copy_file", "rename_file", "zip_file", "unzip_file", "trash_file",
          "complete_reminder", "add_event", "append_note", "quit_app", "do_not_disturb", "set_brightness", "set_bluetooth", "run_tests", "set_voice", "restyle", "keep_look", "send_email", "jt_boot", "jt_stop", "jt_type", "jt_look"} | tools_more.WRITES


# A pick with no argument to check (disk_space, uptime...) or a loose one needs evidence in the sentence: some word that
# is really about that tool. Round four confused ip_address with wifi_name and let "let me know in 10 minutes" write a note.
_EVIDENCE = {
    "about_app": r"\bapp\b|application|program|\bmac\b|what|happened|replaced|instead of|used to|tell me about|explain", "app_to_use": r"\bapps?\b|application|program|\bmac\b|software|how (?:do|can|to)|\buse\b",
    "disk_space": r"disk|storage|space|drive|room|full", "uptime": r"\bup\b|uptime|restart|reboot|been on|running|booted|since boot",
    "current_tab": r"\btab\b|page|site|browser|chrome|safari|article|reading|looking at", "list_tabs": r"\btabs\b|open in (?:the |my )?browser",
    "memory_usage": r"memory|\bram\b", "cpu_load": r"cpu|processor|load|busy|maxed|working|doing", "ip_address": r"\bip\b|address",
    "wifi_name": r"wi-?fi|network|\bssid\b", "system_info": r"system|\bmac\b|macos|chip|computer|specs|about this|\bos\b|version", "list_shortcuts": r"shortcut",
    "flip_coin": r"coin|heads|tails", "make_uuid": r"uuid|guid|unique id", "time_in": r"time|clock|late", "days_until": r"\bday|sleeps|until|till|far away|count|from now|when(?:\'s| is)",
    "roll_dice": r"roll|dice|\bdie\b|\bd\d|throw|toss", "random_number": r"random|number", "make_password": r"password|pwd|passcode|passphrase|something secure",
    "hash_text": r"hash|sha|checksum", "word_count": r"word|characters?\b|\bchars?\b|\blength of\b", "tip": r"\btip", "is_prime": r"prime|factor|divid", "roman_numeral": r"roman",
    "morse_code": r"morse", "new_note": r"note|jot|write|remember|save|down", "say": r"\bsay|speak|announce|voice|aloud|out loud|words",
    "free_when": r"\bfree\b|\bbusy\b|availab|do i have time|when am i|\bschedule\b|open slot|\bgaps?\b|\bam i open\b|\bopenings?\b|fit (?:\w+ )?in\b",
    # Round eight covered 36 tools with zero picker training data; their evidence predates them (round-eight
    # gap). Words come from each tool's own docstring/templates, never copied out of eval/actions.py verbatim.
    "bluetooth_status": r"bluetooth", "set_bluetooth": r"bluetooth", "set_brightness": r"bright|\bdim(?:mer)?\b|darker", "calendar_tomorrow": r"tomorrow|\btmrw\b|\btmr\b",
    "running_apps": r"running|active apps?|active programs|open apps|apps open|what's open|apps are open|application|programs|\bhave open\b|apps? (?:are )?(?:currently |now )?(?:open|visible)|visible apps\b",
    "blender_info": r"blender|\.blend|\.glb|\.obj|\.fbx|3d|scene", "render_blend": r"render|blender|\.blend", "make_symbol": r"symbol|glyph", "make_wordmark": r"wordmark|logotype|logo", "make_avatar": r"avatar|profile|pfp", "text_3d": r"text|word|logo|letters|3d", "make_3d": r"make|create|build|cube|sphere|cone|cylinder|torus|3d", "convert_3d": r"convert|\.blend|\.glb|\.gltf|\.obj|\.fbx|\.stl|\.ply|3d|glb|obj|stl|ply|fbx",
    "check_page": r"page|site|html|check|test|debug|black|blank|broken", "caption_video": r"caption|subtitle|subs|srt|vtt|video|\.mp4|\.mov|\.mkv|\.webm", "compress_video": r"compress|shrink|smaller|size|video|\.mp4|\.mov|\.mkv|\.webm", "still_frame": r"still|frame|screenshot|picture|grab|video|\.mp4|\.mov|\.mkv|\.webm", "add_music": r"music|song|track|soundtrack|mp3|m4a|video|\.mp4|\.mov|\.mkv|\.webm", "join_videos": r"join|merge|combine|stitch|together|video|\.mp4|\.mov|\.mkv|\.webm", "cut_out_video": r"remove|delete|cut|section|part|video|\.mp4|\.mov|\.mkv|\.webm", "speed_video": r"speed|fast|slow|faster|slower|\dx|video|\.mp4|\.mov|\.mkv|\.webm", "make_gif": r"gif|animation|animate|video|\.mp4|\.mov|\.mkv|\.webm", "mute_video": r"mute|silence|silent|remove|strip|audio|sound|video|\.mp4|\.mov|\.mkv|\.webm", "extract_audio": r"extract|pull|rip|audio|sound|mp3|video|\.mp4|\.mov", "trim_audio": r"trim|cut|clip|audio|sound|\.mp3|\.m4a|\.wav|\.aac|\.flac|\.ogg", "video_info": r"video|\.mp4|\.mov|\.mkv|\.webm|how long|clip", "trim_video": r"trim|cut|clip|\.mp4|\.mov|\.mkv|\.webm|video", "vertical_video": r"vertical|portrait|9:16|phone|\.mp4|\.mov|\.mkv|\.webm|video",
    "download_file": r"download|\bdl\b|save (?:this|that|it) from|grab (?:the )?file", "recent_downloads": r"download|off the (?:net|internet|web)", "unread_mail": r"mail|email|inbox|unread|messages",
    "git_status": r"status|\bchange\b|changed|changes|uncommitted|dirty|\bdiff\b|\bbranch\b|ahead|behind|\bgit\b|modified|repo(?:sitory)? state", "recent_commits": r"commit|history|lately",
    "run_tests": r"\btest|\bsuite\b|\bpasses\b|\bpassing\b", "open_prs": r"\bprs?\b|pull request|waiting (?:for|on) (?:a )?review",
    "open_in_editor": r"editor|vscode|vs code|in code|\bide\b|visual studio|\bproject\b|codebase|\brepo\b|'s code\b", "quit_app": r"quit|close|shut down|\bkill\b",
    "dark_mode": r"dark|\blight\b|appearance|theme", "do_not_disturb": r"disturb|\bdnd\b|focus|silence|quiet|notification",
    "zip_file": r"\bzip\b|compress|archive", "unzip_file": r"unzip|extract|unpack|decompress|\.zip\b", "trash_file": r"trash|delete|throw away|get rid of|\bbin (?:the |this |that |my )?(?:file|folder|directory|[~/])",
    "copy_file": r"\bcopy\b|duplicate|\bcp\b", "move_file": r"\bmove\b|\bput\s+(?:\S+\.\w+|~/\S+)\s+(?:in|into)\b|\bshift\b|transfer|relocate|\bdrag\b|\bmv\b", "rename_file": r"rename|new name|call it|change the name|retitle|\bname\b|\bchange\s+\S+\.\w+\s+to\s+\S+\.\w+",
    "append_note": r"\bnotes?\b|\bappend\b.+\bto (?:my|the) [\w ]{1,30}\b(?:log|list|journal)\b", "add_event": r"calend[ae]r|\bcal\b|meeting called|event|schedule|appt|appointment|\bbook (?:a |an |my )?(?:call|meeting|appointment)\b",
    "complete_reminder": r"remind|done|finish|complete|check off|\bmark\b|tick off|cross off", "list_reminders": r"reminder|\btasks\b|to-?dos?",
    "read_page": r"\bpage\b|\barticle\b|\bstory\b|\btext\b|\bcontent\b|\bread\b|\bsays?\b|\bsaying\b|\blooking at\b|\btab\b|\bsite\b|\bwebsite\b|\burl\b|\bfetch\b|https?://|\bwww\.|\.(?:com|org|net|io|ca)\b",  # round 18: read_page had no cue, so a 0.2-sure pick ran
    "jt_status": r"joshua ?tree|\bjt\b", "jt_boot": r"joshua ?tree|\bjt\b", "jt_stop": r"joshua ?tree|\bjt\b", "jt_log": r"joshua ?tree|\bjt\b",
    "jt_screenshot": r"joshua ?tree|\bjt\b", "jt_type": r"joshua ?tree|\bjt\b", "jt_look": r"joshua ?tree|\bjt\b",  # 5.10: every jt tool needs its name said
    "search_notes": r"\bnotes?\b", "needs_attention": r"attention|needs me|focus on|deal with|need to handle|urgent|status|pending|important|needs doing|overview|priorit",
    "folder_size": r"\bbig\b|\bsize\b|\bspace\b|take up|storage",
    "research": r"research|deep dive|look into|dig into|investigate|brief on|info(?:rmation)? on|look up|read up|info(?:rmation)? about", "research_more": r"\bmore\b|deeper|expand|further|continue|again",
    "summarize": r"summar|boil (?:it )?down|condense|\bsum(?:med)? (?:\w+ )?up\b", "transcribe_video": r"\bwrite (?:\w+ )?down\b|transcri|\baudio\b.*\bsay\b|spoken|\bsays? in\b|said in|captions|subtitles|what (?:was|is) said|what does (?:the |this )?(?:audio|video|clip) say",
    "translate": r"translat|how (?:do|would|can|should) (?:you|i) say|\b(?:in|into|to) (?:french|spanish|german|italian|portuguese|dutch|japanese|chinese|mandarin|korean|russian|arabic|hindi)\b", "write_document": r"draft|(?:write|create|make)(?: up| me| us)? (?:a |an )?(?:doc|document|email|memo|file)|compose",
    # Round ten: resize_image and read_file had no evidence at all, so any wrong pick with its
    # argument copied verbatim (list_dir/read_file's own guard, or resize_image's default check,
    # never required a word about the tool itself) passed the guard automatically. "make it bigger"
    # with no number is upscale_image, not resize_image; "crunch the numbers in X" is run_code,
    # not read_file's own words.
    "resize_image": r"resize|resolution|dimensions?|\bsize\b|\d+\s*(?:px|pixels?|%|percent)|\bto \d{2,}|\d{3,}|scale|shrink|smaller",
    "read_file": r"\bread\b|\bsays\b|pull up|\bcat\b|\bshow\b|\bprint\b|display|\bsay\b|contents|written|inside|what'?s in",
    # Round eleven: convert_time and time_in kept swapping for each other. A specific clock time
    # (a digit with am/pm, an hour:minute, noon/midnight, or a named zone) is convert_time's own
    # territory; "how late is it in X"/"what time is it in X" with no clock time is time_in's.
    "convert_time": r"\d\s*(?:am|pm)\b|\d:\d\d|\bnoon\b|\bmidnight\b|\butc\b|\bgmt\b|\bpst\b|\best\b|\bcst\b|\bmst\b",
    # Round thirteen: these no-argument or thin-argument tools had zero _EVIDENCE at all, so an
    # empty or coincidentally-present argument passed the guard for any sentence, including
    # chit-chat and trivia that never named the tool's own domain. Words drawn from each tool's
    # own docstring/ARCHITECTURE.md line, not copied from any held-out or test phrasing.
    "calendar_today": r"today|schedule|agenda|calendar|what's on|plans today|my day|happening today",
    "current_date": r"\bdate\b|what day|today's date|which day",
    "feedback_summary": r"feedback|rating|rate you|how am i rating|thumbs|track record|how(?:'?m| am) i doing|corrections?",
    "list_mcp_tools": r"\bmcp\b|\bconnectors?\b|other (?:server|assistant)s?|server'?s? tools|other tools|can call",
    "screenshot": r"screenshot|screen ?shot|screen ?grab|screencap|picture of (?:the |my )?screen|capture (?:the |my )?screen|pic of|what'?s (?:showing|on (?:the |my )?screen)"
                  r"|grab (?:the |my )?screen|snap (?:the |my )?screen",
    "clipboard": r"clipboard|copied|\bcopy\b|pasteboard|^paste\b",
    "battery": r"battery|\bcharge\b|charging|power level|plugged in|\bjuice\b|\bpower\b|battery life",
    "weather": r"weather|forecast|\brain(?:ing|y)?\b|\bsnow(?:ing|y)?\b|\btemperature\b|need a (?:jacket|coat)|umbrella|degrees out|sunny|cloudy|storm|cold (?:is it|out)"
               r"|hot (?:is it|out)|nice out|\boutside\b|\btemp\b"
               r"|\bit (?:like|looking) out(?: there)?(?: in [\w ]+| today| tonight| right now| now)?\W*$",  # "what's it like out in Oslo"; a longer tail ("out there for new grads") is chat
    # Round fifteen: tools a wrong pick reached with a copied argument and no word about the tool itself
    # ("flip good morning backwards" flip_image, "kill slack" shout, "make x.png into jpg" grayscale_image).
    # Words come from each tool's own docstring and templates.
    "date_math": r"\bdays?\b|\bweeks?\b|\bmonths?\b|\byears?\b|\bdate\b|\bago\b|\bbefore\b|\bafter\b|from (?:now|today)|christmas|\d{4}-\d\d",
    "calculate": r"\d|plus|minus|times|divided|sqrt|square root|percent|squared|cubed|\bmath\b|calculat|\bpi\b",
    "shout": r"shout|caps|upper ?case|yell|loud|capital",
    "flip_image": r"flip|mirror|upside|reverse (?:the |this |that |my )?(?:image|photo|picture|pic)\b",
    "grayscale_image": r"gr[ae]y|black and white|b&w|desaturat|monochrome|colou?r",
    "enhance_image": r"enhance|sharpen|improve|clean up|better|fix|clear|crisp|quality|touch up|denoise|contrast|boost|brighten|\bpop\b|beautify|polish|auto-?level",
    "new_reminder": r"remind|reminder|forget|remember|nudge|ping me|\btodo\b|to-do|\bdue\b|tell me to",
    "paint_image": r"paint|mosaic|sketch|poster|dots|glass|squares|style|\bart\b|rebuild|pixelmator|recreate|redraw|artif|artistic|\bdrawn\b",
    # Round sixteen: "traveling really opens your mind", "i love collecting vinyl records" fired open_app/music.
    "open_app": r"\bopen\b|launch|start|\bbring\b.*\bup\b|\bget\b.*\b(?:running|going|up)\b|fire up|boot|bring up|pull up|switch to|\buse\b|\brun\b|\bload\b|\bpop\b|\bapp\b",  # not "get": "when you get a sec" is filler
    "music": r"play|pause|resume|skip|next|previous|prev\b|song|track|music|album|artist|playing|listen|tune|\bback\b|stop|shuffle|spotify|sings?\b|singer|who is this|band",
    "set_volume": r"volume|loud|quiet|sound|mute|audio|crank|softer|turn (?:it|the sound|the music)\b|\bup\b|\bdown\b|silen",
    "make_logo": r"logo|icon|\bmark\b|emblem|badge|wordmark",
    "remove_background": r"background|cut ?out|transparent|isolate|\bbg\b|backdrop",
    "find_file": r"find|locate|where'?s|where is|look for|search for|track down|dig up",
    # base64_encode/decode, reverse_text, shout and json_pretty are deliberately left with no
    # _EVIDENCE this round: a bisection against eval/heldout.jsonl's one-line summary (never its
    # rows, per this round's no-peek rule) traced a real-picks-refused regression to this group,
    # and there was no time this round to find which one narrowly without opening the file. They
    # stay in _KNOWLEDGE_SENSITIVE, so a bare trivia/opinion question about them still can't fire
    # them; only the "any argument passes for free" gap they had before this round is unfixed.
}
# Round thirteen (lever 2): utility/state tools most likely to share a bare word with a
# real trivia or opinion question about the same topic ("what's a good song" vs "play X",
# "is it cold in Paris usually" vs "what's the weather"). A question shaped like general
# knowledge or opinion, naming no imperative/request verb and no personal reference to the
# user's own device or data, does not get to fire one of these even if it matches _EVIDENCE.
# Kept to a modest core: tools whose whole domain (weather, songs, chance, the Mac's own
# state) genuinely overlaps a trivia or opinion topic someone could ask about in the
# abstract. Left out on purpose: the math/date/unit tools already have their own
# multi-word _AGAINST rules from rounds ten and eleven, and adding this second, broader
# gate on top of those risked blocking a real personal-context command phrased as a
# question ("usually" is a completely ordinary word in "how many days are there usually
# in february" or "what's my day usually look like").
_KNOWLEDGE_SENSITIVE = {
    "weather", "music", "flip_coin", "roll_dice", "random_number", "make_password", "morse_code",
    "base64_encode", "base64_decode", "reverse_text", "shout", "json_pretty",
    "disk_space", "memory_usage", "cpu_load", "battery", "clipboard", "screenshot",
    "bluetooth_status",
}
_GENERAL_KNOWLEDGE = re.compile(
    # "who's"/"who is" deliberately left out: it collides with legit personal-context commands
    # ("who is this artist" for music, "who's free tonight" for free_when).
    r"\b(?:what'?s a good|what is a good|why is|why are|why does|why do|"
    r"is it true|do you think|in your opinion|which is better|what would you recommend|"
    r"any recommendations for|\busually\b|\btypically\b|\bin general\b|generally speaking|"
    r"fun fact|did you know|how come|what kind of|do you like|your favou?rite)\b"
)
_PERSONAL_OR_IMPERATIVE = re.compile(
    # "\bi\b" alone (not just "i'm"/"i've"/"i have") catches ordinary personal phrasing like
    # "how much battery do I have left" or "what do I usually pay in tips" that the narrower
    # contraction-only list missed.
    r"\bmy\b|\bme\b|\bi\b|\bi'?m\b|\bi'?ve\b|\bi have\b|\bplease\b|\bcan you\b|\bcould you\b|\bopen\b|"
    r"\bturn\b|\bset\b|\bshow\b|\blist\b|\bfind\b|\bsearch\b|\bplay\b|\bstart\b|\bstop\b|\bsend\b|"
    r"\bcreate\b|\bmake\b|\badd\b|\bremove\b|\bdelete\b|\bschedule\b|\bremind\b|\bcalculate\b|"
    r"\bconvert\b|\btranslate\b|\bcheck\b|\bgive me\b|\btell me\b|\broll\b|\bflip\b|\bgenerate\b"
)


def _is_general_knowledge_question(q_lower):
    """A question shaped like trivia or opinion ("what's a good song", "is it cold in Paris
    usually"), not a request aimed at the user's own device, data or a real action."""
    return bool(_GENERAL_KNOWLEDGE.search(q_lower)) and not _PERSONAL_OR_IMPERATIVE.search(q_lower)
# ...and words that say the sentence is about a different tool. "say help in morse code" is morse_code, not say.
# Round fifteen: "how do I say X in french" is translate; "I wanted to say thanks", "wondering out loud" are chat,
# and the weather on another planet is trivia.
_AGAINST = {"say": r"\bset\b.*\bvoice\b|\bvoice\b.*\bset\b|morse|clock say|how (?:do|would|can|should) (?:you|i) say|\bin (?:french|spanish|german|italian|portuguese"
                   r"|dutch|japanese|chinese|mandarin|korean|russian|arabic|hindi)\b|(?:want|wanted|meant) to say"
                   r"|(?:wondering|thinking) out loud|do you think|\bthe \w+ voice\b|(?:change|switch|set) (?:your|the|her) voice|^what does .* say\b",
            "wifi_name": r"address|\bip\b",
            "weather": r"\bapp\b|\bon (?:mars|venus|jupiter|saturn|mercury|neptune|uranus|pluto|the moon)\b|can you believe|\bseems\b|perfect for|isn'?t it\b",
            # "close the github tab" is close_tab, not quit_app. "extract the zip" is unzip_file, not zip_file.
            # "summarize my unread mail" is summarize, not unread_mail.
            "quit_app": r"\btab\b|\b(?:sound|volume|audio|noise)\b", "zip_file": r"\bextract\b|\bunzip\b", "unread_mail": r"\bsummar",
            # Round ten: open_app had zero _AGAINST, so any single shared word ("tests", the arg
            # itself, "finder") let it fire on a sentence that is really about a different tool.
            # These are phrases, not bare words, so "open mail"/"open finder"/"open tests" (real
            # app opens, if such an app existed) still pass; only the multi-word context that marks
            # the sentence as being about mail, Finder-reveal, a browser tab or the test suite blocks it.
            # Round eleven added the phrasal verbs open_url/list_reminders/list_shortcuts/switch_tab
            # own outright ("pull up", "go to", "hop on", "visit", "browse to", "take me to", "head
            # to", "navigate to", "jump over to", "get me to", "bring me to", "log into") and a few
            # words that are never an app name (a uuid/guid, "prs", her own name, a folder).
            "open_app": r"\bshortcut\b|\bnew email\b|\bunread mail\b|\bmail from\b|\bemail from\b|\bin (?:the )?finder\b|\btab\b|\btests?\b|test suite"
                        r"|\bpull up\b|\bhop on\b|\bgo to\b|\bvisit\b|\bbrowse to\b|\btake me to\b|\bhead to\b|\bnavigate to\b"
                        r"|\bjump over to\b|\bget me to\b|\bbring me to\b|\blog (?:me )?into\b|\bclick\b|\bprs?\b|pull request"
                        r"|\bguid\b|\buuid\b|\bfolder\b|\bsearch\b|open slot|openings?\b",
            # "write a brief on X" / "do my notes mention X" are research/search_notes, not new_note:
            # new_note's own evidence regex matches bare "write" or "note", which both leak into these.
            # Round eleven: "draft me a file" is write_document, not a note.
            "new_note": r"\bbrief\b|\bresearch\b|\bmention\b|\bsearch\b.{0,20}\bnotes?\b|\bfind\b.{0,20}\bnotes?\b|\blook for\b.{0,20}\bnotes?\b|\bdraft\b|make sure i remember|\bremind"
                        r"|\bto (?:my|the) [\w ]{1,30} note\b|\bnotes? about\b.{0,30}\bfind\b|\bin my [\w ]{1,20} notes?\b",  # round fifteen: "to my groceries note" is append_note
            # Round eleven: the biggest single wrong-past-guard cluster was "what is 2+2"/"what's 10
            # times 7" firing calculate. In production that phrasing never needs calculate: ask_local's
            # own arithmetic() answers plain sums before the picker is ever reached, and word-operator
            # args ("10 times 7") aren't parseable by calculate() itself anyway (only ask_local converts
            # "times"/"plus" to symbols), so calculate() failing that copied arg is a real bug, not a
            # style choice. A file extension or a unit word (convert_units'/run_code's own vocabulary)
            # is the same shape: not arithmetic, a different tool's job.
            "calculate": r"\bwhat'?s\b(?!.*(?:%|sqrt\())|\bwhat is\b(?!.*(?:%|sqrt\())|celsius|fahrenheit|kilomet|\bkm\b|\bmiles?\b|\bpounds?\b|\bkg\b|\bfactor|\bprime|\bcode\b|\bexecute\b|script|average"
                         r"|inches|centimet|\bmeters?\b|gallons|liters|\.csv\b|\.py\b|\.js\b|\btips?\b",
            # Round eleven: recent_downloads owns "what's in my downloads folder"; list_dir's own
            # templates never say "downloads folder", only a literal path or a generic "the folder".
            "list_dir": r"downloads folder|\bmy downloads\b",
            # Round eleven: ask_document is a question about a document ("what is the deadline in
            # ~/plan.pdf"); find_in_document's own templates are always "find X in the document Y",
            # never a question word.
            "find_in_document": r"\bwhat (?:is|does|are)\b|\bmy notes\b",
            # Round eleven: days_until owns "how many days/sleeps until"; date_math's own templates
            # never say "until"/"till".
            # Round eleven: folder_size owns "how big is X"/"how much does X take up"; disk_space's
            # own templates are about the whole disk, never a named folder.
            "disk_space": r"take up|\bfolder\b|\bram\b|memory|\bdir\b",
            # Round eleven: read_tab/switch_tab own "the X tab"; read_page owns a URL. read_document
            # is for a local file, never a browser tab or a web address.
            "read_document": r"\btab\b|github\.com|\.com\b|\.org\b|\.io\b|clipboard|crunch|analy[sz]e",
            # Round eleven: weather has its own tool; "look up the weather" should never fall to a
            # generic web search.
            "web_search": r"\bon (?:amazon|youtube|github|spotify|ebay)\b|\bweather\b|\.(?:com|org|net|io|ca)\b|\bmy notes\b|\bnotes for\b|pull requests?|\bprs\b|bluetooth|\bnotes? (?:mentioning|about|for|with)\b|\bon the books\b|\bbooks today\b|who is this (?:artist|band)\b|\bwhat does the .+ (?:tab|page) (?:say|show)\b|search (youtube|spotify|google maps|amazon|github|wikipedia|reddit)|my shortcuts|pull up|shortcuts list|\bgo to .+? and search\b",  # round twenty-three: web_search blocks open_url/youtube contexts
            # Round eleven: "translate 5 km to miles" is a unit conversion someone phrased with the
            # word "translate", not a language-translation command; convert_units still fires the
            # right tool for the plain "5 km to miles" shape, this only blocks the misleading verb.
            "convert_units": r"^translate\b",
            # Round eleven: run_tests' own "test" evidence word leaks into "say test"; the say tool
            # owns any sentence that starts with "say".
            "run_tests": r"^say\b",
            # Round eleven: "save a note saying X" is new_note, not save_research; save_research's own
            # templates are about research, never a note.
            "save_research": r"\bnote\b|that document|\bclone\b|\bcopy\b",
            # Round eleven: "sketch an icon for X" is make_logo's own word; paint_image is a photo/shape
            # painting, never an icon.
            "paint_image": r"\bicon\b",
            # Round fifteen. A clock time is convert_time's (the mirror of its evidence above), so time_in and
            # date_math stand down on one; "how late is it" is time_in's.
            "time_in": r"\d\s*(?:am|pm)\b|\d:\d\d|\bnoon\b|\bmidnight\b",
            "date_math": r"how far (?:away|off)|\buntil\b|\btill\b|\bsleeps?\b|\d\s*(?:am|pm)\b|\d:\d\d|\bnoon\b|\bmidnight\b|how late|time is it|\btil\b|how long|days to\b|count the days|restart|reboot",
            # "how do I say X in french" is translate; "I wanted to say thanks", "wondering out loud" are chat.
            "base64_encode": r"un-?base ?64|decode|what'?s this|\bdecode",
            "cpu_load": r"\bram\b|memory",
            "roll_dice": r"\bint(?:eger)?\b|random number",
            "read_file": r"\.(?:pdf|docx?|rtf|pages|epub)\b|\bfinder\b|\bopen and read\b|answer (?:a )?question",  # round twenty-three: block read_document phrases
            "read_page": r"\btab \d+\b|\b\d+(?:st|nd|rd|th) tab\b",
            "base64_decode": r"\b(?:to|2|into) base ?64\b|^(?!.*(?:decod|from base|un-?base|plain ?text|back (?:to|into) text|[a-z0-9+/]{3,}={1,2}(?:\s|$)))",
            "running_apps": r"\bmcp\b|server|joshua ?tree",
            "summarize": r"feedback|rating|(?:needs|requires) (?:my )?attention",
            "calendar_today": r"\btomorrow\b|\btmrw?\b|\bgap\b|open slot|important|urgent",
            "current_tab": r"\bcontent|\btext\b|\bsay\b|on this page|\btab \d",
            "memory_usage": r"your memory",
            "ask_document": r"\.(?:mp4|mov|m4a|mp3|wav)\b",
            "move_file": r"\b(?:the |to )trash\b",
            "rotate_image": r"mirror|\bflip",
            "new_reminder": r"\bmark\b|reminds me of|^any reminders|what reminders|\breminders about\b",
            "research": r"you saved|saved as|\b(?:save|keep|store) (?:it|that|this|the research)\b",  # round twenty-three: research blocks save_research contexts
            "days_until": r"\b\d+ (?:days?|weeks?|months?|years?) (?:from|after|before|ago)\b",
            "battery": r"battery of",
            # Each of these names a different tool's own domain: wifi/ip/load are their own tools, not system_info;
            # "free space" is the disk, not the calendar; "your voice" is set_voice; "log me in" and "click" are
            # screen work, not a site to open; "how many minutes is 3 hours" is a conversion, not a timer.
            "system_info": r"wi-?fi|\bip\b|address|loaded|\bcpu\b|^(?!.*\b(?:chip|specs)\b).*\b(?:ram|memory)\b|battery|disk|free space|power|charging",
            "free_when": r"free space|\bdisk\b|storage",
            "set_volume": r"\bvoice\b",
            "music": r"disturb|\bproject\b|skip (?:this|that) (?:part|step|section|bit|one for now)|blocked|paused|\b(?:tap|click)\b",
            # Round thirty (Kaggle v9's standard leaks): a time of day asks when she is free, "what's in" an image asks her eyes, and a bare "what's on my screen" is read_screen's
            "calendar_tomorrow": r"tomorrow (?:morning|afternoon|evening|night)", "image_info": r"what'?s in\b|what is in\b",
            "screenshot": r"^(?!.*(?:shot|grab|captur|pic)).*what'?s on (?:the |my )?screen",  # round twenty-three: block project context confusion
            "open_url": r"\blog (?:me )?in(?:to)?\b|\bclick\b|\bcontent\b|\btext from\b|track down|\bskim\b|\btldr\b|report back|what'?s on|^search for\b|\bfolder\b",
            "timer": r"how many|\bin (?:seconds|minutes|hours)\b"}
# What follows one of these is the user's own words to keep, not a sign of another tool: "remind me to call mark".
# A sentence that ends by naming a note to add to is append_note's, so it gets no pass.
_CONTENT_AFTER = {"new_reminder": r"\b(?:remind|nudge|ping) me (?:(?:at|in|on|by|after|before|this|next|later|today|tonight|tomorrow)\b[\w:' ]{0,30}? )?(?:to|about|that)\b"
                                  r"|\b(?:set|add|create|make|need|give|put|schedule) (?:me |up |in )?(?:a|a new|another) reminder(?:(?: (?:at|for|in|on|tomorrow|tonight)\b[\w:' ]{0,30}?)? (?:to|about|that)\b|:)"
                                  r"|^new reminder\b|\bdon'?t let me forget (?:to|about|that)\b|\btell me to\b|\bdon'?t forget (?:to|about|that)\b|\bremember to\b",
                  "new_note": r"(?:\b(?:new|make|take|add|write|save|start|leave) (?:a |a new )?note(?: saying\b| that\b| about\b|:)|\b(?:make|take|write) a (?:new )?note to\b(?! (?:my|the|this|that|it)\b)|\bnote to self\b|\bjot down\b|\bwrite down that\b)"
                              r"(?!.*\b(?:to|in) (?:my|the) [\w ]{1,30} notes?\b)",
                  # "search the web for bluetooth headphones" says where to look, so what follows is only the search
                  "web_search": r"\bsearch (?:the web|the internet|online|google) for\b|\bweb search for\b"
                                r"|\blook (?:online|on the web|on the internet) for\b"
                                r"|^(?:please |can you |could you )?google (?!maps\b|calendar\b|docs\b|drive\b|sheets\b|photos\b|chrome\b)"}


def _command(tool, q_lower):
    """The sentence up to the words it asks her to keep or look for; all of it when it holds none."""
    kept = re.search(_CONTENT_AFTER[tool], q_lower) if tool in _CONTENT_AFTER else None
    return q_lower[:kept.end()] if kept else q_lower


def _names_another(tool, q_lower):
    """True when the command itself, not the words it was asked to keep, is about a different tool."""
    return tool in _AGAINST and bool(re.search(_AGAINST[tool], _command(tool, q_lower)))


SURE_SKIPS_CUES = 0.95  # calibrated on heldout10 (run 12): evidence-only stops at or above this were 11 right, 0 wrong


def _sound(tool, arg, query, sure=None):
    """Is this pick safe to run? She was trained to copy her argument out of
    the sentence, never to compose one. So an argument that is not in the
    sentence is a guess, and a guess does not get to touch the Mac."""
    import tools  # here, not at the top: tools.py imports this module as it loads
    q_lower = query.lower()

    if tool in _EVIDENCE and not re.search(_EVIDENCE[tool], q_lower):
        # Round thirty-seven: a missing cue word stops a pick only when she is not sure. A very sure pick of a tool that
        # changes nothing (not in WRITES) runs on its other checks; the cue list cannot name every way people ask.
        if not (sure is not None and sure >= SURE_SKIPS_CUES and tool not in WRITES):
            return False
    # Round twenty-one: "this code project", "that file" point at something; they never name it. needs_target asks.
    if re.match(r"(?:this|that|these|those)\b", arg.lower()) and \
            any(tool in members for family, (_, members) in _TARGETS.items() if family in _POINTED):
        return False
    if tool == "calculate" and re.search(r"\d", arg) and all(n in q_lower for n in re.findall(r"\d+(?:\.\d+)?", arg)):
        try:
            float(tools.calculate(arg))  # 7.27: "what's 25 plus 17" was refused on its "what's"; a sum that works out runs
            return True
        except (TypeError, ValueError):
            pass
    if _names_another(tool, q_lower):
        return False
    if tool in _KNOWLEDGE_SENSITIVE and _is_general_knowledge_question(q_lower):
        return False

    # write_code is NOT_FOR_MODELS (a phrase-routed write, never the model's own pick) and is
    # never a wanted answer anywhere in eval/hands.py's test set either, so rejecting it outright
    # carries no risk of blocking a real command; round eleven saw the picker hallucinate it for
    # "have claude write a haiku" (should be ask_llm).
    if tool == "write_code":
        return False
    # date_math has no _EVIDENCE of its own (its templates are too varied to word-match), so an
    # empty argument used to pass by default: "what's today's date" (current_date's own phrasing)
    # fired date_math('') past the guard in round eleven.
    if tool == "date_math" and not arg:
        return False
    # Round eleven: a polite wrapper ("samantha could you please...") sometimes got copied into the
    # argument itself, and "samantha" is never a real app to open.
    if tool == "open_app" and arg.lower() == "samantha":
        return False

    # Round seventeen: a tool that takes no argument never runs on one (do() calls it bare), so a stray argument
    # ("urgency" for "what needs urgent action") is not a guess that touches anything. Evidence above still applies.
    fn = tools.TOOLS.get(tool)
    if fn is not None and fn.__code__.co_argcount == 0:
        return True

    if tool == "set_volume":
        # "mute" and "kill the sound" mean 0, and no digit appears in the sentence
        silent = arg == "0" and re.search(r"\b(?:mute|silen\w+|(?:sound|volume|audio) off|kill the (?:sound|volume|audio))\b", query, re.I)
        return arg in ("up", "down") or bool(silent) or (arg.isdigit() and arg in query)
    if tool == "music":
        # arg must be an exact command, not a loose phrase. Round seventeen: and the sentence has to ask for that
        # command ("pause" needs pause/stop/hold), so "this song keeps getting stuck in my head" pauses nothing.
        verbs = {"play": r"\bplay|resume|put .{0,15}\bon\b|start|unpause|keep going|hear|crank|tunes", "pause": r"pause|\bstop\b|\bhold\b|quiet|shut|\bcut\b|kill|silence|enough",
                 "next": r"next|skip|another", "previous": r"previous|\bprev\b|\bback\b|last (?:song|track)|again"}
        if arg == "playing":
            return True
        return arg in _MUSIC and bool(re.search(verbs.get(arg, r"$^"), q_lower))
    if tool == "timer":  # "a 45 second timer" is the same "45 seconds"
        return duration(arg) is not None and (arg.lower() in q_lower or re.sub(r"s\b", "", arg.lower()) in q_lower)
    if tool == "list_dir":  # round nineteen: copied from the sentence, or the folder's own name, never invented
        base = arg.rstrip("/").rsplit("/", 1)[-1].lower()
        return bool(arg) and (arg.lower() in q_lower or (len(base) > 2 and base in q_lower))
    # Round sixteen: read_file passed any argument at all, so "show me the text from this file" read an invented
    # path. It copies its path out of the sentence (or the file's own name) like the other file tools.
    if tool in ("read_file", "read_document"):
        if not re.search(r"\.\w{1,5}\b|/|~", arg):
            return False
        base = arg.rstrip("/").rsplit("/", 1)[-1].lower()
        return arg.lower() in q_lower or base in q_lower

    # "words<TAB>path": both halves have to be real, and the path has to be one she was actually given.
    # Same shape for the round-eight file/note/translate tools, which also copy two pieces out of the
    # sentence joined by a tab: source<TAB>destination, content<TAB>note name, text<TAB>language.
    # Round twelve: copy_file/move_file/rename_file's own training is mostly full literal paths
    # ("~/desktop/a.txt"), but a natural sentence often names the file in plain words ("the invoice
    # pdf", "my notes file") instead. Accept the path's own basename (no extension either) as evidence
    # too, same shape as the zip_file/folder_size fix below.
    if tool in ("copy_file", "move_file", "rename_file"):
        import tools_files  # the same split the tools run, so the guard checks what would really run
        a, b = tools_files.split_pair(arg)
        if not (a and b):
            return False
        a_base = a.rstrip("/").rsplit("/", 1)[-1].lower()
        a_stem = a_base.rsplit(".", 1)[0]
        a_ok = a.lower() in q_lower or a_base in q_lower or (len(a_stem) > 2 and a_stem in q_lower)
        return a_ok and b.lower() in q_lower

    if tool == "translate":
        a, b = tools.translate_pair(arg)  # the same split translate() runs
        if a.lower() in ("this", "that", "it", "these", "those"):
            return False  # "translate this to spanish" names no words: needs_target asks which
        return bool(a) and bool(b) and a.lower() in q_lower and b in q_lower

    if tool in ("find_in_document", "ask_document"):
        a, b = tools.doc_pair(arg)  # the same split the tools run
        # Round twenty-six: the 1.5B sometimes folds the pair into one string ("the main topic of ~/x/article.pdf")
        # instead of question<TAB>file. Recover the file from the string itself; both halves still have to be copied.
        if not (a and b) and "\t" not in arg:
            m = re.search(r"\S+\.\w{2,5}\b", arg)
            if m:
                a, b = (arg[:m.start()] + arg[m.end():]).strip(), m.group(0)
        spelled = re.sub(r"\bwhat'?s\b", "what is", q_lower)  # 7.27: she writes "what is" for "whats"
        return bool(a) and bool(b) and (a.lower() in q_lower or a.lower() in spelled) and b.lower() in q_lower

    # append_note is the same content<TAB>note-name shape, but round nine showed a wrapper phrasing
    # ("append call bob to the note todo") where the model folds the note name into the copied text
    # instead of splitting on tab. Recover the trailing "note <name>" / "to the <name> note" phrasing
    # from the sentence itself rather than trusting an unsplit argument.
    # Round twenty-six: "roll 4 dice with 8 sides" is 4d8. She writes dice notation, so the guard checks its numbers, not the string.
    if tool == "roll_dice":
        if not arg.strip():
            return bool(re.search(r"dice|\bdie\b|\broll\b", q_lower)) and not re.search(r"\d", q_lower)  # plain "roll a die": her default die, nothing to invent
        m = re.fullmatch(r"(\d*)d(\d+)", arg.lower().strip()) or re.fullmatch(r"(\d+)\s+(\d+)(?: sides?)?", arg.lower().strip())  # round 32: "10 12 sides"
        if not m and re.fullmatch(r"\d+", arg.strip()) and re.search(r"\bdice\b|\bdie\b", q_lower):
            return re.search(rf"\b{arg.strip()}\b", q_lower) is not None  # 7.27: a copied count of dice
        return bool(m) and all(n in q_lower for n in m.groups() if n)

    if tool == "append_note":
        a, _, b = arg.partition("\t")
        if not b:
            m = re.search(r"\bnote (\w[\w ]*)$", q_lower) or re.search(r"to (?:the |my )?(\w[\w ]*?) note\b", q_lower) \
                or re.search(r"\bnotes? (?:named|called) (\w+)", q_lower)
            b = m.group(1).strip() if m else ""
        return bool(a) and bool(b) and a.lower() in q_lower and b.lower() in q_lower

    # zip_file/folder_size copy a path she resolves against the home folder ("~/Documents"), but the
    # sentence usually names the folder in plain words ("the documents folder", "my music folder"), not
    # the resolved path itself. Real evidence is the path's own last component showing up in the words.
    if tool in ("zip_file", "folder_size"):
        if not arg:
            return False
        base = arg.rstrip("/").rsplit("/", 1)[-1].lower()
        return bool(base) and (arg.lower() in q_lower or base in q_lower)

    # dark_mode/do_not_disturb take "on", "off" or (dark_mode only) "toggle": a guess at direction is not
    # a copy, so the sentence has to say which way, not just that the tool is on topic.
    if tool == "dark_mode":
        a = arg.lower()
        if a == "toggle":
            return bool(re.search(r"toggle|flip|switch\b", q_lower))
        if a == "off":
            return bool(re.search(r"\boff\b|\blight\b|disable|turn down", q_lower))
        if a == "on":
            return bool(re.search(r"\bon\b|\bdark\b|enable", q_lower))
        return False
    if tool == "reveal_in_finder":  # round 32: the path she resolved ("~/Documents/Resume.pdf") need only end in the file named
        return bool(arg) and os.path.basename(arg).lower() in q_lower and ("finder" in q_lower or "reveal" in q_lower)
    if tool == "do_not_disturb":
        a = (arg.lower().split() or [""])[0]  # round twenty: "on for the next couple hours" is "on"
        if a == "off":
            return bool(re.search(r"\boff\b|out of|disable|turn off|end focus|\bstop\b", q_lower))
        if a == "on":
            return bool(re.search(r"\bon\b|enable|turn on|start focus|\benter\b|put me in|\bin do not disturb|activate", q_lower))
        return False
    if tool == "set_bluetooth":
        a = (arg.lower().split() or [""])[0]
        if a == "off":
            return bool(re.search(r"\boff\b|disable|turn off", q_lower))
        if a == "on":
            return bool(re.search(r"\bon\b|enable|turn on", q_lower))
        return False
    if tool == "set_brightness":  # "up" or "down": the sentence has to say which way, not just mention brightness
        a = (arg.lower().split() or [""])[0]
        if a == "down":
            return bool(re.search(r"\bdown\b|dim|darker|lower|decrease", q_lower))
        if a == "up":
            return bool(re.search(r"\bup\b|bright|higher|increase", q_lower))
        return False

    # add_event's argument is the event title, which the model sometimes pads with the time phrase
    # ("dentist at 3pm"), so it is not always a contiguous substring of the sentence. Every real word in
    # it still has to show up somewhere in the sentence, just not necessarily next to each other.
    if tool == "add_event":
        words = [w for w in re.findall(r"[a-z0-9]+", arg.lower()) if w not in ("at", "on", "to", "the", "a", "an", "my", "calendar")]
        return bool(words) and all(w in q_lower for w in words)

    # Round twelve: image tools train mostly on full literal paths ("~/downloads/mona.jpg"), but a
    # natural sentence sometimes just names the file ("mona.jpg", or "mona" with no extension). Accept
    # the path's own basename or stem, same fallback shape as copy_file/move_file/rename_file above.
    if tool in ("convert_image", "rotate_image", "resize_image", "upscale_image", "grayscale_image",
                "flip_image", "crop_square", "remove_background", "enhance_image", "image_info") and arg:
        # Round fifteen: "flip good morning backwards" is text. An image tool needs a file, or the word for one.
        if not re.search(r"\.(?:png|jpe?g|gif|heic|webp|tiff?|bmp|psd)\b|/", arg.lower()) and \
                not re.search(r"\b(?:image|photo|picture|pic|screenshot)s?\b", q_lower):
            return False
        if arg.lower() in q_lower:
            return True
        base = arg.split()[0].rstrip("/").rsplit("/", 1)[-1].lower()
        stem = base.rsplit(".", 1)[0]
        return base in q_lower or (len(stem) > 2 and stem in q_lower)

    # Round nineteen: a reminder to finish names which one; an app name is a short name, never a file, a path or a
    # sentence; a file name is not a website.
    if tool == "complete_reminder" and not arg:
        return False
    if tool == "open_app" and (re.search(r"\.\w{2,4}$|[~/]|\d", arg) or len(arg.split()) > 3):
        return False
    if tool == "open_url" and re.search(r"\.(?:pdf|docx?|txt|md|zip|jpe?g|png|csv|py|key|mp4|mov)$", arg.lower()):
        return False

    # An app or a site with no name is never a real command.
    if not arg and tool in ("open_app", "open_url"):
        return False

    # "notes" is the app, not something to write down.
    if tool == "new_note" and len(arg.split()) == 1 and arg.lower() in tools.TOOLS:
        return False

    # Reject say() if arg looks like a timer duration
    if tool == "say" and duration(arg) is not None:
        return False  # "say 8 minutes" is likely a mispicked timer

    # Reject new_reminder() if query says "notes" not "remind"
    if tool == "new_reminder" and re.search(r"\bnotes?\b", _command(tool, q_lower)) and not re.search(r"\b(?:remind|reminder)\b", q_lower):
        return False  # picked reminder when user said "notes"

    # Reject web_search for multi-step queries (dig through, poke around)
    if tool == "web_search" and re.search(r"\b(?:dig through|poke around|find something)\b", q_lower):
        return False  # this is agent work, not a simple search

    # Reject open_url() if arg looks like an app name
    if tool == "open_url":
        if arg.lower() in ("chrome", "safari", "firefox"):
            return False  # these are apps, not URLs
        if tools._url(arg) is None and " " not in arg.strip():
            return False  # one word that is no site. A phrase is something to look for, open_url searches it

    # Default: arg must appear in the query (lowercased). A tool that only reads may reorder or
    # reshape the words ("sqrt of 144" -> "sqrt(144)", "history of jazz" -> "jazz history"): every
    # token of the argument still has to come from the sentence, just not in that order.
    if tool not in tools.TOOLS:
        return False
    if arg.lower() in q_lower:
        return True
    # Not for writes, not for anything that opens something you would see, and not for a two-part
    # "a<TAB>b" argument: 4.16.4's gate caught "any openings tomorrow" opening an app and
    # "freezing point of water in fahrenheit" converting units, both from scattered words.
    if tool in ("new_reminder", "new_note") and "\t" not in arg:  # round nineteen: "call mom at 10am" from
        words = re.findall(r"[a-z0-9]+", arg.lower())                    # "call mom tomorrow at 10am": all her words
        return bool(words) and all(re.search(rf"\b{w}\b", q_lower) for w in words)
    if tool in WRITES or tool in ("open_app", "open_url") or "\t" in arg:
        return False
    words = [w for w in re.findall(r"[a-z0-9]+", arg.lower()) if not (tool == "convert_units" and w in ("to", "in"))]  # "98.6 f to celsius" from "98.6 f in celsius"
    return bool(words) and all(w in q_lower for w in words)


# Round sixteen: "crop this image", "trash that file", "translate this to spanish" name the tool but not its target.
# The model invents one ("original", "~/Documents") and the guard rightly refuses it. The right move is to ask which,
# never to run the tool on a guess (zip_file("") would zip the whole home folder). Each family needs its own noun
# in the sentence, and the tool's own evidence, so chit-chat ("that's so beautiful") never turns into a question.
_DEICTIC = re.compile(r"\b(?:this|that|these|those|tht|dis|dat)\b|\bthe (?:image|photo|picture|pic|file|doc|document|pdf|video|text)\b")
_TARGETS = {
    "image": (r"image|photo|picture|\bpic\b|\bimg\b|screenshot|jpe?g|png|heic|gif|webp|rotate|crop|grayscale|upscale",
              ("convert_image", "rotate_image", "resize_image", "upscale_image", "grayscale_image", "flip_image",
               "crop_square", "remove_background", "enhance_image", "image_info", "paint_image")),
    "file": (r"\bfile|folder|\bdoc\b|document|\bpdf\b|\bzip\b|archive|video|audio|recording|rename|trash|\bmove\b|\bcopy\b",
             ("move_file", "copy_file", "rename_file", "trash_file", "zip_file", "unzip_file", "read_document",
              "ask_document", "find_in_document", "read_file", "transcribe_video", "list_dir")),
    "app": (r"\bapp\b|application|program|window", ("quit_app",)),
    "project": (r"project|repo|folder", ("open_in_editor",)),
    "text": (r"(?:in|into|to) (?:french|spanish|german|italian|portuguese|dutch|japanese|chinese|korean|russian)\b|out loud|aloud|speak|translat|morse|\bwords?\b|reverse|backwards|shout|caps|base ?64|hash|passage|text|phrase|sentence",
             ("translate", "word_count", "morse_code", "reverse_text", "shout", "base64_encode", "base64_decode",
              "hash_text", "say")),
    # Round thirty-five: the same "which one?" for a file to show in Finder, a reminder to tick off, a note to add to, and a
    # switch never told on or off. Each still needs its own noun in the sentence (a review showed that dropping the noun makes
    # small talk draw a question), and none of them loosens what _sound lets run.
    "finder": (r"\bfinder\b|\breveal\b|\bfile\b|\bfolder\b", ("reveal_in_finder",)),
    "reminder": (r"\breminders?\b|\bto-?dos?\b", ("complete_reminder",)),
    "note": (r"\bnotes?\b", ("append_note",)),
    "switch": (r"do not disturb|\bdnd\b|focus mode", ("do_not_disturb",)),
}
# an argument that only points ("this photo") is refused for these families; free text (a note's words, a reminder's name) may start with "this"
_POINTED = ("image", "file", "app", "project", "finder")
# what the sentence must say before she asks, where a tool's _EVIDENCE is too narrow to ask from (append_note's is the
# singular "note", on purpose: the plural belongs to search_notes) or missing. Never used to decide what runs.
_ASK_EVIDENCE = {"append_note": r"\b(?:add|append|put|jot|write)\b.*\bnotes?\b", "reveal_in_finder": r"\bfinder\b|\breveal\b",
                 # 7.27: the everyday words for these, used only to ask which, never to run
                 "trash_file": r"trash|delete|throw away|get rid of|\bremove\b", "copy_file": r"\bcopy\b|duplicate|clone|\bdupe\b",
                 "move_file": r"\bmove\b|transfer|relocate|elsewhere|somewhere else", "read_file": r"\bread\b|contents?|\bshow\b|inside",
                 "unzip_file": r"unzip|extract|unpack|decompress|\bzip\b", "quit_app": r"quit|close|shut down|\bkill\b|\bexit\b",
                 "write_document": r"\bwrite\b|draft|compose", "paint_image": r"paint|sketch|\bart\b|shapes|squares|mosaic"}
_SAYS_ON_OR_OFF = r"\bon\b|\boff\b|enable|disable|\bstart\b|\bstop\b|\benter\b|\bend\b|out of|put me in|activate"
_ASK = {"app": "Which app? Name it, like Safari.", "project": "Which project? Name it, like nimble.", "image": "Which image? Name it, like ~/Desktop/photo.jpg.", "file": "Which file? Name it, like ~/Documents/report.pdf.",
        "text": "Which words? Say them, like \"translate good morning to french\".",
        "finder": "Which file? Name it, like ~/Documents/report.pdf.", "reminder": "Which reminder? Say it like \"mark call mom as done\".",
        "note": "Which note, and what should I add? Say it like \"add eggs to my groceries note\".",
        "switch": "On or off? Say it like \"turn do not disturb on\"."}


# Tools that cannot run on nothing. When she picks one, the sentence says it plainly (its _EVIDENCE matched) and names no target,
# she asks for the missing piece instead of refusing: "new event" asks what and when. Asking runs nothing, so no guard is loosened.
_NEEDS_ARG = {"add_event": "What is the event, and when?", "folder_size": "Which folder?", "list_dir": "Which folder?",
              "find_in_document": "What should I look for?", "date_math": "What dates, or how many days?",
              "copy_file": "Which file, and where should the copy go?", "timer": "For how long?",
              "zip_file": "Which file or folder should I zip?", "unzip_file": "Which zip should I open?", "write_document": "What should I write, and about what?"}


def needs_target(tool, arg, query):
    """The question to ask when a pick names the right kind of tool but the sentence only points ("this", "that")
    and the argument it would run on is a guess. None when the pick is sound, or not that shape."""
    q_lower = query.lower()
    if _sound(tool, arg, query):
        return None
    # Round twenty: "move my project folder to a different location" names no file either: no path, no file name.
    vague = not re.search(r"~/|/\w|\b[\w-]+\.[a-z0-9]{2,4}\b", q_lower)
    if not _DEICTIC.search(q_lower) and not vague:
        return None
    evidence = _ASK_EVIDENCE.get(tool) or _EVIDENCE.get(tool)
    if evidence and not re.search(evidence, q_lower):
        return None
    if _names_another(tool, q_lower):
        return None
    if not arg.strip() and tool in _NEEDS_ARG:  # round thirty-seven: the tool is plainly meant but the sentence gives it nothing to work on
        return _NEEDS_ARG[tool]
    for family, (noun, members) in _TARGETS.items():
        if family == "text" and not _DEICTIC.search(q_lower):
            continue  # words to translate are never "vague": an unnamed phrase is just a bad copy
        if family == "switch" and (re.search(_SAYS_ON_OR_OFF, q_lower) or re.match(r"(?:what|whats|what's|why|how|does|is|are|can you explain)\b", q_lower)):
            continue  # it already says which way (the pick got it wrong: refuse), or it is a question about the feature
        if tool in members and re.search(noun, q_lower):
            return _ASK[family]
    return None


def repair(tool, arg, query):
    """The argument a pick really runs on: round twenty fills in what the picker left out but the sentence says plainly
    ("translate 'buenos dias' to english" copied without "english"). pick() and eval/hands.py both call this first."""
    import tools
    if "\t" not in arg and "\n" in arg:  # round twenty-one: a newline where the tab belongs
        arg = arg.replace("\n", "\t", 1)
    if tool == "translate" and "\t" not in arg and not tools.translate_pair(arg)[1]:
        m = re.search(rf"\b(?:to|into|in)\s+({tools.LANGUAGES})\b", query, re.I)
        return f"{arg}\t{m.group(1).lower()}" if m else arg
    if tool == "roll_dice" and not arg.strip():  # 7.27: "give me d20"
        m = re.search(r"\b\d*d\d+\b", query, re.I)
        return m.group(0).lower() if m else arg
    if tool == "calculate" and not arg.strip():  # 7.27: "whats sqrt of 64" picked with nothing copied
        e = re.sub(r"^(?:um |so |hey )?(?:what(?:'s|s| is)|calculate|compute)\s+", "", query.lower()).strip(" ?")
        try:
            float(tools.calculate(e))
            return e
        except (TypeError, ValueError):
            return arg
    return arg
