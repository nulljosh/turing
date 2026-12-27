"""Every app Apple has put on a Mac since Mac OS X arrived, and what to use it for. She opens the app that took over when
you name an old one ("open iTunes" opens Music), says what an app is, and knows which app does a job and how. Pure data
and matching, no model, so it works offline. web/macapps.js is generated from these tables (scripts/gen_langs_js.py).

An app that is not Apple's is read off this computer when you ask; none is listed here.
"""
import os
import plistlib
import re

# name | first year, or first-last | older names, comma separated | what it does | what to use now, when it is gone
_APPS = """App Store|2011|mac app store|finds, installs and updates apps|
Apps|2025||shows every app you have, in place of Launchpad|
Automator|2005||strings steps together to do a repeated job on files, pictures and PDFs|
Books|2013|ibooks|reads ebooks and PDFs and plays audiobooks|
Calculator|2001||does sums, with scientific and programmer views|
Calendar|2002|ical|keeps your events and shows calendars you share|
Chess|2001||plays chess against you|
Clock|2022||shows world time and runs alarms, timers and a stopwatch|
Contacts|2001|address book|keeps people's names, numbers and addresses|
Dictionary|2005||looks up words, synonyms and Wikipedia|
FaceTime|2011||makes video and voice calls|
Find My|2019|find my friends, find my iphone, find my mac|shows where your devices and friends are|
Finder|2001||shows your files and folders|
Font Book|2003||shows, installs and removes fonts|
Freeform|2022||is an endless whiteboard to draw and plan on|
Games|2025||gathers your games and what friends are playing|
Home|2018||controls lights, locks and other smart home things|
Image Capture|2001||copies pictures off a camera or phone and scans pages|
Image Playground|2024||makes pictures from words with Apple Intelligence|
iPhone Mirroring|2024||shows and controls your iPhone on the Mac|
Journal|2025||keeps a private diary|
Launchpad|2011-2025||showed your apps as a grid of icons|Apps
Magnifier|2025||uses a camera to enlarge what is in front of you|
Mail|2001||sends and reads email|
Maps|2013||finds places and gives directions|
Messages|2012||sends iMessages and texts|
Mission Control|2011|expose, exposé, spaces|shows every open window and desktop at once|
Music|2019||plays your music and Apple Music|
News|2018||gathers news from papers and magazines|
Notes|2012||keeps notes, lists, scans and sketches|
Passwords|2024||keeps your passwords, passkeys and Wi-Fi codes|
Phone|2025||makes calls through your iPhone and shows voicemail|
Photo Booth|2005||takes selfies and short videos with effects|
Photos|2015||keeps, sorts and edits your pictures and videos|
Podcasts|2019||plays podcasts|
Preview|2001||opens, marks up, signs and joins pictures and PDFs|
QuickTime Player|2001|quicktime|plays and trims video and records the screen, camera or microphone|
Reminders|2012||keeps to-do lists with dates and places|
Safari|2003||browses the web|
Shortcuts|2021||runs small automations you build from blocks|
Siri|2016||answers and acts on spoken requests|
Spotlight|2005||finds files, apps and answers from one box|
Stickies|2001||puts sticky notes on the desktop|
Stocks|2018||follows share prices and business news|
System Settings|2022|system preferences, settings, preferences, control panel, system prefs|changes how the Mac works|
TextEdit|2001|text edit|writes plain and rich text and opens Word files|
Time Machine|2007||backs up the Mac to another disk and brings old files back|
Tips|||shows how to use the Mac|
TV|2019|apple tv|plays films and shows you own, rent or stream|
Voice Memos|2018|voicememos|records sound and trims it|
Weather|2022||shows the forecast|
Activity Monitor|2003|process viewer, cpu monitor, task manager|shows what is using the processor, memory, energy, disk and network|
AirPort Utility|2007|airport admin utility, airport setup assistant|sets up Apple's Wi-Fi base stations|
Archive Utility||bomarchivehelper|makes and opens zip files|
Audio MIDI Setup|||sets sample rates, joins speakers together and connects MIDI instruments|
Bluetooth File Exchange|||sends files to a phone or computer over Bluetooth|
Boot Camp Assistant|2006|boot camp|installs Windows beside macOS on an Intel Mac|
ColorSync Utility|||checks colour profiles and filters PDFs|
Console|2001||shows the log messages the system and apps write|
Digital Color Meter|||reads the colour of any pixel on the screen|
Directory Utility||directory access|connects the Mac to a work or school directory|
Disk Utility|2001|disk copy|erases, repairs and divides disks and makes disk images|
DVD Player|2001||plays DVDs|
Feedback Assistant|||reports bugs to Apple|
Grapher|2005||draws 2D and 3D graphs of equations|
Keychain Access|2001|keychain|shows saved passwords, certificates and keys|
Migration Assistant|2005||moves everything over from another Mac, PC or backup|
Print Center|||shows and pauses what is waiting to print|
Screen Sharing|2007||shows and controls another Mac's screen|
Screenshot|2018|grab|takes pictures and videos of the screen|
Script Editor|2001|applescript editor|writes and runs AppleScript|
System Information||system profiler, apple system profiler|lists every part inside and attached to the Mac|
Terminal|2001||runs commands you type|
Ticket Viewer|||shows network sign-in tickets|
VoiceOver Utility|2005||sets up the screen reader|
Wireless Diagnostics|||finds what is wrong with the Wi-Fi|
Pages|2005||writes and lays out documents|
Numbers|2007||makes spreadsheets and charts|
Keynote|2003||makes slide shows|
iMovie|1999||edits video|
GarageBand|2004||records and mixes music|
Logic Pro|2002|logic|records, mixes and masters music, for professionals|
MainStage|2007||plays software instruments live on stage|
Final Cut Pro|1999|final cut|edits film and video, for professionals|
Motion|2004||makes titles and effects for Final Cut|
Compressor|2004||converts video for delivery|
Pixelmator Pro|2017||edits photos and draws|
Xcode|2003||builds apps for Apple's devices|
Instruments|2007||finds what makes an app slow or leak memory|
Simulator|||runs iPhone and iPad apps on the Mac while you build them|
TestFlight|2021||tries out apps before release|
Swift Playground|2020|swift playgrounds|teaches coding in Swift|
Apple Configurator|2012||sets up many iPhones and iPads at once|
Apple Remote Desktop|2002|remote desktop|manages many Macs from one|
Transporter|2019||sends finished apps to the App Store|
Aperture|2005-2015||organised and edited photos, for professionals|Photos
AppleWorks|1984-2007|clarisworks|wrote documents, spreadsheets and slides|Pages, Numbers, Keynote
Classic|2001-2007||ran Mac OS 9 apps inside Mac OS X|
Dashboard|2005-2019||held widgets such as a clock and weather|the widgets in Notification Center
Dashcode|2007-2012||built Dashboard widgets|Xcode
DVD Studio Pro|2001-2011||made DVDs, for professionals|
Final Cut Express|2003-2011||edited video, between iMovie and Final Cut|Final Cut Pro
Front Row|2005-2011||showed music, photos and films full screen with a remote|TV
Game Center|2012-2016||matched you with friends to play|Games
iBooks Author|2012-2020||made textbooks for the iPad|Pages
iChat|2002-2012||sent instant messages and made video calls|Messages
iDisk|2000-2012|mobileme, .mac|kept files on Apple's servers|iCloud Drive in Finder
iDVD|2001-2011||made DVDs with menus|
Interface Builder|2001-2011||laid out app windows|Xcode
Internet Connect|2001-2007||dialled up to the internet and joined networks|System Settings
Internet Explorer|1996-2003|ie|browsed the web before Safari|Safari
iPhoto|2002-2015||kept and edited pictures|Photos
iSync|2003-2011||copied calendars and contacts to a phone|System Settings
iTunes|2001-2019||played music and films, ran the store and synced iPods and iPhones|Music
iWeb|2006-2011||built websites from templates|
NetInfo Manager|2001-2007||edited users and network settings|Directory Utility
Network Utility|2001-2020||ran ping, whois and port scans|Terminal
Photo Stream|2011-2023|my photo stream|passed new pictures between your devices|Photos
Printer Setup Utility|2003-2007||added printers|System Settings
Project Builder|2001-2003||built Mac apps|Xcode
Quartz Composer|2005-2012||built moving graphics from blocks|
Remote Install Mac OS X|2008-2011||installed Mac OS X over the network on a MacBook Air|
Sherlock|2001-2007||searched files and the web|Spotlight
Software Update|2001-2012||updated the system|System Settings
Soundtrack Pro|2005-2011||edited sound for film|Logic Pro
StuffIt Expander|2001-2005|stuffit|opened .sit archives|Archive Utility
X11|2003-2012||ran Unix graphical apps|XQuartz"""

# the words of a job | the app | how
_JOBS = """combine join merge pdf|Preview|Open the first PDF, show the thumbnails with Option-Command-2, drag the other PDF into them, then choose File, Export as PDF.
sign pdf document signature|Preview|Open the PDF, click the Markup pen, then Sign, and draw your name on the trackpad or hold it up to the camera.
fill form pdf|Preview|Open the PDF and click a field to type. For a flat form use Tools, Annotate, Text.
shrink pdf smaller reduce|Preview|Open it, choose File, Export, and pick the Reduce File Size filter.
convert heic jpg jpeg png picture image|Preview|Open the picture, choose File, Export, and pick the format.
resize picture image photo smaller|Preview|Open it and choose Tools, Adjust Size.
rotate crop picture image|Preview|Command-R turns it. To crop, drag a box and press Command-K.
annotate draw arrow picture screenshot|Preview|Open it and click the Markup pen for arrows, boxes and text.
take screenshot picture screen|Screenshot|Shift-Command-3 takes the whole screen, Shift-Command-4 takes a part, and Shift-Command-5 shows every option.
record screen video|Screenshot|Press Shift-Command-5, pick Record Entire Screen or a part, and click Record. Stop from the menu bar.
record voice sound audio memo|Voice Memos|Click the red button to start and Done to stop.
record myself webcam camera video|QuickTime Player|Choose File, New Movie Recording, and click the red button.
trim cut shorten video clip|QuickTime Player|Open it, press Command-T, drag the yellow ends, and click Trim.
edit video movie film|iMovie|Make a new movie, drag your clips into the timeline, then share it with File, Share.
scan document page paper|Image Capture|Pick the scanner on the left and click Scan. In Notes you can scan with your iPhone instead.
import copy pictures photos camera iphone|Image Capture|Connect it, pick it on the left, choose a folder, and click Download All.
erase format wipe disk drive usb|Disk Utility|Choose View, Show All Devices, pick the disk, and click Erase. That deletes everything on it.
repair check fix disk drive errors|Disk Utility|Pick the disk, click First Aid, then Run.
partition divide split disk drive|Disk Utility|Pick the disk and click Partition, or add a volume with the plus.
make create disk image dmg|Disk Utility|Choose File, New Image.
slow mac computer using memory cpu processor hog|Activity Monitor|Sort by % CPU or by Memory. Pick the one at the top and click the X to stop it.
force quit frozen stuck app|Activity Monitor|Press Option-Command-Escape, pick the app, and click Force Quit.
battery draining energy using|Activity Monitor|Open the Energy tab and sort by 12 hr Power.
back up backup mac files|Time Machine|Connect a disk, open System Settings, General, Time Machine, and add it.
restore recover old deleted version file|Time Machine|Open the folder it was in, choose Browse Time Machine Backups from the menu bar, go back to a day, and click Restore.
move transfer new mac old everything|Migration Assistant|Open it on both Macs, pick From a Mac on the new one, and follow along.
find saved password wifi wi-fi|Passwords|Open it and search the site or network. Before macOS 15 use Keychain Access.
graph plot equation function|Grapher|Pick 2D Graph and type the equation, such as y=x^2.
pick find colour color pixel screen|Digital Color Meter|Point at anything and read the numbers.
install add font|Font Book|Double-click the font file and click Install.
zip compress files folder|Finder|Select them, right-click, and choose Compress.
unzip open extract archive|Archive Utility|Double-click the file. It opens beside the zip.
rename many several batch files|Finder|Select them all, right-click, and choose Rename.
see hidden files|Finder|Press Shift-Command-Period to show them, and again to hide them.
share send file nearby airdrop|Finder|Click AirDrop in the sidebar and drag the file onto the person.
uninstall remove delete app|Finder|Open Applications and drag the app to the Trash.
change wallpaper background desktop picture|System Settings|Open Wallpaper and pick one.
change default browser|System Settings|Open Desktop & Dock and set Default web browser.
stop apps opening login startup start|System Settings|Open General, Login Items & Extensions, and remove what you do not want.
update macos system software|System Settings|Open General, Software Update.
free storage space full disk|System Settings|Open General, Storage, and work down the suggestions.
connect bluetooth headphones airpods mouse keyboard|System Settings|Open Bluetooth, put the device in pairing mode, and click Connect.
add install printer|System Settings|Open Printers & Scanners and click Add.
make text bigger larger screen|System Settings|Open Accessibility, Display, Text Size, or pick larger text in Displays.
two split side windows|Finder|Hold the green button at the top left of a window and pick a side.
type emoji symbol accent character|TextEdit|Press Control-Command-Space anywhere you can type.
look up define word meaning|Dictionary|Or point at a word anywhere and press Control-Command-D.
control share see another mac remote screen|Screen Sharing|Type the other Mac's name. It needs Screen Sharing on, in its System Settings, General, Sharing.
install run windows|Boot Camp Assistant|Only on an Intel Mac. A Mac with Apple silicon needs an app such as Parallels.
speaker output rate two speakers|Audio MIDI Setup|Click the plus and choose Create Multi-Output Device.
wifi wi-fi slow drops problem diagnose|Wireless Diagnostics|Hold Option, click the Wi-Fi icon in the menu bar, and choose Open Wireless Diagnostics.
make slides presentation|Keynote|Choose a theme and press Command-Shift-N for each new slide.
make spreadsheet budget table|Numbers|Pick a template. Type = in a cell to start a sum.
write letter document essay resume|Pages|Pick a template and type. File, Export To makes a PDF or Word file.
make song music beat record guitar|GarageBand|Start an empty project and add a track for each instrument.
automate repeat steps job|Shortcuts|Click the plus and stack up actions. Automator still does the older file jobs.
hear screen read aloud blind|VoiceOver Utility|Command-F5 turns VoiceOver on and off.
see mac model serial specs parts|System Information|Hold Option and choose System Information from the Apple menu.
see logs errors crash|Console|Pick your Mac on the left and click Start.
burn cd dvd disc|Finder|Put in a blank disc, drag the files on, and click Burn. It needs a disc drive."""

# what people call a page of System Settings, comma separated | its title | its address (macOS 13 and later)
_PAGES = """wifi,wi-fi|Wi-Fi|com.apple.wifi-settings-extension
bluetooth|Bluetooth|com.apple.BluetoothSettings
network|Network|com.apple.Network-Settings.extension
notification,notifications|Notifications|com.apple.Notifications-Settings.extension
sound,audio|Sound|com.apple.Sound-Settings.extension
focus|Focus|com.apple.Focus-Settings.extension
display,displays|Displays|com.apple.Displays-Settings.extension
wallpaper|Wallpaper|com.apple.Wallpaper-Settings.extension
appearance|Appearance|com.apple.Appearance-Settings.extension
accessibility|Accessibility|com.apple.Accessibility-Settings.extension
battery|Battery|com.apple.Battery-Settings.extension
privacy,security|Privacy & Security|com.apple.settings.PrivacySecurity.extension
keyboard|Keyboard|com.apple.Keyboard-Settings.extension
mouse|Mouse|com.apple.Mouse-Settings.extension
trackpad|Trackpad|com.apple.Trackpad-Settings.extension
printer,printers|Printers & Scanners|com.apple.Print-Scan-Settings.extension"""

FIELDS = ("name", "years", "old", "does", "now")
APPS = {r[0].lower(): dict(zip(FIELDS, r)) for r in (row.split("|") for row in _APPS.splitlines())}
OLD = {old.strip(): key for key, a in APPS.items() for old in a["old"].split(",") if old.strip()}
JOBS = [(frozenset(w.split()), app, how) for w, app, how in (row.split("|") for row in _JOBS.splitlines())]
PAGES = {said: (title, "x-apple.systempreferences:" + at) for names, title, at in (row.split("|") for row in _PAGES.splitlines()) for said in names.split(",")}
# the words that say what is being done; a job is only a match when one of its own is in the question
DOING = frozenset("combine join merge sign fill shrink reduce convert resize rotate crop annotate record trim cut shorten edit scan import copy erase format wipe repair check fix partition divide "
                  "split slow force frozen stuck draining back backup restore recover move transfer password graph plot colour color font zip compress unzip extract rename hidden airdrop uninstall remove "
                  "wallpaper default login startup update free storage bluetooth printer bigger larger emoji accent define remote windows speakers wifi wi-fi slides presentation spreadsheet budget letter "
                  "essay resume song beat automate aloud serial specs logs burn screenshot dmg take".split())
_LITTLE = frozenset("a an the my your this that some of on in to for from with into do does can could i you we me it its is are and or how what which app application program tool use should would mac macos macbook imac best "
                    "way there want need please get make one".split())


def _key(name):
    """A name the way the table spells it."""
    k = re.sub(r"\s+", " ", re.sub(r"[?!.]+$", "", name.strip().lower()))
    return re.sub(r"^(?:the |my |apple(?:'s)? )(?!tv|remote|config)|(?: app| application| program| for mac| on mac)$", "", k).strip()


def find(name):
    """The app a name means, today's or an old one's, or None."""
    k = _key(name)
    return APPS.get(k) or APPS.get(OLD.get(k, ""))


def page(name):
    """(title, address) of the System Settings page a name means, such as "wifi settings", or None."""
    m = re.fullmatch(r"(.+) (?:settings|preferences)", _key(name))
    return PAGES.get(m[1]) if m else None


def folder(name):
    """(title, path) of the folder a name means, such as "my downloads folder", or None. Pictures, movies, music,
    applications and home need the word "folder", so "open music" still opens the app."""
    m = re.fullmatch(r"(downloads|documents|desktop|trash|icloud drive)(?: folder)?|(pictures|movies|music|applications|home) folder", _key(name))
    if not m:
        return None
    title = (m[1] or m[2]).title().replace("Icloud", "iCloud")
    path = {"Applications": "/Applications", "Home": "~", "Trash": "~/.Trash",
            "iCloud Drive": "~/Library/Mobile Documents/com~apple~CloudDocs"}.get(title, "~/" + title)
    return title, os.path.expanduser(path)


def today(name):
    """Every name to try, best first, when an app is asked for by a name this Mac may not use: iTunes tries Music."""
    app = find(name)
    if not app:
        return []
    names = [app["name"], *[o.strip() for o in app["old"].split(",") if o.strip()]]
    return names + [n.strip() for n in app["now"].split(",") if n.strip().lower() in APPS]


def became(name):
    """One sentence on why another app opened, or "" when the name is current."""
    app, k = find(name), _key(name)
    if not app:
        return ""
    if app["now"]:
        return f"{app['name']} ended in {app['years'].split('-')[-1]}."
    said = name.strip()
    said = said if not said.islower() else "i" + said[1:].title() if said[0] == "i" else said.title()
    return f"{said} is called {app['name']} now." if k in OLD else ""


def about(name):
    """What an app is, in two or three sentences, or "" when it is not in the table."""
    app, k = find(name), _key(name)
    if not app:
        return ""
    first, _, last = app["years"].partition("-")
    said = became(name) + " " if k in OLD else ""
    said += f"{app['name']} {app['does']}."
    if last:
        said += f" It was on the Mac from {first} to {last}." + (f" Use {app['now'].replace(', ', ' or ') if app['now'].count(',') < 2 else app['now']} now." if app["now"] else " Nothing from Apple replaced it.")
    elif first:
        said += f" On the Mac since {first}."
    hows = [how for _, a, how in JOBS if a == app["name"]]
    return said + (f" To start: {hows[0]}" if hows and not last else "")


def job(question):
    """(the app, how) for a job said in your own words, or None when nothing in the table is clearly it."""
    words = [w for w in re.findall(r"[a-z'-]+", question.lower()) if w not in _LITTLE]
    forms = {f for w in words for f in (w, re.sub(r"(?:ing|ed|es|s)$", "", w), re.sub(r"s$", "", w), re.sub(r"ing$", "e", w), re.sub(r"(.)\1ing$", r"\1", w))}
    if not words:
        return None
    score, _, app, how = max(((len(forms & keys) / len(set(words)) + .1 * len(forms & keys), -n, a, h) for n, (keys, a, h) in enumerate(JOBS) if forms & keys & DOING), default=(0, 0, "", ""))
    return (app, how) if score >= .75 else None


def _read(path):
    """What an app says about itself in its own Info.plist: its kind and version."""
    try:
        with open(os.path.join(path, "Contents", "Info.plist"), "rb") as f:
            info = plistlib.load(f)
    except (OSError, ValueError, plistlib.InvalidFileException):
        return ""
    kind = info.get("LSApplicationCategoryType", "").rsplit(".", 1)[-1].replace("-", " ")
    name = os.path.basename(path)[:-4]
    return f"{name} is on this Mac" + (f", version {info['CFBundleShortVersionString']}" if info.get("CFBundleShortVersionString") else "") + (f", listed under {kind}." if kind else ".")


def about_app(name):
    """Say what a Mac app is for, how to start, and what replaced it if it is gone. Knows every Apple app since 2001; reads any other installed app's own details."""
    import tools
    said = about(name)
    if said:
        return said
    match = tools._app_match(name)
    here = next((os.path.join(d, match + ".app") for d in tools.APP_DIRS if match and os.path.isdir(os.path.join(d, match + ".app"))), "")
    return _read(here) if here else f"I don't know an app called {name.strip()}, and it isn't on this computer."


def app_to_use(task):
    """Say which Mac app does a job, such as joining PDFs or recording the screen, and how."""
    got = job(task)
    return f"{got[0]}. {got[1]}" if got else "None of Apple's own apps comes to mind for that."


class _Job:
    """A route that only takes a "how do I" it has the answer to; any other goes on to the next route."""

    def __init__(self, pattern):
        """The sentence's shape. Its first group that caught something is the job."""
        self.shape = re.compile(pattern, re.I)

    def match(self, q):
        """The match, or None when the sentence has the shape but the table has no such job."""
        m = self.shape.match(q)
        return m if m and job(next(g for g in m.groups() if g)) else None


# names nobody uses for anything else; the rest ("music", "home", "notes") need "app" or "on a Mac" beside them
_PLAIN = frozenset("app store,books,calculator,calendar,chess,clock,contacts,dictionary,finder,games,home,instruments,journal,magnifier,mail,maps,messages,music,news,notes,passwords,phone,photos,podcasts,preview,"
                   "reminders,shortcuts,stocks,tips,tv,weather,terminal,console,print center,pages,numbers,keynote,motion,compressor,simulator,transporter,aperture,classic,dashboard,software update,photo stream,"
                   "apps,preferences,settings,logic,keychain,expose,exposé,spaces,ie,grab,control panel,task manager,remote desktop,screenshot,siri,safari,spotlight,quicktime,automator,facetime,stickies,sherlock,.mac".split(","))
_ALL = sorted({*APPS, *OLD}, key=lambda n: (-len(n), n))
_NAMES = "|".join(re.escape(n) for n in _ALL)
_CLEAR = "|".join(re.escape(n) for n in _ALL if n not in _PLAIN)
_MAC = r"(?: (?:on|for) (?:a|my|the|this) (?:mac|macbook|imac))"
_ASKS = r"(?:what(?:'s| is| was| does| did)|tell me about|explain)"
TOOLS = (about_app, app_to_use)
ROUTES = (
    (re.compile(rf"^{_ASKS} (?:the )?({_CLEAR})(?: app)?(?: do| for)?{_MAC}?\??$", re.I), "about_app", lambda m: m[1]),
    (re.compile(rf"^{_ASKS} (?:the )?({_NAMES})(?: app(?: do| for)?{_MAC}?|(?: do| for)?{_MAC})\??$", re.I), "about_app", lambda m: m[1]),
    (re.compile(rf"^(?:what happened to|whatever happened to|what replaced|when did apple (?:drop|kill|stop making)|where did|what do i use instead of|what can i use instead of) (?:the )?({_NAMES})(?: app)?(?: go)?{_MAC}?\??$", re.I), "about_app", lambda m: m[1]),
    (re.compile(r"^what (?:is|does) the ([\w .+-]{2,40}?) app(?: do| for)?" + _MAC + r"?\??$", re.I), "about_app", lambda m: m[1]),
    (_Job(r"^(?:what|which) (?:mac |apple )?app(?:lication|s)?" + _MAC + r"? (?:(?:do|should|can|would|could) (?:i|you|we) (?:use )?(?:to |for )?|(?:is )?(?:best )?(?:to |for )|lets me |can |does )?(.+?)\??$"), "app_to_use", lambda m: m[1]),
    (_Job(r"^what (?:do|should|can) i use" + _MAC + r"? to (.+?)\??$"), "app_to_use", lambda m: m[1]),
    (_Job(r"^how (?:do|can|would|should) (?:i|you) (.+?)" + _MAC + r"\??$"), "app_to_use", lambda m: m[1]),
    (_Job(rf"^how (?:do|can|would|should) (?:i|you) (.+?) (?:in|with|using) (?:the )?(?:{_NAMES})(?: app)?\??$"), "app_to_use", lambda m: m[1]),
)
