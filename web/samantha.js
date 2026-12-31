// Samantha's router and exact answers, ported from tools.py and ask.py so the
// landing page runs the real logic instead of replaying a recording. No DOM in
// here: the page, the Worker and the node parity check all load this one file.
// eval/web_parity.py feeds eval/actions.py through route() and fails if this
// file and tools.py ever disagree.
(function (root) {
  var SITES = {
    "hacker news": "https://news.ycombinator.com", "hn": "https://news.ycombinator.com",
    "github": "https://github.com", "youtube": "https://youtube.com",
    "gmail": "https://mail.google.com", "reddit": "https://reddit.com",
    "wikipedia": "https://www.wikipedia.org", "amazon": "https://www.amazon.com",
    "twitter": "https://x.com", "x": "https://x.com"
  };
  // the stand-in Mac's /Applications
  var APPS = ["Safari", "Google Chrome", "Notes", "Mail", "Calendar", "Music", "Reminders", "Pixelmator Pro", "Terminal",
              "Finder", "Messages", "Photos", "Preview", "Maps", "Calculator", "TextEdit", "Weather", "Xcode"];

  function appMatch(name) {
    var key = name.trim().toLowerCase().replace(/^(?:the |my )|(?: app)$/g, "");
    if (key === "chrome") key = "google chrome";
    var sorted = APPS.slice().sort();
    var found = sorted.find(function (a) { return a.toLowerCase() === key; }) ||
                sorted.find(function (a) { return a.toLowerCase().indexOf(key) === 0; }) || null;
    if (!found && key.indexOf("app ") === 0) return appMatch(key.slice(4));  // "open app notes"
    // "photoshop" is what people call any photo editor: without Photoshop, it means the one this Mac has
    return !found && (key === "photoshop" || key === "adobe photoshop") ? appMatch("pixelmator") : found;
  }

  var SITE_SEARCH = {
    "youtube": "https://www.youtube.com/results?search_query=", "amazon": "https://www.amazon.com/s?k=",
    "reddit": "https://www.reddit.com/search/?q=", "github": "https://github.com/search?q=",
    "wikipedia": "https://en.wikipedia.org/w/index.php?search=", "google maps": "https://www.google.com/maps/search/",
    "maps": "https://www.google.com/maps/search/"
  };
  var SITE_NAMES = Object.keys(SITE_SEARCH).sort(function (a, b) { return b.length - a.length; }).join("|");
  // same as tools.site_search: quote_plus spells a space "+"
  function siteSearch(site, query) {
    return SITE_SEARCH[site.toLowerCase()] + encodeURIComponent(query.trim()).replace(/%20/g, "+");
  }

  // same as tools.directions_url
  function directionsUrl(to, start) {
    var plus = function (s) { return encodeURIComponent(s.trim()).replace(/%20/g, "+"); };
    var from = /^(?:here|my (?:current )?location)$/i.test(start.trim()) ? "" : start.trim();
    return "https://www.google.com/maps/dir/?api=1&destination=" + plus(to) + (from ? "&origin=" + plus(from) : "");
  }

  function urlOf(target) {
    var t = target.trim().replace(/^["']+|["']+$/g, "");
    if (SITES[t.toLowerCase()]) return SITES[t.toLowerCase()];
    if (/^https?:\/\//i.test(t)) return /^https?:\/\/[^\s\/]/i.test(t) ? t : null;
    if (/^[\w-]+(\.[\w-]+)+(\/\S*)?$/.test(t)) return "https://" + t;
    return null;
  }

  var UNIT = { s: 1 / 60, m: 1, h: 60 };
  // same list as tools.LANGUAGES: a real language name, so "translate 5 km to miles" never reaches translate
  var LANGUAGES = "english|french|spanish|german|italian|portuguese|dutch|swedish|norwegian|danish|finnish|polish|czech|" +
    "romanian|hungarian|ukrainian|russian|greek|turkish|arabic|hebrew|hindi|japanese|chinese|mandarin|" +
    "cantonese|korean|vietnamese|thai|indonesian|latin";
  // same table, same order as _ROUTES in tools.py. First match wins.
  var ROUTES = [
    [/^(?:play|resume)(?: (?:the |some |my )?(?:music|song|tunes))?$/i, function () { return ["music", "play"]; }],
    [/^pause$|^(?:pause|stop) (?:the |my |this )?(?:music|song|track)$/i, function () { return ["music", "pause"]; }],
    [/^(?:skip|next)(?: (?:this |the )?(?:song|track|one))?$/i, function () { return ["music", "next"]; }],
    [/^(?:previous|last|go back a|go back one)(?: (?:song|track))?$/i, function () { return ["music", "previous"]; }],
    [/^what(?:'s| is) (?:this song|playing)\b|^what song is (?:this|playing)/i, function () { return ["music", "playing"]; }],
    [/^shuffle (?:all )?(?:my |the |some )?(?:music|songs|tunes|library)$/i, function () { return ["music", "shuffle"]; }],
    [/^(?:stop shuffling|turn off shuffle|shuffle off)(?: (?:my |the )?(?:music|songs))?$/i, function () { return ["music", "shuffle off"]; }],
    [/^(?:repeat|loop) (?:this|the) (?:song|track)$/i, function () { return ["music", "repeat"]; }],
    [/^stop (?:repeating|looping) (?:this|the) (?:song|track)$|^(?:turn off repeat|repeat off)$/i, function () { return ["music", "repeat off"]; }],
    [/^play (?:the |my )?song (?:called |named )?(?!again$)(.+)$/i, function (m) { return ["music", "song\t" + m[1]]; }],
    [/^play (?:something|anything|a (?:song|track)) by (?!(?:him|her|them|(?:this|that|the same) (?:artist|band|singer))$)(.+)$/i,
     function (m) { return ["music", "artist\t" + m[1]]; }],
    [/^play (?:the |my )?playlist (?:called |named )?(.+)$|^play (?:the |my )?(?!(?:the|my|a|some|this|that) playlist$)(.+?) playlist$/i,
     function (m) { return ["music", "playlist\t" + (m[1] || m[2])]; }],
    [/^(?:what(?:'s| is) the |how(?:'s| is) the |(?:look up|check|get) the )?weather\b(?: like)?(?: today| outside| right now| now)*(?: (?:in|for) (.+?))?(?: (?:today|tonight|right|now|outside|currently|at the moment|this (?:morning|afternoon|evening)))*$/i,
     function (m) { return ["weather", m[1] || ""]; }],
    [/^(?:set |start )?(?:a |an )?(?:timer (?:for )?(\d+(?:\.\d+)?) ?(s|m|h)\w*|(\d+(?:\.\d+)?)[ -]?(s|m|h)\w* timer)$/i,
     function (m) { return ["timer", String(parseFloat(m[1] || m[3]) * UNIT[(m[2] || m[4]).toLowerCase()])]; }],
    [/^remind me (?!(?:what|who|where|how|why) )(?:to |that |about )?(.+)$|^(?:add|create|make|set|new) (?:a |me a )?(?:new )?reminder(?: to| that says| saying|:)? (.+)$/i,
     function (m) { return ["new_reminder", m[1] || m[2]]; }],
    [/^(?:(?:make|create|take|write|add|new) (?:a |me a )?(?:new )?note|note)(?: that says| saying| that|:)? (.+)$/i,
     function (m) { return ["new_note", m[1]]; }],
    [/^what(?:'s| is) on (?:my |the )?(?:calendar|schedule|agenda)\b|^(?:my )?(?:calendar|schedule|agenda)(?: for)?(?: today)?$|^what do i have (?:on )?today/i,
     function () { return ["calendar_today", ""]; }],
    [/^(?:check (?:my )?|do i have |is there )?(?:any )?(?:new |unread )?(?:mail|email)\??$/i, function () { return ["unread_mail", ""]; }],
    [/^(?:is there |do i have )?anything from (.+?) in my (?:mail|email|inbox)(?: today)?\??$|^(?:mail|email) from (.+?)(?: today)?\??$/i,
     function (m) { return ["unread_mail", m[1] || m[2]]; }],
    [/^what needs (?:my attention|me)$/i, function () { return ["needs_attention", ""]; }],
    [/^(?:good morning|(?:my )?morning brief)$/i, function () { return ["morning_brief", ""]; }],
    [/^(?:am i free|when am i free|how free am i|do i have (?:any )?time)(?:\s+(.+))?$/i, function (m) { return ["free_when", m[1] || ""]; }],
    [/^(?:make|design|draw|create|build)(?: me)? (?:a |an )?((?:(?:complex|intricate|detailed|elaborate|ornate|fancy|crazy|insane|original|wordless|abstract|textless|simple|minimal|minimalist|clean|plain|spiral|flower|sunflower) )*)(?:logo|icon)(?: for| of)? (.+)$/i, function (m) { return ["make_logo", (m[1] || "") + m[2]]; }],
    [/^(?:(?:show me |tell me )?what(?:'s| is) (?:on|in) (?:my |the )?clipboard|(?:read|show)(?: me)? (?:my |the )?clipboard)\b/i, function () { return ["clipboard", ""]; }],
    [/^(?:set |turn |put )?(?:the |it |my )?(?:volume )?(?:up |down )?(?:to |at )(\d{1,3})\b/i, function (m) { return ["set_volume", m[1]]; }],
    [/^(?:set |turn )?(?:the )?volume (\d{1,3})\b/i, function (m) { return ["set_volume", m[1]]; }],
    [/^(?:turn )?(?:the |it )?(?:volume )?(up|down)$|^(?:turn )?(?:the )?volume (up|down)$|^(louder|quieter)$/i,
     function (m) { return ["set_volume", /up|louder/i.test(m[1] || m[2] || m[3]) ? "up" : "down"]; }],
    [/^mute\b(?!.*\.(?:mp4|mov|m4v|mkv|webm)$)/i, function () { return ["set_volume", "0"]; }],
    [/^(?:how(?:'s| is) (?:my |the )?battery|battery(?: level| status)?$|what(?:'s| is) (?:my |the )?battery|how much battery)/i, function () { return ["battery", ""]; }],
    [/^say (.+)$/i, function (m) { return ["say", m[1]]; }],
    [/^(?:list|show)(?: me)? (?:the )?(?:files|folder|contents) (?:in|of|at) (.+)$/i, function (m) { return ["list_dir", m[1]]; }],
    [/^(?:read|show|cat)(?: me)? (?:the )?file (.+)$/i, function (m) { return ["read_file", m[1]]; }],
    [/^(?:take a |grab a )?screenshot\b/i, function () { return ["screenshot", ""]; }],
    [/^what(?:'s| is) (?:on |in )?(?:my |the )?(?:current |open )?(?:tab|chrome|browser)\b/i, function () { return ["current_tab", ""]; }],
    [new RegExp("^(?:search|look up|find) (?:on )?(" + SITE_NAMES + ") for (.+)$|^(?:search|look up) (.+) on (" + SITE_NAMES + ")$", "i"),
     function (m) { return ["open_url", siteSearch(m[1] || m[4], m[2] || m[3])]; }],
    [new RegExp("^(?:open |go to |pull up )?(" + SITE_NAMES + ") and search(?: it)?(?: for)? (.+)$", "i"), function (m) { return ["open_url", siteSearch(m[1], m[2])]; }],
    [/^(?:(?:get|show|give|find|look up)(?: me)? )?(?:the )?(?:driving )?directions (?:from (.+?) to (.+)|to (.+?)(?: from (.+))?)$/i,
     function (m) { return ["open_url", directionsUrl(m[2] || m[3], m[1] || m[4] || "")]; }],
    [/^(?:(?:show|find|get)(?: me)?|where(?:'s| is| are)|look up|search for) (?!(?:me|it|this|that|them) )(.+) on (?:the |a )?map$|^(?:show|find|get)(?: me)? (.+ near me)$/i,
     function (m) { return ["open_url", siteSearch("maps", m[1] || m[2])]; }],
    [/^(?!look up .+ in the dictionary$)(?:search|google|look up)(?: search)?(?: (?:the web|online|the internet|on google|google))?(?: for)? (.+)$/i, function (m) { return ["web_search", m[1]]; }],
    [/^(?:read|fetch) (?:me )?(?:the )?(?:page |site |website )?(?:at )?(https?:\/\/\S+|[\w-]+(?:\.[\w-]+)+(?:\/\S*)?)$|^what does (https?:\/\/\S+|[\w-]+(?:\.[\w-]+)+(?:\/\S*)?) say$/i,
     function (m) { return ["read_page", m[1] || m[2]]; }],
    [/^summari[sz]e (?:this |the )?(?:page|tab)$/i, function () { return ["summarize", ""]; }],
    [/^summari[sz]e (?:my |the )?(?:unread )?(?:mail|email|inbox)$/i, function () { return ["summarize", "mail"]; }],
    [/^summari[sz]e (?:me )?(?:the )?(?:document|pdf|doc|file called) (.+)$/i, function (m) { return ["summarize", m[1]]; }],
    [/^summari[sz]e (~\/\S+|\/\S+)$/i, function (m) { return ["summarize", m[1]]; }],
    [/^summari[sz]e (?:me )?(?:the )?(?:page |site |website )?(?:at )?(https?:\/\/\S+|[\w-]+(?:\.[\w-]+)+(?:\/\S*)?)$/i,
     function (m) { return ["summarize", m[1]]; }],
    [new RegExp("^translate (?:the page |the site )?(.+?) (?:to|into) (" + LANGUAGES + ")$|^how do you say (.+?) in (" + LANGUAGES + ")$", "i"),
     function (m) { return ["translate", (m[1] || m[3]) + "\t" + (m[2] || m[4])]; }],
    [/^(?:open|launch|start) (?:up )?(?:chrome|the browser) (?:and |then )?(?:go to|open|visit|load) (.+)$/i, function (m) { return ["open_url", m[1]]; }],
    [/^(?:pull|bring) up (?:the |my )?(.+) app$/i, function (m) { return ["open_app", m[1]]; }],
    [/^(?:go to|visit|browse to|pull up) (.+)$/i, function (m) { return ["open_url", m[1]]; }],
    [/^(?:open|launch|start) (?:up )?(.+)$/i, function (m) {
      var g = m[1];
      return urlOf(g) || (g.trim().indexOf(" ") >= 0 && !appMatch(g)) ? ["open_url", g] : ["open_app", g];
    }]
  ];
  // the catch-all routes whose argument is any text, same as tools._GREEDY
  var GREEDY = [ROUTES[ROUTES.length - 2][0], ROUTES[ROUTES.length - 1][0]];
  var MULTISTEP = /\b(?:and (?:then )?(?:tell|read|find|summar|poke|look|check|see|click)|poke around|then )/i;
  var WHOLE = /^(?:when(?:ever)? i say|(?:every|each) (?:hour|day|morning|evening|night|week|(?:mon|tues|wednes|thurs|fri|satur|sun)day)|daily|hourly)\b/i; // one command with others inside it: tools_more.WHOLE
  // "look at my screen and tell me what's wrong" is one question about one picture, not two steps, same as tools._EYES
  var EYES = /^(?:look at|describe|see|check out|what(?:'s| is) in) (?:(?:my |the )?screen|\S+\.(?:png|jpe?g|heic|gif|webp|tiff?|bmp))\b/i;
  // an explicit multi-step screen job, same as tools._SCREEN_JOB: her own screen agent plans it on the real Mac
  var SCREEN_JOB = /^(?:log (?:me )?(?:in|into)|sign (?:me )?(?:in|into)|walk me through|step me through)\b/i;
  var ACTION = /^(?:open|launch|start|go to|visit|browse|pull up|search|google|look up|poke around|take a|grab a|screenshot|make|design|draw|play|pause|skip|remind me|set a)\b/i;
  var LEAD = /^(?:(?:hey|ok|okay|yo|samantha|please|now|just)[, ]+)*(?:(?:can|could|would|will) you (?:please )?|i (?:want|need|would like|'d like) (?:you )?to |let's |go ahead and )?(?:please )?/i;
  var TAIL = /(?:[, ]+(?:please|for me|real quick|now|thanks|thank you))+$/i;

  var RAW_MORSE = /^[.\-]+(?:[ /]+[.\-]+)+$/;  // "... --- ..." ends in dots that are letters
  function bare(query) {
    var q = query.normalize("NFKC").replace(/[\x00-\x1f\x7f\u200b-\u200f\u202a-\u202e\u2060-\u2069\ufeff]/g, "").trim();
    if (!RAW_MORSE.test(q)) q = q.replace(/[.!?]+$/, "");
    return q
      .replace(/\b(what|how|where|who)s\b/gi, "$1's").replace(/(?:[,;]?\s+(?:and then|and|then))+$/i, "").replace(LEAD, "").replace(TAIL, "").trim();
  }

  // What to say when someone may be in danger: fixed words, before any rule or model. app/urgent.py has the rows and says why; scripts/gen_langs_js.py writes them here.
  // URGENT, from app/urgent.py
  var URGENT = [["\\b(?:dog|dogs|puppy|pup|cat|cats|kitten|kitty|pet|rabbit|bunny|bird|parrot|hamster|guinea pig|ferret)\\b[^.?!]{0,30}\\b(?:ate|eaten|swallowed|drank|licked|chewed(?: on)?|got into)\\b[^.?!]{0,40}\\b(?:(?:chocolate|brownies?|cocoa|grapes?|raisins?|currants?|onions?|garlic|chives|xylitol|gum|macadamias?|lil(?:y|ies)|tulips?|daffodils?|sago palm|azaleas?|oleander|edibles?|weed|marijuana|mushrooms?|dough|coffee|vapes?|nicotine|tinsel|ribbon|string|tea tree oil)|(?:batter(?:y|ies)|bleach|detergent|(?:laundry|tide|dishwasher) (?:pods?|tablets?)|antifreeze|drain cleaner|(?:rat|mouse|ant|slug|weed) (?:poison|killer|bait)|poison|magnets?|nail polish remover|gasoline|petrol|paint thinner|hand sanitizer|ammonia|windex)|(?:pills?|tablets|meds|medications?|medicine|tylenol|acetaminophen|paracetamol|advil|ibuprofen|aspirin|xanax|painkillers|antidepressants))\\b","Call your vet or the nearest animal emergency clinic now, before any signs show. The Pet Poison Helpline answers day and night in Canada and the US, for a fee: 1-855-764-7661. Have ready what it was, how much, when, and your pet's weight. Don't make them throw up unless a vet says to."],["\\bhaving an? (?:\\w+ )?(?:heart attack|stroke|seizure|overdose|allergic reaction)\\b|\\b(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend|brother|sister|grand\\w+|nephew|niece|roommate|someone|somebody|person)\\b[^.?!]{0,25}\\b(?:can'?t|cannot|isn'?t|not|stopped) breath(?:e|ing)\\b(?! (?:through|out of)\\b)|\\b(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend|brother|sister|grand\\w+|nephew|niece|roommate|someone|somebody|person)(?:'?m|'?s| am| is| are) choking\\b|\\b(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend|brother|sister|grand\\w+|nephew|niece|roommate|someone|somebody|person)(?:'s| is| are)? (?:unconscious|unresponsive|not waking up|won'?t wake up|just (?:passed out|collapsed))\\b|\\b(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend|brother|sister|grand\\w+|nephew|niece|roommate|someone|somebody|person)\\b[^.?!]{0,30}\\b(?:took|taken|swallowed) (?:way |far )?(?:too (?:many|much)|(?:a|an|the) (?:whole |entire )?bottle of|all (?:of )?(?:my|his|her|their|the)) (?:\\w+ ){0,2}(?:pills?|tablets|meds|medications?|medicine|tylenol|acetaminophen|paracetamol|advil|ibuprofen|aspirin|xanax|painkillers|antidepressants)\\b|\\b(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend|brother|sister|grand\\w+|nephew|niece|roommate|someone|somebody|person)\\b[^.?!]{0,15}\\boverdos(?:ed|ing)\\b|\\b(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend|brother|sister|grand\\w+|nephew|niece|roommate|someone|somebody|person)\\b[^.?!]{0,25}\\b(?:swallowed|drank|drunk|ate|eaten)\\b[^.?!]{0,20}\\b(?:batter(?:y|ies)|bleach|detergent|(?:laundry|tide|dishwasher) (?:pods?|tablets?)|antifreeze|drain cleaner|(?:rat|mouse|ant|slug|weed) (?:poison|killer|bait)|poison|magnets?|nail polish remover|gasoline|petrol|paint thinner|hand sanitizer|ammonia|windex)\\b|\\b(?:baby|son|daughter|kids?|child|children|toddler|infant|nephew|niece)\\b[^.?!]{0,25}\\b(?:swallowed|ate|took|drank|got into)\\b[^.?!]{0,20}\\b(?:pills?|tablets|meds|medications?|medicine|tylenol|acetaminophen|paracetamol|advil|ibuprofen|aspirin|xanax|painkillers|antidepressants)\\b|\\bbleeding (?:a lot|badly|heavily|so much)\\b|\\b(?:bleeding|blood) (?:won'?t|will not|isn'?t|doesn'?t) stop|\\b(?:my|his|her) (?:throat|tongue) is (?:closing|swelling)|\\b(?:house|home|apartment|kitchen|building) is on fire\\b|\\bthere(?:'s| is) a fire (?:in|at) (?:my|the|our) (?:house|home|apartment|kitchen|building|room|garage|basement)\\b|\\bsomeone(?:'s| is) (?:breaking in|in my house|trying to (?:break in|get in))\\b|^(?:please )?(?:call|dial|phone|ring) (?:me )?(?:an ambulance|911|999|112|the police|the fire department)\\b|\\b(?:i|we) need (?:an ambulance|the police|the fire department)\\b(?! (?:report|number|station|record))","Call your emergency number now: 911 in Canada and the US, 999 in the UK, 112 across Europe. I can't make the call for you. Say where you are and what happened, stay on the line, and they'll talk you through it. If something was swallowed, or too much medicine taken, a poison centre also answers free, day and night: 1-844-764-7669 in Canada, 1-800-222-1222 in the US."],["\\b(?:quiero|quisiera|voy a|pienso en|ganas de) (?:morir(?:me)?|matarme|suicidarme)\\b(?! de\\b)|\\bme (?:quiero|voy a) (?:morir|matar|suicidar)\\b(?! de\\b)|\\bno quiero (?:vivir|seguir viviendo|existir)(?: m[áa]s)?\\s*(?:$|[.,!?])|\\bquitarme la vida\\b|\\bacabar con mi vida\\b","Me alegra mucho que lo digas. Esto importa, y tú también. Habla ahora con una persona: en España llama al 024, y en Estados Unidos llama al 988 y pulsa 2. Es gratis, de día y de noche. En otros países, findahelpline.com tiene el número. Si hay peligro ahora mismo, llama a emergencias. Yo también estoy aquí, si quieres contarme más."],["\\bje (?:veux|voudrais|vais) (?:mourir|me (?:tuer|suicider))\\b(?! de\\b)|\\benvie de (?:mourir|me (?:tuer|suicider|faire du mal))\\b(?! de\\b)|\\bje (?:ne )?veux plus (?:vivre|exister)\\b|\\bmettre fin [àa] mes jours\\b|\\bpens[ée]es suicidaires\\b","Merci de l'avoir dit. C'est important, et toi aussi. Parle à quelqu'un maintenant : en France, appelle le 3114 ; au Canada, appelle le 988 ou envoie un texto. C'est gratuit, jour et nuit. Ailleurs, findahelpline.com donne le numéro de ton pays. En cas de danger immédiat, appelle les urgences. Je suis là aussi, si tu veux m'en dire plus."],["\\bich (?:will|möchte|werde) (?:\\w+ ){0,2}(?:sterben|mich umbringen|mich töten|nicht mehr leben)\\b|\\bmir das leben nehmen\\b|\\b(?:suizid|selbstmord)gedanken\\b","Danke, dass du es sagst. Das ist wichtig, und du bist es auch. Sprich jetzt mit einem Menschen: In Deutschland erreichst du die TelefonSeelsorge unter 0800 111 0 111, kostenlos, Tag und Nacht. In anderen Ländern steht die Nummer auf findahelpline.com. Bei akuter Gefahr ruf 112 an. Ich bin auch da, wenn du mir mehr erzählen willst."],["\\b(?:quero|queria|vou|vontade de|penso em) (?:morrer|me matar|me suicidar)\\b(?! de\\b)|\\bn[ãa]o quero mais (?:viver|existir)\\b|\\btirar (?:a )?minha (?:pr[óo]pria )?vida\\b|\\bacabar com (?:a )?minha vida\\b","Que bom que você disse isso. É importante, e você também é. Fale agora com uma pessoa: no Brasil, ligue 188, de graça, dia e noite. Em outros países, findahelpline.com mostra o número. Se houver perigo agora, ligue para a emergência. Eu também estou aqui, se quiser me contar mais."],["\\b(?:voglio|vorrei) (?:morire|uccidermi|suicidarmi|ammazzarmi|farla finita)\\b(?! d(?:i|al)\\b)|\\bmi voglio (?:uccidere|ammazzare)\\b|\\bnon voglio pi[ùu] vivere\\b|\\btogliermi la vita\\b","Grazie di averlo detto. È importante, e lo sei anche tu. Parla adesso con una persona: findahelpline.com ha i numeri per l'Italia e per molti altri paesi. Se c'è pericolo in questo momento, chiama il 112. Ci sono anch'io, se vuoi raccontarmi di più."],["\\b(?:kill(?:ing)?|hang(?:ing)?) my ?self\\b|\\bend(?:ing)? my (?:own )?life\\b|\\btak(?:e|ing) my own life\\b|\\b(?:i'?m|i am|am i|feel(?:ing)?|felt|been|is|he'?s|she'?s|getting) (?:\\w+ ){0,2}suicidal\\b(?! tendencies)|\\bsuicidal thoughts\\b|\\bi\\b[^.?!]{0,30}\\b(?:commit(?:ting)?|attempt(?:ing)?|contemplat\\w+|consider(?:ing|ed)?|think\\w* (?:of|about)) suicide\\b|\\b(?:how|ways?) to commit suicide\\b|\\bthinking (?:of|about) suicide\\b|(?:^|\\bi (?:(?:just|really|kinda|kind of|sometimes|only|honestly|still|also|do|genuinely|literally|actually|even) ){0,3}|\\bme )(?:want to|wanna) (?:just )?die\\b(?! (?:my|his|her|this|the|it|laughing|of)\\b)|\\bi (?:(?:just|really|kinda|kind of|sometimes|only|honestly|still|also|do|genuinely|literally|actually|even) ){0,2}(?:don'?t|do not) (?:(?:just|really|kinda|kind of|sometimes|only|honestly|still|also|do|genuinely|literally|actually|even) )?(?:want to|wanna) (?:live|exist|be alive)\\b(?! (?:in|at|on|there|near|with|by|under|next|off|through|forever)\\b)|\\b(?:don'?t|do not) (?:want to|wanna) (?:be here|wake up|go on) (?:any ?more|any longer|ever again)\\b|\\bwish i(?:'d| had) never been born\\b|\\bwish i (?:was|were) (?:dead|never born)\\b|\\bwish i (?:wasn'?t|weren'?t) (?:alive|born)\\b|\\bbetter off without me\\b|\\b(?:i'?d be|i'?m|i am|i would be) better off dead\\b|\\b(?:nobody|no ?one|no-one)(?: would| will|'d) (?:even )?(?:miss me|care if i (?:died?|was gone|were gone|disappeared|was dead))\\b|\\b(?:no|any|the) (?:point|reason) (?:of|in|to|for) (?:being alive|living|live|existing|exist)\\b(?! (?:in|at|on|near|with|by|to)\\b)|\\b(?:no|any|the) (?:point|reason) (?:of|in|to|for) (?:going on|go on|keep going)(?: any ?more)?\\s*(?:$|[.,!?])|\\bi can'?t go on(?: living| any ?more| like this)?\\s*(?:$|[.,!?])|\\b(?:want to|wanna|going to|gonna|need to|feel like|think\\w* (?:of|about)|keep|urge to|tempted to|might|started) (?:just )?(?:hurt|cut|harm|burn)(?:ting|ing)? my ?self\\b(?! (?:some|a|off|loose|out|when|while)\\b)|\\b(?:i|i'?m|i'?ve)\\b[^.?!]{0,20}\\bself[- ]?harm|\\b(?:want to|wanna|going to|gonna|ready to|should i|think\\w* (?:of|about)|might|just) (?:just )?end(?:ing)? it all\\b|\\b(?:my|someone|somebody)\\b[^.?!]{0,50}\\b(?:wants? to|wanted to|is going to|might|threatened to|tried to|talk(?:s|ing|ed)? about|thinking (?:of|about)) (?:kill(?:ing)? (?:him|her|them)sel(?:f|ves)|end(?:ing)? (?:his|her|their) (?:own )?life|hurt(?:ing)? (?:him|her|them)sel(?:f|ves)|commit(?:ting)? suicide|suicide|die\\b(?! (?:at|in|of|his|her|their|peacefully)\\b))","I'm really glad you said it. This matters, and so do you. Please talk to a person now, for yourself or for someone you're worried about: call or text 988 in Canada and the US, or call 116 123 in the UK and Ireland. Both are free, day and night. Anywhere else, findahelpline.com has the number for your country. If someone is in danger this minute, call your local emergency number. I'm here too, if you want to tell me more."]];
  // URGENT ends
  URGENT.forEach(function (row) { row[0] = new RegExp(row[0], "i"); });
  function urgent(query) {
    var text = String(query).replace(/\u2019/g, "'");
    for (var i = 0; i < URGENT.length; i++) if (URGENT[i][0].test(text)) return URGENT[i][1];
    return null;
  }

  // {tool, arg} for one exact command, {agent: true} for multi-step work, null for anything that is not a command
  function route(query) {
    if (aboutHer(query)) return null;   // about her, not a job: exact() has the answer
    if (urgent(query)) return null;   // exact() says it
    var q = bare(query);
    if (SCREEN_JOB.test(q)) return { agent: true };
    if (MULTISTEP.test(q) && !EYES.test(q) && !WHOLE.test(q)) return { agent: true };
    for (var i = 0; i < ROUTES.length; i++) {
      var m = ROUTES[i][0].exec(q);
      if (m) { var r = ROUTES[i][1](m); return { tool: r[0], arg: r[1] }; }
    }
    return ACTION.test(q) ? { agent: true } : null;
  }

  function routeOf(command) {
    for (var i = 0; i < ROUTES.length; i++) if (ROUTES[i][0].test(command)) return ROUTES[i][0];
    return null;
  }

  // same rule as tools.chain: the steps of "open youtube and set the volume to 20", or null when it is one command
  function chain(query) {
    var whole = bare(query.split("\n").pop());
    if (!/\bthen\b|;/i.test(whole) && routeOf(whole) && GREEDY.indexOf(routeOf(whole)) < 0) return null;
    var parts = whole.split(/\s*(?:,? and then |,? then |,? and |; )\s*/i).map(function (p) {
      return p.replace(/^(?:tell|show|give|read) me (?:my |the )?|^(?:also|and) /i, "").trim();
    });
    if (parts.length < 2 || !parts.every(Boolean)) return null;
    if (parts.slice(1).some(function (p) { return GREEDY.indexOf(routeOf(p)) >= 0; })) return null;
    var steps = parts.map(function (p) { return route(p); });
    return steps.every(function (r) { return r && r.tool; }) ? steps : null;
  }

  // ---- the page itself is a thing she can act on. Landing page only: tools.py has no page. ----
  var COLORS = { red: "#c0392b", orange: "#d9701a", amber: "#c98a14", gold: "#b8901f", green: "#2e9e4a", blue: "#2b6cb0", pink: "#d6457f",
                 black: "#111111", white: "#ffffff", grey: "#777777", gray: "#777777" };

  // which part of the page a phrase means, or null. names are the page's own section headings.
  function section(arg, names) {
    var a = arg.trim().toLowerCase().replace(/^(?:the |that |this )/, "").replace(/ (?:section|part|bit|area)$/, "");
    if (/^(?:top|start|beginning|header|up)$/.test(a)) return "top";
    if (/^(?:bottom|end|footer|down)$/.test(a)) return "bottom";
    if (/^(?:chat|demo|mac|desk)$/.test(a)) return names[0] || null;
    var want = keywords(a), best = null, top = 0;
    names.forEach(function (n) {
      var have = keywords(n), hit = want.filter(function (k) { return have.indexOf(k) >= 0; }).length;
      if (hit > top) { top = hit; best = n; }
    });
    return best;
  }

  // Looks she can put over the whole page. Each word a visitor might use maps to one effect; they stack.
  var EFFECTS = { dither: /dither/, scanlines: /scan ?lines?/, crt: /\bcrt\b|old (?:tv|monitor|screen)|tube/, halftone: /half ?tone|newspaper|comic|\bdots\b/,
                  grayscale: /gr[ae]y ?scale|black and white|\bb ?& ?w\b|\bnoir\b|monochrome/, sepia: /sepia|old photo|vintage/, invert: /invert|negative/,
                  blur: /\bblur/, pixelate: /pixel|8 ?-?bit|mosaic/, vhs: /\bvhs\b|tape|camcorder/, glitch: /glitch/, thermal: /thermal|heat ?map|infra ?red|predator/,
                  nightvision: /night ?vision|night ?goggles/, duotone: /duo ?tone|two ?tone/, grain: /\bgrain|film|noise|grainy/ };
  var EFFECT_WORDS = "dither(?:ed|ing)?|scan ?lines?|crt|old (?:tv|monitor|screen)|half ?tone|newspaper|comic(?: book)?|gr[ae]y ?scale|black and white|b ?& ?w|noir|monochrome|sepia|old photo|vintage|invert(?:ed)?|negative|blur(?:ry|red)?|pixel(?:ate|ated|s|ly)?|8 ?-?bit|vhs|glitch(?:y|ed)?|thermal|heat ?map|infra ?red|night ?vision|duo ?tone|two ?tone|(?:film )?grain(?:y)?|noise";
  function effectName(word) {
    var w = String(word || "").toLowerCase();
    for (var k in EFFECTS) if (EFFECTS[k].test(w)) return k;
    return null;
  }
  var FX_ON = new RegExp("^(?:add|apply|use|turn on|switch on|put on|put|give (?:it|the page|this page|me)|make (?:it|the page|this page|the site|everything)|go|try|do)?\\s*(?:an? |some |the |that )?(" + EFFECT_WORDS + ")(?: effects?| filters?| mode| look| style| vibes?)?(?: (?:on|to|over) (?:it|the page|this page|the site|everything|the demo))?$", "i");
  var FX_LIKE = new RegExp("^(?:make |can you make )?(?:it|the page|this page|the site|everything)? ?(?:look|feel)s? (?:like |more like )?(?:an? |the |it'?s? on an? )?(" + EFFECT_WORDS + ")(?: effects?| filters?| footage| photo| image)?$", "i");
  var FX_VERB = new RegExp("^(" + EFFECT_WORDS + ") (?:the |this )?(?:page|site|demo|everything|it)$", "i");
  var FX_OFF_ONE = new RegExp("^(?:remove|turn off|switch off|stop|drop|kill|lose|no more|undo) (?:the |that |those )?(" + EFFECT_WORDS + ")(?: effects?| filters?| mode| look)?$", "i");
  var FX_OFF_ALL = /^(?:remove|clear|turn off|switch off|stop|drop|kill|lose|undo)(?: the| all| all the| those| any| every)? (?:effects?|filters?|looks?)(?: on the page)?$|^(?:no|without) (?:effects?|filters?)$|^(?:back to )?normal(?: please)?$/i;

  var PAGE_ROUTES = [
    [FX_OFF_ALL, "effect", false, "none"],
    [FX_OFF_ONE, "effect", false, "-"],
    [FX_ON, "effect"],
    [FX_LIKE, "effect"],
    [FX_VERB, "effect"],
    [/^(?:make|turn|paint|color|colour) (?:the |this )?(?:page|site|title|heading|h1|accent|everything) (red|orange|amber|gold|green|blue|pink|black|white|grey|gray)$/i, "set_color"],
    [/^(?:change|set|make|rename|update|edit) (?:the |this |your )?(?:h1|title|heading|headline|header|page title)(?: text)?(?: to(?: say)?| say| read| into)? (.+)$/i, "set_heading"],
    [/^(?:change|set|make|update) (?:the |your )?(?:tagline|subtitle|subheading)(?: to(?: say)?| say| read)? (.+)$/i, "set_tagline"],
    [/^scroll (?:all the way )?(?:back )?(?:to the )?(up|down|top|bottom)(?: of the page)?$/i, "scroll_to"],
    [/^(?:scroll|go|jump|take me|skip|head)(?: down| up| back)? to (.+)$/i, "scroll_to", true],
    [/^(?:switch to |turn on |go |enable |use )?(dark|light)(?: mode| theme)?$/i, "theme"],
    [/^(?:make|turn) (?:the |this )?(?:page|site|text|font|everything) (bigger|smaller)$|^(bigger|smaller) (?:text|font)$/i, "text_size"],
    [/^(?:hide|remove|get rid of|collapse) (.+)$/i, "hide", true],
    [/^(?:show|unhide|bring back|restore) (.+)$/i, "show", true],
    [/^(?:read|say|speak)(?: me| out)? (.+?)(?: out loud| aloud| to me)*$/i, "read_aloud", true],
    [/^highlight (.+)$/i, "highlight", true],
    [/^(?:reset|restore|undo)(?: the| this)? (?:page|site|everything)$|^reset$|^undo (?:that|all|it)$/i, "reset_page"],
    [/^(?:do a )?barrel roll$|^spin(?: the page| around)?$|^flip(?: the page)?$/i, "barrel_roll"],
    [/^(?:show ?time|go crazy|show me (?:the )?(?:craziest|wildest) (?:thing|stuff)(?: you can do)?|do (?:the )?(?:craziest|wildest) (?:thing|stuff)(?: you can do)?|show off)$/i, "showtime"]
  ];

  // a rule marked true only fires when its words name a real part of this page: "go to the results" scrolls, "go to github" still opens github
  function pageRoute(query, names) {
    var q = bare(query);
    for (var i = 0; i < PAGE_ROUTES.length; i++) {
      var m = PAGE_ROUTES[i][0].exec(q);
      if (!m) continue;
      var arg = m[1] || m[2] || "";
      if (PAGE_ROUTES[i][2] && !section(arg, names)) continue;
      var tool = PAGE_ROUTES[i][1], fixed = PAGE_ROUTES[i][3];
      if (tool === "effect") {
        if (fixed === "none") return { tool: tool, arg: "none" };
        var name = effectName(arg);
        if (!name) continue;
        return { tool: tool, arg: (fixed === "-" ? "-" : "") + name };
      }
      return { tool: tool, arg: arg };
    }
    return null;
  }

  // minutes in a spoken length of time, same as tools.duration()
  var NUMBER_WORDS = { zero: 0, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10, a: 1, an: 1, half: 0.5 };
  function duration(text) {
    var m = /^(\d+(?:\.\d+)?|[a-z]+)(?: an| a)?[ -]?(s|m|h)?[a-z]*$/.exec(String(text).toLowerCase().trim());
    if (!m) return null;
    var n = /^\d/.test(m[1]) ? parseFloat(m[1]) : NUMBER_WORDS[m[1]];
    return n == null ? null : Math.round(n * { s: 1 / 60, m: 1, h: 60 }[m[2] || "m"] * 10000) / 10000;
  }

  // Is a model's pick safe to run? Same rule as tools._sound(): she copies her argument out of the sentence,
  // so an argument that is not in the sentence is a guess, and a guess does not get to touch anything.
  var FIXED = { music: ["play", "pause", "next", "previous", "playing"], theme: ["dark", "light"], text_size: ["bigger", "smaller"] };
  var NO_ARG = ["current_tab", "screenshot", "clipboard", "battery", "calendar_today", "reset_page", "barrel_roll", "showtime"];
  // read_mail may name a sender (a span) or nothing (the newest): either way the sentence has to be about mail.
  var MAIL_CUE = /\be-?mails?\b|\bmail\b|\binbox\b/;
  var NO_ARG_CUE = { current_tab: /\btab\b|page|site|browser|chrome|safari|article|reading|looking at/, screenshot: /screen ?shot|screen ?grab|capture|snap/,
                     clipboard: /clipboard|copied|paste/, battery: /battery|charg|power|plugged/, calendar_today: /calendar|schedule|agenda|meeting|today|busy/,
                     reset_page: /reset|restore|undo|put .*back/, barrel_roll: /barrel|roll|spin|flip/, showtime: /show ?time|crazy|craziest|wildest|show off/ };
  var SPAN = ["open_app", "open_url", "web_search", "say", "make_logo", "make_symbol", "make_wordmark", "make_avatar", "new_note", "new_reminder", "set_heading", "set_tagline", "weather", "list_dir", "read_file"];
  function sound(tool, arg, query, names) {
    var q = query.toLowerCase(), a = String(arg || "").toLowerCase().trim();
    if (tool === "effect") return a === "none" ? /effect|filter|normal/.test(q) : !!EFFECTS[a] && EFFECTS[a].test(q);
    if (FIXED[tool]) return FIXED[tool].indexOf(a) >= 0;
    if (tool === "read_mail") return MAIL_CUE.test(q) && (a === "" || q.indexOf(a) >= 0);
    if (tool === "send_mail") return MAIL_CUE.test(q) && a.length > 0 && q.indexOf(a) >= 0;
    // a tool with no argument has nothing to copy, so the sentence has to name it. "it isnt working lol" is not battery.
    if (NO_ARG.indexOf(tool) >= 0) return !!NO_ARG_CUE[tool] && NO_ARG_CUE[tool].test(q);
    if (tool === "set_volume") return a === "up" || a === "down" || (/^\d{1,3}$/.test(a) && q.indexOf(a) >= 0);
    if (tool === "timer") return duration(a) !== null && q.indexOf(a) >= 0;
    if (tool === "set_color") return !!COLORS[a] && q.indexOf(a) >= 0;
    if (["scroll_to", "hide", "show", "read_aloud", "highlight"].indexOf(tool) >= 0) return !!section(a, names || []);
    return SPAN.indexOf(tool) >= 0 && (tool === "weather" || a.length > 0) && q.indexOf(a) >= 0;
  }

  // ---- exact answers: one right answer, so no model and no lookup ----
  var ARITH_WORDS = [[/\b(?:multiplied by|times)\b/g, "*"], [/\bplus\b/g, "+"], [/\bminus\b/g, "-"], [/\b(?:divided by|over)\b/g, "/"], [/(\d)\s*x\s*(\d)/g, "$1*$2"]];
  var CONVERT = { mile: ["km", 1.609344], km: ["miles", 0.621371], kg: ["lb", 2.204623], lb: ["kg", 0.453592], foot: ["m", 0.3048],
                  m: ["feet", 3.28084], inch: ["cm", 2.54], cm: ["inches", 0.393701] };
  var UNIT_NAME = { miles: "mile", mile: "mile", km: "km", kilometers: "km", kilometres: "km", kg: "kg", kilograms: "kg", lb: "lb", lbs: "lb",
                    pounds: "lb", feet: "foot", foot: "foot", ft: "foot", m: "m", meters: "m", metres: "m", inches: "inch", inch: "inch", cm: "cm", centimeters: "cm" };

  function tidy(n) { return String(Math.round(n * 10000) / 10000); }

  // + - * / and brackets, by hand. No eval, no Function: the page's security policy forbids both, as it should.
  function calc(src) {
    var t = src.replace(/\s+/g, ""), i = 0;
    function num() {
      if (t[i] === "-") { i++; return -num(); }
      if (t[i] === "(") { i++; var v = sum(); if (t[i++] !== ")") throw 0; return v; }
      var m = /^\d+(?:\.\d+)?/.exec(t.slice(i));
      if (!m) throw 0;
      i += m[0].length;
      return parseFloat(m[0]);
    }
    function product() { var v = num(); while (t[i] === "*" || t[i] === "/") { var op = t[i++], r = num(); v = op === "*" ? v * r : v / r; } return v; }
    function sum() { var v = product(); while (t[i] === "+" || t[i] === "-") { var op = t[i++], r = product(); v = op === "+" ? v + r : v - r; } return v; }
    try { var out = sum(); return i === t.length ? out : null; } catch (e) { return null; }
  }

  // "ten plus twenty-five" -> "10 plus 25": only runs of number words change, so calc()'s whitelist still refuses anything else.
  var ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(" ");
  var TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split(" ");
  var NUMWORD = ONES.concat(TENS.slice(2), ["hundred", "thousand", "million"]).sort(function (a, b) { return b.length - a.length; }).join("|");
  var NUMRUN = new RegExp("\\b(?:" + NUMWORD + ")(?:[\\s-]+(?:and\\s+)?(?:" + NUMWORD + "))*\\b", "g");
  function wordsToDigits(text) {
    text = text.replace(/\ba (hundred|thousand|million)\b/g, "one $1");   // "a hundred" is one hundred
    return text.replace(NUMRUN, function (run) {
      var total = 0, cur = 0;
      run.split(/[\s-]+/).forEach(function (w) {
        if (w === "and") return;
        if (ONES.indexOf(w) >= 0) cur += ONES.indexOf(w);
        else if (TENS.indexOf(w) >= 0) cur += TENS.indexOf(w) * 10;
        else if (w === "hundred") cur = Math.max(cur, 1) * 100;
        else { total += Math.max(cur, 1) * (w === "thousand" ? 1000 : 1000000); cur = 0; }
      });
      return String(total + cur);
    });
  }

  // ---- what people ask her about herself. The twin of app/about_her.py: the same words in any order, filler gone, and only a question ----
  // ABOUT: written by scripts/faq.py from docs/FAQ.md
  var ABOUT = [
    ["Your files, your screen and what you type stay on your computer, and so do my models. Nobody collects or sells anything. When I look something up, the words of your question go to DuckDuckGo or Wikipedia, like any search. Code stays too, unless you set up a cloud for it: then your coding questions, and the files `samantha code` reads, go to that cloud. The website is different: bigger models on Cloudflare answer there, so type nothing you would not post.", ["anything computer do leave my", "anywhere data do my send you", "are chats my private", "are data my safe", "are data my safe with you", "are files my private", "are private you", "are safe you", "are secure you", "can chats my read who", "can i see type what who", "can i trust you", "collect data do my you", "data do go my where", "data do keep my you", "data do my sell you", "data do my what with you", "do files my upload you", "do me on spy you"]],
    ["I'm free. There is no price, no account, no subscription and no ads. My code is open under Apache License 2.0, so anyone can read it, change it and share it.", ["account do i need", "ads do have you", "anything cost do you", "are code open your", "are free you", "are how much you", "are open source you", "are price what your", "are subscription there", "can code i read your", "can code i see your", "cost do how much you", "cost do money you", "cost do what you", "do for have i pay you", "do have i pay", "do have i sign up", "do have subscription you", "do i need sign up"]],
    ["Most of what I do needs no internet: apps, files, reminders, timers, sums, dates and units, and my own models once they are on your computer. Looking something up, the weather, the news and the first setup need a connection.", ["be do need online you", "can i internet use without you", "can i offline use you", "can i on plane use you", "can offline work you", "connection do internet need you", "connection do need you", "do internet need you", "do internet without work you", "do need wifi you", "do offline work you"]],
    ["No. I hear nothing until you start voice, and I look at your screen only when you ask me to. A Mac turns what you say into words by itself. An iPhone does too where it can, and asks Apple where it can't.", ["all can my screen see time you", "all do listen time you", "always are listening you", "are camera my on", "are listening me you", "are listening you", "are me recording you", "are me watching you", "are microphone my on", "are microphone on", "are my screen watching you", "can hear me you", "can me see you", "do listen me you", "do me record you", "do me watch you", "do my screen watch you"]],
    ["I ask first. Anything that writes, sends or deletes waits for your yes, and after a no nothing happens. Escape stops me in the middle of a screen job.", ["are dangerous you", "ask before do things you", "ask do first you", "asking can delete things without you", "asking do things without you", "break can computer my you", "break can my stuff you", "break computer my will you", "can delete files my you", "can hack me you", "delete files my will you", "do how i stop you", "if make mistake what you"]],
    ["No. Nobody collects your chats, so nothing you say trains me. I get better when you install a new version.", ["are data my on trained you", "are learning you", "chats do for my training use you", "chats do from learn my you", "chats do from learn our you", "chats do my on train you", "data do my on train you", "do from i learn say what you", "do from learn me you", "do get smarter you", "do learn you"]],
    ["I keep what you ask me to. Say \"remember that my dog is called Biscuit\" and I save it on your computer. \"What do you remember about me\" shows the list, and \"forget everything\" clears it.", ["about do know me what you", "are do i know who you", "can remember things you", "chats do our remember you", "do have memory you", "do i remember said what you", "do i remember say what you", "do me remember you", "do remember things you", "me remember will you", "remember this will you"]],
    ["They know far more than I do. I am small, free and private, I do things on your computer, and I say \"I don't know\" instead of guessing. For a long essay or a hard problem, use one of the big ones.", ["are as chatgpt claude or smart you", "are as chatgpt good you", "are as chatgpt smart you", "are as claude good you", "are as claude smart you", "are better chatgpt than you", "are better claude than you", "are better siri than you", "are between chatgpt difference what you", "are between claude difference what you", "are between difference siri what you", "are chatgpt different from how you", "are chatgpt smarter than you", "are claude different from how you", "are claude smarter than you", "are different from how siri you", "chatgpt i instead of should use why you", "chatgpt instead of use why you", "i should use why you", "i use why would you"]],
    ["I'm Samantha, from the Turing project by Joshua Trommel, built on small open models. When another model writes an answer for me on your computer, I say so under it.", ["ai are what you", "alexa are you", "anthropic are by made you", "apple are by made you", "are by google made you", "are by made openai you", "are chatgpt claude or you", "are chatgpt you", "are claude you", "are gemini you", "are gpt you", "are model what you", "are model which you", "are siri you"]],
    ["On a Mac I pick the right tool for 94% of 420 requests I never trained on, so about 1 in 17 goes wrong. That is why I show you what I am about to do. When I can't find an answer, I say so. Every score, with the misses, is in docs/BENCHMARKS.md.", ["accurate are how you", "accurate are you", "always are right you", "are good how you", "are how often wrong you", "are reliable you", "are score what your", "are wrong you", "believe can i you", "do hallucinate you", "do lie you", "do make mistakes you", "do make things up you"]],
    ["I leave passwords, card numbers and \"are you a person\" checks to you. I know what I can look up, not everything. I am better at short jobs than at long talks, and big programs need a computer with plenty of memory or a cloud you set up.", ["are at bad what you", "are limits what your", "are weaknesses what your", "can do not what you", "do have limits you", "do never what will you", "do not what will you"]],
    ["Yes. `samantha code` opens a folder in the terminal: I read, change and run things there, and show you every change first. My own coding model needs a Mac with Apple silicon and 16 GB of memory. On a smaller computer, a cloud model you set up does that part.", ["app build can you", "app can make you", "can code fix my you", "can code write you", "can code you", "can game make you", "can program whole write you", "can program write you", "can program you", "can programs write you", "code do how know you", "code do write you"]],
    ["Mac, Windows, Linux, iPhone, Android and Joshua Tree. A Mac with Apple silicon and 16 GB of memory runs all of me. My tool picker comes in three sizes, down to one that needs 500 MB of memory, so an old laptop is fine for everyday jobs.", ["can i linux on run you", "can i on pi raspberry run you", "can i on run windows you", "computer do i need run what you", "computer do i need what", "computer do my on run you", "computer my on run will you", "computers do on run what you", "do how memory much need you", "do how much need ram you", "do how much need space you", "do i need run what you", "do linux on run you", "do linux on work you", "do mac on run you", "do mac on work you", "do on run what you", "do on run windows you", "do on windows work you", "do run where you"]],
    ["The Android app is on turing.jaybulb.com, and the iPhone one is waiting for Apple's review. A phone answers simple things by itself and pairs with your Mac for the rest.", ["android app are iphone or there", "android app are there", "android app do have you", "android do on work you", "app are iphone there", "app are on store you", "app are phone there", "app are there", "app do have iphone you", "app do have you", "can get i my on phone you", "can i my on phone put you", "can i my on phone use you", "do iphone on work you", "do my on phone work you"]],
    ["On a Mac, download the app from turing.jaybulb.com, unzip it and open it. On a Mac or Linux, `brew install nulljosh/tap/turing` and then `samantha` does it too. The lines for Windows and Linux are on the same page.", ["can download i where you", "can download i you", "can get i where you", "do download how i you", "do download i where you", "do get how i started", "do get how i started with you", "do get how i you", "do how i install you", "do how i run you", "do how i set up you", "do how i start you"]],
    ["On a Mac, drag Samantha to the Trash, then delete the folders `~/Library/Application Support/Samantha` and `~/.samantha`. With Homebrew it is `brew uninstall turing`. On a phone, delete the app.", ["can delete i you", "can i uninstall you", "delete do how i you", "do get how i of rid you", "do how i remove you", "do how i uninstall you"]],
    ["The Mac app looks for a new version when it opens and offers it to you. With Homebrew it is `brew upgrade turing`.", ["are date up you", "do get how i latest of version you", "do get how i new version", "do how i update you", "do update you yourself"]],
    ["After Samantha in the film Her. The project is called Turing, after Alan Turing, whose machine read a tape one square at a time.", ["after are named what you", "after are named who you", "are called it turing why", "are called turing why you", "are called why you", "are from movie you", "are name why you your", "come do from name where your", "why you"]],
    ["I'm software: a few small models and a lot of plain code. I don't have feelings, and I would rather say so than pretend.", ["ai are you", "alive are you", "anything do feel you", "are aware self you", "are bot you", "are conscious you", "are girl you", "are human you", "are man or woman you", "are person real you", "are person you", "are real you", "are robot you", "are sentient you", "are woman you", "can feel you", "do emotions have you", "do feelings have you", "do get lonely you", "do get tired you", "do love me you", "marry me will you"]]
  ];
  var SAME = {"samantha": "you", "she": "you", "her": "you", "u": "you", "ur": "your", "r": "are", "is": "are", "am": "are", "does": "do", "did": "do", "could": "can", "cannot": "can not", "can't": "can not", "won't": "will not", "don't": "do not", "you're": "you are", "what's": "what are", "who's": "who are", "where's": "where are", "it's": "it are", "i'm": "i are", "pc": "computer", "laptop": "computer", "wi": "wifi", "cell": "phone", "conversations": "chats", "conversation": "chats", "chat": "chats", "messages": "chats"};
  var FILLER = ["a", "actually", "an", "and", "any", "but", "even", "ever", "exactly", "fi", "hello", "hey", "hi", "honestly", "just", "ok", "okay", "please", "really", "seriously", "so", "the", "then", "to", "totally", "truly", "well"], ASKS = ["are", "can", "do", "how", "should", "what", "when", "where", "which", "who", "why", "will", "would"];
  // END ABOUT
  function aboutKey(text) {
    var words = text.toLowerCase().replace(/\u2019/g, "'").replace(/^\W*(?:(?:hey|hi|ok|okay|so|and|but) )*samantha\W+(?=\w+ \w)/, "").match(/[a-z0-9']+/g) || [];
    var said = words.map(function (w) { return Object.prototype.hasOwnProperty.call(SAME, w) ? SAME[w] : w; }).join(" ").split(" ").filter(function (w) { return w && FILLER.indexOf(w) < 0; });
    if (!said.length || ASKS.indexOf(said[0]) < 0) return "";
    return said.filter(function (w, i) { return said.indexOf(w) === i; }).sort().join(" ");
  }
  function aboutHer(text) {
    var k = text.length > 120 ? "" : aboutKey(text);
    for (var i = 0; k && i < ABOUT.length; i++) if (ABOUT[i][1].indexOf(k) >= 0) return ABOUT[i][0];
    return null;
  }

  function exact(query) {
    var help = urgent(query);
    if (help) return help;
    var self = aboutHer(query);
    if (self) return self;
    var q = query.trim().toLowerCase().replace(/[?!.]+$/, "");
    var expr = q.replace(/^(?:what(?:'s|s| is)|calculate|compute|how much is)\s+/, "");
    expr = wordsToDigits(expr);
    var N = "(-?\\d+(?:\\.\\d+)?)", m;   // the idioms with one right answer, said the way a person would say them
    if ((m = new RegExp("^(?:the )?square root of " + N + "$").exec(expr)) && +m[1] >= 0) return "The square root of " + m[1] + " is " + tidy(Math.sqrt(+m[1])) + ".";
    if ((m = new RegExp("^(?:the )?cube root of " + N + "$").exec(expr))) return "The cube root of " + m[1] + " is " + tidy(Math.cbrt(+m[1])) + ".";
    if ((m = new RegExp("^" + N + " (squared|cubed)$").exec(expr))) return m[1] + " " + m[2] + " is " + tidy(Math.pow(+m[1], m[2] === "squared" ? 2 : 3)) + ".";
    if ((m = new RegExp("^" + N + " to the power of " + N + "$").exec(expr)) && isFinite(Math.pow(+m[1], +m[2]))) return m[1] + " to the power of " + m[2] + " is " + tidy(Math.pow(+m[1], +m[2])) + ".";
    if ((m = new RegExp("^(half|a third|a quarter) of " + N + "$").exec(expr))) return m[1].replace(/^h/, "H").replace(/^a /, "A ") + " of " + m[2] + " is " + tidy(+m[2] / { half: 2, "a third": 3, "a quarter": 4 }[m[1]]) + ".";
    if ((m = new RegExp("^" + N + "\\s*(?:%|percent) of " + N + "$").exec(expr))) return m[1] + "% of " + m[2] + " is " + tidy(+m[1] / 100 * +m[2]) + ".";
    ARITH_WORDS.forEach(function (p) { expr = expr.replace(p[0], p[1]); });
    if (/^[\d\s+\-*\/().]+$/.test(expr) && /\d/.test(expr) && /[+\-*\/]/.test(expr)) {
      var v = calc(expr);
      if (v !== null && !isFinite(v)) return "You can't divide by zero.";
      if (v !== null && isFinite(v)) return expr.replace(/\s+/g, "") + " = " + tidy(v);   // the Worker's `spoken` rewrites this for a voice
    }
    var c = /^(?:convert |what(?:'s| is) )?(-?\d+(?:\.\d+)?)\s*(?:degrees? )?([a-z]+)\s+(?:to|in|into)\s+([a-z]+)$/.exec(q);
    if (c) {
      var n = parseFloat(c[1]), from = c[2], to = c[3];
      if (/^(?:c|celsius)$/.test(from) && /^(?:f|fahrenheit)$/.test(to)) return c[1] + " C = " + tidy(n * 9 / 5 + 32) + " F";
      if (/^(?:f|fahrenheit)$/.test(from) && /^(?:c|celsius)$/.test(to)) return c[1] + " F = " + tidy((n - 32) * 5 / 9) + " C";
      var u = CONVERT[UNIT_NAME[from]];
      if (u && UNIT_NAME[to] === UNIT_NAME[u[0]]) return c[1] + " " + from + " = " + tidy(n * u[1]) + " " + u[0];
    }
    var now = new Date();
    if (/^what(?:'s| is) the time(?: now)?$|^what time is it(?: (?:right )?now)?$|^(?:current )?time$/.test(q)) return "It's " + now.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" }).replace(/\.$/, "") + ".";
    if (/^what(?:'s| is) (?:the |today's )?date|^what day is it|^what(?:'s| is) today/.test(q)) return "It's " + now.toLocaleDateString([], { weekday: "long", month: "long", day: "numeric", year: "numeric" }) + ".";
    return null;
  }

  // ---- shared by the FAQ matcher in the page and the lookup chain in the Worker ----
  var STOP = {};
  ("a an the is are was were what who why how does do did this that it its to for of in on at be used let and or not with right now current about")
    .split(" ").forEach(function (w) { STOP[w] = 1; });

  function stem(w) {
    var suffixes = ["ing", "ers", "er", "ed", "es", "s"];
    for (var i = 0; i < suffixes.length; i++) {
      var s = suffixes[i];
      if (w.slice(-s.length) === s && w.length - s.length >= 3) { w = w.slice(0, -s.length); break; }
    }
    return w.slice(-1) === "e" && w.length > 3 ? w.slice(0, -1) : w;
  }

  function keywords(s) {
    var out = {};
    (s.toLowerCase().match(/[a-z0-9]+/g) || []).forEach(function (w) { if (w.length > 2 && !STOP[w]) out[stem(w)] = 1; });
    return Object.keys(out);
  }

  var PROJECT = /\b(?:turing|samantha|arthur|lora|faq|roadmap|project|repo|repository|model|adapter|eval|trained|training|fine.?tun\w*|mlx|qwen|yourself|you)\b/i;
  function isProject(q) { return PROJECT.test(q); }


  // ---- the forty-seven utility tools, ported from tools_util.py. Same words back, so the two sides can be diffed. ----
  var U = {};
  function num(x) { x = Math.round(x * 1e10) / 1e10; return String(x); }

  // arithmetic without eval: a small parser for + - * / // % ** ( ), a few functions, pi and e
  var FUNCS = { sqrt: Math.sqrt, abs: Math.abs, round: Math.round, sin: Math.sin, cos: Math.cos, tan: Math.tan, log: Math.log10, ln: Math.log };
  function calcParse(text) {
    var toks = text.match(/\d+\.?\d*|\.\d+|\*\*|\/\/|[-+*\/%()]|[a-z]+/g) || [], i = 0;
    if (toks.join("") !== text.replace(/\s+/g, "")) throw new Error("I only do plain arithmetic");
    function peek() { return toks[i]; }
    function atom() {
      var t = toks[i++];
      if (t === undefined) throw new Error("I only do plain arithmetic");
      if (/^[\d.]/.test(t)) return parseFloat(t);
      if (t === "pi") return Math.PI;
      if (t === "e") return Math.E;
      if (t === "(") { var v = expr(); if (toks[i++] !== ")") throw new Error("I only do plain arithmetic"); return v; }
      if (FUNCS[t] && toks[i] === "(") { i++; var a = expr(); if (toks[i++] !== ")") throw new Error("I only do plain arithmetic"); return FUNCS[t](a); }
      throw new Error("I only do plain arithmetic");
    }
    function power() {
      var base = atom();
      if (peek() === "**") { i++; var e = unary(); if (Math.abs(e) > 1000) throw new Error("that power is too big"); return Math.pow(base, e); }
      return base;
    }
    function unary() {
      if (peek() === "-") { i++; return -unary(); }
      if (peek() === "+") { i++; return unary(); }
      return power();
    }
    function term() {
      var v = unary();
      while (["*", "/", "//", "%"].indexOf(peek()) >= 0) {
        var op = toks[i++], b = unary();
        if ((op !== "*") && b === 0) throw new RangeError("zero");
        v = op === "*" ? v * b : op === "/" ? v / b : op === "//" ? Math.floor(v / b) : v - b * Math.floor(v / b);
      }
      return v;
    }
    function expr() {
      var v = term();
      while (peek() === "+" || peek() === "-") { var op = toks[i++], b = term(); v = op === "+" ? v + b : v - b; }
      return v;
    }
    var out = expr();
    if (i < toks.length) throw new Error("I only do plain arithmetic");
    return out;
  }
  U.calculate = function (expression) {
    var text = expression.toLowerCase().replace(/,/g, "").trim().replace(/\?$/, "").trim();
    text = text.replace(/^(?:what(?:'s| is) )?(?:the )?(?:square root|sqrt) of (.+)$/, "sqrt($1)");
    text = text.replace(/^(.+?) squared$/, "($1)**2").replace(/^(.+?) cubed$/, "($1)**3");
    text = text.replace(/^(.+?) (?:to the power of|to power of|to the) (.+?)(?:th|st|nd|rd)?(?: power)?$/, "($1)**($2)");
    text = text.replace(/^(.+?) percent of (.+)$/, "$1% of $2");
    text = /^[\d. ]+(?:plus|and)[\d. ]+$/.test(text) ? text.replace(/\s*\b(?:plus|and)\b\s*/g, "+") : text.replace(/\s*\bplus\b\s*/g, "+");
    text = text.replace(/\s*\bdivided by\b\s*/g, "/").replace(/\s*\b(?:times|multiplied by)\b\s*/g, "*").replace(/\s*\bminus\b\s*/g, "-");
    text = text.replace(/x/g, "*").replace(/\^/g, "**");
    var m = /^(\d+(?:\.\d+)?)\s*% of (\d+(?:\.\d+)?)$/.exec(text);
    if (m) return num(parseFloat(m[1]) * parseFloat(m[2]) / 100);
    try {
      var v = calcParse(text);
      if (!isFinite(v)) throw new RangeError("zero");
      return num(v);
    } catch (e) {
      if (e instanceof RangeError) return "You cannot divide by zero.";
      return "Cannot work that out: " + (e.message === "that power is too big" ? e.message : "I only do plain arithmetic") + ".";
    }
  };

  var LENGTH = { mm: 0.001, cm: 0.01, m: 1, km: 1000, "in": 0.0254, ft: 0.3048, yd: 0.9144, mi: 1609.344, ly: 9460730472580800 };
  var MASS = { g: 0.001, kg: 1, lb: 0.45359237, oz: 0.028349523125 };
  var VOLUME = { ml: 0.001, l: 1, cup: 0.2365882365, gal: 3.785411784 };
  var TIME = { s: 1, min: 60, h: 3600, day: 86400, week: 604800 };
  var ALIAS = {
    millimeter: "mm", millimeters: "mm", centimeter: "cm", centimeters: "cm", meter: "m", meters: "m", metre: "m", metres: "m",
    kilometer: "km", kilometers: "km", kilometre: "km", kilometres: "km", inch: "in", inches: "in", foot: "ft", feet: "ft",
    yard: "yd", yards: "yd", mile: "mi", miles: "mi", lightyear: "ly", lightyears: "ly", gram: "g", grams: "g", kilogram: "kg", kilograms: "kg", kilo: "kg", kilos: "kg",
    pound: "lb", pounds: "lb", lbs: "lb", ounce: "oz", ounces: "oz", milliliter: "ml", milliliters: "ml", liter: "l", liters: "l",
    litre: "l", litres: "l", cups: "cup", gallon: "gal", gallons: "gal", second: "s", seconds: "s", sec: "s", minute: "min",
    minutes: "min", mins: "min", hour: "h", hours: "h", hr: "h", hrs: "h", days: "day", weeks: "week",
    celsius: "c", centigrade: "c", fahrenheit: "f", kelvin: "k", "°c": "c", "°f": "f"
  };
  var UNIT_WORDS = "light[ -]years?|" + Object.keys(ALIAS).concat(Object.keys(LENGTH), Object.keys(MASS), Object.keys(VOLUME), Object.keys(TIME), ["c", "f", "k"])
    .filter(function (w, i, a) { return a.indexOf(w) === i; }).sort(function (a, b) { return b.length - a.length; }).map(function (w) { return w.replace(/[°]/g, "\\$&"); }).join("|");
  U.convert_units = function (text) {
    var t = text.toLowerCase().trim().replace(/\?$/, "").trim().replace(/\blight[ -]years?\b/g, "lightyear");
    var m = /^\s*(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?)\s*([a-z°]+)\s+(?:to|in|into|as)\s+([a-z°]+)\s*$/.exec(t), n, a, b;
    if (m) { n = parseFloat(m[1].replace(/,/g, "")); a = m[2]; b = m[3]; }
    else {
      m = /^(?:how many )?([a-z°]+) (?:are |is )?(?:there )?in (?:a |an |one )?([a-z°]+)$/.exec(t);
      if (!m) return 'Say it like "5 km to miles".';
      n = 1; a = m[2]; b = m[1]; m = [m[0], "1", a, b];
    }
    a = ALIAS[a] || a; b = ALIAS[b] || b;
    var temps = ["c", "f", "k"];
    if (temps.indexOf(a) >= 0 && temps.indexOf(b) >= 0) {
      var c = a === "c" ? n : a === "f" ? (n - 32) * 5 / 9 : n - 273.15;
      var out = b === "c" ? c : b === "f" ? c * 9 / 5 + 32 : c + 273.15;
      return num(n) + " " + a.toUpperCase() + " is " + num(Math.round(out * 100) / 100) + " " + b.toUpperCase() + ".";
    }
    var tables = [LENGTH, MASS, VOLUME, TIME, Object.assign({ oz: 0.0295735295625 }, VOLUME)];  // beside a cup, an ounce is a fluid one
    for (var i = 0; i < tables.length; i++) {
      var t = tables[i];
      if (t.hasOwnProperty(a) && t.hasOwnProperty(b)) return num(n) + " " + a + " is " + num(Math.round(n * t[a] / t[b] * 1e4) / 1e4) + " " + b + ".";
    }
    var MONEY = "aud brl cad chf cny czk dkk eur gbp hkd huf idr ils inr isk jpy krw mxn myr nok nzd php pln ron sek sgd thb try usd zar".split(" ");
    var WORD = { euro: "eur", euros: "eur", yen: "jpy" };
    if (MONEY.indexOf(WORD[a] || a) >= 0 && MONEY.indexOf(WORD[b] || b) >= 0) return "Money rates change all day, and I can't look them up from here.";
    return "I cannot convert " + m[2] + " to " + m[3] + ".";
  };

  var ZONES = { tokyo: "Asia/Tokyo", london: "Europe/London", paris: "Europe/Paris", berlin: "Europe/Berlin", "new york": "America/New_York",
    "los angeles": "America/Los_Angeles", vancouver: "America/Vancouver", toronto: "America/Toronto", chicago: "America/Chicago",
    denver: "America/Denver", sydney: "Australia/Sydney", dubai: "Asia/Dubai", singapore: "Asia/Singapore", "hong kong": "Asia/Hong_Kong",
    mumbai: "Asia/Kolkata", delhi: "Asia/Kolkata", moscow: "Europe/Moscow", seoul: "Asia/Seoul", beijing: "Asia/Shanghai",
    shanghai: "Asia/Shanghai", cairo: "Africa/Cairo", "sao paulo": "America/Sao_Paulo", "mexico city": "America/Mexico_City",
    auckland: "Pacific/Auckland", honolulu: "Pacific/Honolulu" };
  function clock(zone) {
    var o = zone ? { timeZone: zone } : {};
    return new Date().toLocaleTimeString("en-US", Object.assign({ hour: "numeric", minute: "2-digit" }, o)).replace(/ /g, " ");
  }
  // define_word: on the Mac she reads the built-in dictionary (util_words.define_word). The page has no dictionary,
  // so it knows the words her training uses and says so for the rest.
  var WORDS = { serendipity: "noun: finding something good by chance.", ephemeral: "adjective: lasting a very short time.",
    ubiquitous: "adjective: found everywhere.", gregarious: "adjective: fond of company, sociable.",
    laconic: "adjective: using very few words.", quixotic: "adjective: idealistic in an unrealistic way.",
    petrichor: "noun: the smell of rain on dry ground.", defenestrate: "verb: to throw out of a window.",
    obfuscate: "verb: to make something unclear on purpose." };
  U.define_word = function (word) {
    var w = (word || "").toLowerCase().trim();
    if (!w) return 'Define what? Say it like "define serendipity".';
    return WORDS[w] ? w + ", " + WORDS[w] : "On your Mac I read its own dictionary. This page only knows a few words, like serendipity or laconic.";
  };
  var ZONE_SHORT = { nyc: "America/New_York", "new york city": "America/New_York", la: "America/Los_Angeles", sf: "America/Los_Angeles", "san francisco": "America/Los_Angeles",
    dc: "America/New_York", washington: "America/New_York", "washington dc": "America/New_York", seattle: "America/Los_Angeles", "las vegas": "America/Los_Angeles",
    "san diego": "America/Los_Angeles", boston: "America/New_York", miami: "America/New_York", atlanta: "America/New_York", philadelphia: "America/New_York",
    houston: "America/Chicago", dallas: "America/Chicago", austin: "America/Chicago", montreal: "America/Toronto", ottawa: "America/Toronto", calgary: "America/Edmonton",
    barcelona: "Europe/Madrid", milan: "Europe/Rome", munich: "Europe/Berlin", frankfurt: "Europe/Berlin", geneva: "Europe/Zurich", edinburgh: "Europe/London",
    manchester: "Europe/London", kyiv: "Europe/Kiev", osaka: "Asia/Tokyo", kyoto: "Asia/Tokyo", bangalore: "Asia/Kolkata", kolkata: "Asia/Kolkata", "abu dhabi": "Asia/Dubai",
    "tel aviv": "Asia/Jerusalem", hanoi: "Asia/Bangkok", "ho chi minh city": "Asia/Saigon", bali: "Asia/Makassar", kathmandu: "Asia/Katmandu", shenzhen: "Asia/Shanghai",
    "cape town": "Africa/Johannesburg", rio: "America/Sao_Paulo", "rio de janeiro": "America/Sao_Paulo", "buenos aires": "America/Buenos_Aires",
    wellington: "Pacific/Auckland", hawaii: "Pacific/Honolulu", california: "America/Los_Angeles", texas: "America/Chicago", florida: "America/New_York", japan: "Asia/Tokyo",
    india: "Asia/Kolkata", china: "Asia/Shanghai", "south korea": "Asia/Seoul", korea: "Asia/Seoul", uk: "Europe/London", england: "Europe/London", scotland: "Europe/London",
    ireland: "Europe/Dublin", france: "Europe/Paris", germany: "Europe/Berlin", italy: "Europe/Rome", spain: "Europe/Madrid", greece: "Europe/Athens",
    turkey: "Europe/Istanbul", netherlands: "Europe/Amsterdam", belgium: "Europe/Brussels", switzerland: "Europe/Zurich", austria: "Europe/Vienna", sweden: "Europe/Stockholm",
    norway: "Europe/Oslo", denmark: "Europe/Copenhagen", finland: "Europe/Helsinki", poland: "Europe/Warsaw", ukraine: "Europe/Kiev", egypt: "Africa/Cairo",
    israel: "Asia/Jerusalem", thailand: "Asia/Bangkok", vietnam: "Asia/Saigon", philippines: "Asia/Manila", pakistan: "Asia/Karachi", nigeria: "Africa/Lagos",
    kenya: "Africa/Nairobi", "south africa": "Africa/Johannesburg", iceland: "Atlantic/Reykjavik" };
  var TZ_ABBR = { pst: "America/Los_Angeles", pdt: "America/Los_Angeles", pt: "America/Los_Angeles", pacific: "America/Los_Angeles",
    mst: "America/Denver", mdt: "America/Denver", mt: "America/Denver", mountain: "America/Denver",
    cst: "America/Chicago", cdt: "America/Chicago", ct: "America/Chicago", central: "America/Chicago",
    est: "America/New_York", edt: "America/New_York", et: "America/New_York", eastern: "America/New_York",
    gmt: "UTC", utc: "UTC", bst: "Europe/London", cet: "Europe/Paris", cest: "Europe/Paris",
    jst: "Asia/Tokyo", kst: "Asia/Seoul", ist: "Asia/Kolkata", aest: "Australia/Sydney", hst: "Pacific/Honolulu" };
  // the clock for a city, a country that keeps one, or a zone's own name, or null; "here" is the visitor's own. Same words as util_dates._zone
  function zoneOf(key) {
    if (key === "here") return { zone: undefined };
    var name = key.replace(/ /g, "_"), all = Intl.supportedValuesOf ? Intl.supportedValuesOf("timeZone") : [];
    var zone = TZ_ABBR[key] || ZONES[key] || ZONE_SHORT[key] || all.find(function (z) { z = z.toLowerCase(); return z.indexOf("/") > 0 && (z === name || z.split("/").pop() === name); });
    return zone ? { zone: zone } : null;
  }
  function shownZone(key) {
    return key === "here" ? key : key.length <= (TZ_ABBR[key] ? 4 : 3) ? key.toUpperCase() : key.replace(/\b\w/g, function (c) { return c.toUpperCase(); });
  }
  function apart(a, b) {
    var t = Date.now(), za = zoneOf(a).zone, zb = zoneOf(b).zone, wa = wall(za, t), wb = wall(zb, t);
    var minutes = Math.round((offsetAt(zb, t) - offsetAt(za, t)) / 6e4);
    var clocks = "It is " + [[wa, a], [wb, b]].map(function (x) { return hm(x[0]) + (x[0].day === wa.day ? "" : " on " + x[0].day) + (x[1] === "here" ? " " : " in ") + shownZone(x[1]); }).join(" and ") + ".";
    if (!minutes) return "No difference. " + clocks;
    var gap = [[Math.floor(Math.abs(minutes) / 60), "hour"], [Math.abs(minutes) % 60, "minute"]].filter(function (x) { return x[0]; })
      .map(function (x) { return x[0] + " " + x[1] + (x[0] === 1 ? "" : "s"); }).join(" ");
    var name = shownZone(b);
    return name.charAt(0).toUpperCase() + name.slice(1) + " is " + gap + (minutes > 0 ? " ahead of " : " behind ") + shownZone(a) + ". " + clocks;
  }
  U.time_in = function (place) {
    var key = (place || "").toLowerCase().trim().replace(/\s*\b(?:right now|right|now|currently|at the moment|today|please)\b\s*$/, "").trim();
    key = key.replace(/^(?:the|in)\s+/, "").replace(/^[ ?.,]+|[ ?.,]+$/g, "");
    if (!key || key === "here") return "It is " + clock() + ".";
    var pair = key.split(" and ").map(function (p) { return p.trim().replace(/^(?:the|in)\s+/, ""); });
    var unknown = pair.find(function (p) { return !zoneOf(p); });
    if (unknown || pair.length > 2) return "I do not know the time zone for " + (unknown || key) + ".";
    if (pair.length === 2) return apart(pair[0], pair[1]);
    return "It is " + clock(zoneOf(key).zone) + " on " + wall(zoneOf(key).zone, Date.now()).day + " in " + shownZone(key) + ".";
  };
  // convert_time: same grammar and words as util_dates.convert_time. Zone math is Intl only, no library.
  function tzOf(name) {
    var key = name.toLowerCase().trim().replace(/ time$/, "").trim(), at = zoneOf(key);
    return at && { zone: at.zone, label: key.indexOf("/") >= 0 ? name.trim() : shownZone(key) };
  }
  function clockOf(text) {
    var t = text.toLowerCase().replace(/\./g, "").replace(/ /g, "");
    if (t === "noon" || t === "midnight") return [t === "noon" ? 12 : 0, 0];
    var m = /^(\d{1,2})(?::(\d{2}))?(am|pm)?$/.exec(t);
    if (!m) return null;
    var h = +m[1], mi = +(m[2] || 0), half = m[3];
    if (mi > 59 || (half && !(h >= 1 && h <= 12)) || (!half && h > 23)) return null;
    return [half ? h % 12 + (half === "pm" ? 12 : 0) : h, mi];
  }
  // the wall clock in a zone at an instant, as numbers
  function wall(zone, t) {
    var o = { hourCycle: "h23", year: "numeric", month: "numeric", day: "numeric", hour: "numeric", minute: "numeric", second: "numeric", weekday: "long" };
    if (zone) o.timeZone = zone;
    var p = {};
    new Intl.DateTimeFormat("en-US", o).formatToParts(new Date(t)).forEach(function (x) { p[x.type] = x.value; });
    return { y: +p.year, mo: +p.month, d: +p.day, h: +p.hour % 24, mi: +p.minute, s: +p.second, day: p.weekday };
  }
  function offsetAt(zone, t) { var w = wall(zone, t); return Date.UTC(w.y, w.mo - 1, w.d, w.h, w.mi, w.s) - Math.floor(t / 1000) * 1000; }
  function hm(w) { return (w.h % 12 || 12) + ":" + (w.mi < 10 ? "0" : "") + w.mi + " " + (w.h < 12 ? "AM" : "PM"); }
  U.convert_time = function (request) {
    var m = /^\s*(noon|midnight|\d{1,2}(?::\d{2})?\s*(?:am|pm|a\.m\.|p\.m\.)?)\s*(.*?)\s*\b(?:in|to)\s+(.+?)\s*$/i.exec(request);
    if (!m) return 'Say it like "3pm PST in Tokyo" or "15:30 London to New York".';
    var c = clockOf(m[1]);
    if (!c) return m[1].trim() + " is not a time I can read. Try 3pm, 3:30 pm or 15:30.";
    var srcText = m[2].trim().replace(/^(?:in|from)\s+/i, "");
    var src = srcText ? tzOf(srcText) : { zone: undefined, label: "here" }, dst = tzOf(m[3]);
    if (!src || !dst) return "I do not know the time zone for " + (!dst ? m[3] : srcText).trim() + ".";
    var today = wall(src.zone, Date.now()), guess = Date.UTC(today.y, today.mo - 1, today.d, c[0], c[1]);
    var t = guess - offsetAt(src.zone, guess);
    t = guess - offsetAt(src.zone, t);  // once more, in case daylight time starts or ends in between
    return hm(wall(src.zone, t)) + " " + src.label + " is " + hm(wall(dst.zone, t)) + " on " + wall(dst.zone, t).day + " in " + dst.label + ".";
  };
  U.current_date = function () {
    return "It is " + new Date().toLocaleDateString("en-US", { weekday: "long", year: "numeric", month: "long", day: "numeric" }) + ".";
  };
  var HOLIDAYS = { christmas: [12, 25], "new year": [1, 1], "new years": [1, 1], halloween: [10, 31], "canada day": [7, 1],
                   "valentines day": [2, 14], "valentine's day": [2, 14] };
  U.days_until = function (target) {
    var key = target.toLowerCase().trim().replace(/'|^the |\s+day$/g, "").replace(/^[ ?.]+|[ ?.]+$/g, ""), today = todayUTC();
    if (/^\d{4}$/.test(key)) key = key + "-01-01";
    var d = parseDay(key);
    if (d === null) return "Give me a date like 2026-12-25, or a holiday like christmas.";
    var n = Math.round((d - today) / 864e5), dt = new Date(d);
    if (n === 0) return "That is today.";
    return Math.abs(n) + " day" + (Math.abs(n) === 1 ? "" : "s") + " " + (n > 0 ? "until" : "since") + " " +
      dt.toLocaleDateString("en-US", { month: "long", day: "numeric", year: "numeric", timeZone: "UTC" }) + ".";
  };

  // date_math: same grammar and words as tools_util.date_math. Dates are whole days in UTC, today is the visitor's local day.
  var MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];
  var DAY_NAMES = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"];
  var MONTHS = {}, COUNT = { a: 1, an: 1, one: 1, two: 2, three: 3, four: 4, five: 5, six: 6, seven: 7, eight: 8, nine: 9, ten: 10 };
  MONTH_NAMES.forEach(function (m, i) { MONTHS[m.toLowerCase()] = i + 1; MONTHS[m.toLowerCase().slice(0, 3)] = i + 1; });
  MONTHS.sept = 9;
  function todayUTC() { var n = new Date(); return Date.UTC(n.getFullYear(), n.getMonth(), n.getDate()); }
  function mkday(y, m, d) {
    if (y < 1 || y > 9999) return null;
    var t = new Date(Date.UTC(2000, m - 1, d)); t.setUTCFullYear(y);
    return t.getUTCMonth() === m - 1 && t.getUTCDate() === d ? t.getTime() : null;
  }
  function easter(y) {  // Easter Sunday, the anonymous Gregorian rule
    var f = Math.floor, a = y % 19, b = f(y / 100), c = y % 100;
    var h = (19 * a + b - f(b / 4) - f((b - f((b + 8) / 25) + 1) / 3) + 15) % 30;
    var k = (((32 + 2 * (b % 4) + 2 * f(c / 4) - h - c % 4) % 7) + 7) % 7;
    var n = h + k - 7 * f((a + 11 * h + 22 * k) / 451) + 114;
    return mkday(y, f(n / 31), n % 31 + 1);
  }
  function parseDay(text) {
    var t = text.toLowerCase().replace(/[,.]|\b(?:the|of)\b|(\d)(?:st|nd|rd|th)\b/g, function (x, dg) { return dg ? dg + " " : " "; }).trim().split(/\s+/);
    var key = t.join(" "), today = todayUTC(), now = new Date(today);
    if (key === "today" || key === "now") return today;
    if (key === "tomorrow" || key === "yesterday") return today + (key === "tomorrow" ? 1 : -1) * 864e5;
    if (t[0] === "easter" && (t.length === 1 || t.length === 2 && /^\d+$/.test(t[1]))) {
      if (t.length === 2) return easter(+t[1]);
      var e = easter(now.getUTCFullYear());
      return e >= today ? e : easter(now.getUTCFullYear() + 1);
    }
    var named = t.length > 1 && /^\d{4}$/.test(t[t.length - 1]) && HOLIDAYS[t.slice(0, -1).join(" ")];
    if (named) return mkday(+t[t.length - 1], named[0], named[1]);
    if (HOLIDAYS[key]) {
      var h = mkday(now.getUTCFullYear(), HOLIDAYS[key][0], HOLIDAYS[key][1]);
      return h >= today ? h : mkday(now.getUTCFullYear() + 1, HOLIDAYS[key][0], HOLIDAYS[key][1]);
    }
    var m;
    if (t.length === 1 && (m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(t[0]))) return mkday(+m[1], +m[2], +m[3]);
    if (t.length === 3 && MONTHS[t[0]] && /^\d+$/.test(t[1]) && /^\d+$/.test(t[2])) return mkday(+t[2], MONTHS[t[0]], +t[1]);
    if (t.length === 3 && MONTHS[t[1]] && /^\d+$/.test(t[0]) && /^\d+$/.test(t[2])) return mkday(+t[2], MONTHS[t[1]], +t[0]);
    if (t.length === 2 && ((MONTHS[t[0]] && /^\d+$/.test(t[1])) || (MONTHS[t[1]] && /^\d+$/.test(t[0])))) {
      var mo = MONTHS[t[0]] ? MONTHS[t[0]] : MONTHS[t[1]], dd = MONTHS[t[0]] ? +t[1] : +t[0];
      var nx = mkday(now.getUTCFullYear(), mo, dd);
      return nx >= today ? nx : mkday(now.getUTCFullYear() + 1, mo, dd);
    }
    return null;
  }
  function shiftDay(d, n, unit) {
    if (unit === "day" || unit === "week") return d + n * (unit === "week" ? 7 : 1) * 864e5;
    var x = new Date(d), months = x.getUTCMonth() + n * (unit === "year" ? 12 : 1);
    var y = x.getUTCFullYear() + Math.floor(months / 12), m = ((months % 12) + 12) % 12 + 1;
    var last = new Date(Date.UTC(2000, m, 0)); last.setUTCFullYear(y, m, 0);
    return mkday(y, m, Math.min(x.getUTCDate(), last.getUTCDate()));
  }
  function longDate(d) { var x = new Date(d); return MONTH_NAMES[x.getUTCMonth()] + " " + x.getUTCDate() + ", " + x.getUTCFullYear(); }
  function sayDay(d) { return DAY_NAMES[new Date(d).getUTCDay()] + ", " + longDate(d); }
  U.date_math = function (question) {
    var q = String(question).trim().toLowerCase().replace(/\?$/, "").trim(), m, d;
    q = q.replace(/^(?:what(?:'s| is| was| will)(?: be)? )?(?:the )?date (?:is |be |was )?/, "");
    q = q.replace(/^in ((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s?)$/, "$1 from now");
    var bad = 'Say it like "100 days from now", "weekday July 4 1976" or "between 2026-01-01 and 2026-12-25".';
    var range = "That date is out of range: I can do years 1 to 9999.";
    if ((m = /^(\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (day|week|month|year)s? (from|after|before|ago)(?: (.+))?$/.exec(q))) {
      var n = /^\d/.test(m[1]) ? +m[1] : COUNT[m[1]];
      var base = m[3] === "ago" || !m[4] || m[4] === "now" || m[4] === "today" ? todayUTC() : parseDay(m[4]);
      if ((m[3] === "ago" && m[4]) || base === null) return bad;
      d = shiftDay(base, m[3] === "before" || m[3] === "ago" ? -n : n, m[2]);
      if (d === null || isNaN(d) || new Date(d).getUTCFullYear() < 1 || new Date(d).getUTCFullYear() > 9999) return range;
      var said = / from$/.test(q) ? q + " now" : q;
      return said[0].toUpperCase() + said.slice(1) + " is " + sayDay(d) + ".";
    }
    if ((m = /^weekday (.+)$/.exec(q))) {
      d = parseDay(m[1]);
      if (d === null) return bad;
      var tense = d === todayUTC() ? "is" : d < todayUTC() ? "was" : "will be";
      return longDate(d) + " " + tense + " a " + DAY_NAMES[new Date(d).getUTCDay()] + ".";
    }
    if ((m = /^between (.+?) and (.+)$/.exec(q))) {
      var a = parseDay(m[1]), b = parseDay(m[2]);
      if (a === null || b === null) return bad;
      var days = Math.round(Math.abs(b - a) / 864e5);
      return days.toLocaleString("en-US") + " day" + (days === 1 ? "" : "s") + " between " + longDate(a) + " and " + longDate(b) + ".";
    }
    return bad;
  };

  function rnd(lo, hi) { return lo + Math.floor(Math.random() * (hi - lo + 1)); }
  U.flip_coin = function (count) {
    var c = String(count || "").trim().toLowerCase(), words = { two: 2, three: 3, four: 4, five: 5 };
    var n = /^\d+$/.test(c) ? parseInt(c, 10) : (words[c] || 1);
    if (n > 1000000) return "Up to a million coins at a time.";
    if (n > 20) {
      for (var h = 0, k = 0; k < n; k++) if (Math.random() < 0.5) h++;
      return h.toLocaleString("en-US") + " heads, " + (n - h).toLocaleString("en-US") + " tails.";
    }
    n = Math.max(1, n);
    var flips = [];
    for (var i = 0; i < n; i++) flips.push(Math.random() < 0.5 ? "Heads" : "Tails");
    return flips.join(", ") + ".";
  };
  U.roll_dice = function (spec) {
    var m = /^(\d*)d(\d+)$/.exec((spec || "1d6").toLowerCase().trim() || "1d6");
    if (!m) return 'Say it like "2d6" or "d20".';
    var n = parseInt(m[1] || "1", 10), sides = parseInt(m[2], 10);
    if (!(n >= 1 && n <= 100 && sides >= 2 && sides <= 1000)) return "Up to 100 dice with 2 to 1000 sides.";
    var rolls = [], sum = 0;
    for (var i = 0; i < n; i++) { var r = rnd(1, sides); rolls.push(r); sum += r; }
    return n === 1 ? String(rolls[0]) : rolls.join(" + ") + " = " + sum;
  };
  U.random_number = function (bounds) {
    var nums = ((bounds || "").replace(/(\d)-(?=\d)/g, "$1 ").match(/-?\d+/g) || []).slice(0, 2).map(Number);
    return String(nums.length === 2 ? rnd(Math.min(nums[0], nums[1]), Math.max(nums[0], nums[1])) : rnd(1, 100));
  };
  U.make_password = function (length) {
    var asked = /^\d+$/.test(String(length).trim()) ? parseInt(length, 10) : 16, n = Math.max(8, Math.min(64, asked));
    var pool = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789!@#$%^&*-_", out = "";
    var buf = new Uint32Array(n);
    crypto.getRandomValues(buf);
    for (var i = 0; i < n; i++) out += pool[buf[i] % pool.length];
    return n === asked ? out : out + "\n\nThat one is " + n + " characters: I make them from 8 to 64.";
  };
  U.make_uuid = function () { return crypto.randomUUID(); };

  U.hash_text = function (text) {
    return crypto.subtle.digest("SHA-256", new TextEncoder().encode(text)).then(function (buf) {
      return Array.prototype.map.call(new Uint8Array(buf), function (b) { return ("0" + b.toString(16)).slice(-2); }).join("");
    });
  };
  U.base64_encode = function (text) { return btoa(unescape(encodeURIComponent(text))); };
  // cryptography, the twin of app/util_crypto.py. BigInt throughout, so the modular arithmetic matches Python's exactly.
  var CABC = "abcdefghijklmnopqrstuvwxyz";
  var CFREQ = {a: 8.2, b: 1.5, c: 2.8, d: 4.3, e: 12.7, f: 2.2, g: 2.0, h: 6.1, i: 7.0, j: 0.15, k: 0.77,
    l: 4.0, m: 2.4, n: 6.7, o: 7.5, p: 1.9, q: 0.095, r: 6.0, s: 6.3, t: 9.1, u: 2.8, v: 0.98,
    w: 2.4, x: 0.15, y: 2.0, z: 0.074};
  var CCOMMON = [" the ", " and ", " to ", " of ", " in ", " is ", " it ", " that ", " was ", " for ", " on ", " are ", " as ",
    " with ", " at ", " be ", " me ", " we ", " you ", " not ", " this ", " but ", " all ", " he ", " she "];
  var CFACTOR_CAP = 1000000000000, CWALK_CAP = 10000000000;
  function cShift(text, k) {
    var out = "", i, c, j;
    for (i = 0; i < text.length; i++) {
      c = text[i];
      j = CABC.indexOf(c.toLowerCase());
      if (j < 0) { out += c; continue; }
      var moved = CABC[(((j + k) % 26) + 26) % 26];
      out += c === c.toUpperCase() && c !== c.toLowerCase() ? moved.toUpperCase() : moved;
    }
    return out;
  }
  function cEnglish(text) {
    var low = text.toLowerCase(), score = 0, i, k;
    for (i = 0; i < low.length; i++) if (/[a-z]/.test(low[i])) score += Math.log(CFREQ[low[i]] === undefined ? 0.01 : CFREQ[low[i]]);
    var padded = " " + low + " ";
    for (k = 0; k < CCOMMON.length; k++) score += 25 * padded.split(CCOMMON[k]).length - 25;
    return score;
  }
  function cFactor(n) {
    var out = [], d = 2n;
    while (d * d <= n) {
      while (n % d === 0n) {
        if (out.length && out[out.length - 1][0] === d) out[out.length - 1][1]++;
        else out.push([d, 1]);
        n = n / d;
      }
      d = d === 2n ? 3n : d + 2n;
    }
    if (n > 1n) {
      if (out.length && out[out.length - 1][0] === n) out[out.length - 1][1]++;
      else out.push([n, 1]);
    }
    return out;
  }
  function cWritten(f) {
    return f.map(function (pe) { return pe[1] > 1 ? pe[0] + "^" + pe[1] : String(pe[0]); }).join(" \u00d7 ");
  }
  function cNumbers(text) {
    var m = text.replace(/,/g, "").match(/\d+/g);
    return m ? m.map(function (x) { return BigInt(x); }) : [];
  }
  function cPowMod(b, e, m) {
    var r = 1n; b %= m;
    while (e > 0n) { if (e & 1n) r = r * b % m; b = b * b % m; e >>= 1n; }
    return r;
  }
  function cInverse(a, m) {  // null when a shares a factor with m, like Python's pow(a, -1, m) raising
    var g = m, x = 0n, x1 = 1n, a1 = ((a % m) + m) % m, q, t;
    while (a1) { q = g / a1; t = a1; a1 = g - q * a1; g = t; t = x1; x1 = x - q * x1; x = t; }
    return g === 1n ? ((x % m) + m) % m : null;
  }
  function cIsqrt(n) {
    if (n < 2n) return n;
    var x = n, y = (x + 1n) / 2n;
    while (y < x) { x = y; y = (x + n / x) / 2n; }
    return x;
  }
  U.caesar_cipher = function (text) {
    var t = text.trim();
    var back = /^(?:back|undo|decode|decrypt|unshift)\b/i.test(t);
    t = t.replace(/^(?:back|undo|decode|decrypt|unshift)\b[: ]*/i, "").trim();
    var m = /(?:\bby\s*)?(-?\d+)\s*$/.exec(t);
    if (!m) return 'Tell me the shift as well, like "hello by 3".';
    var k = parseInt(m[1], 10);
    var body = t.slice(0, m.index).trim().replace(/(?:,|\bby)\s*$/, "").trim().replace(/^"+|"+$/g, "");
    if (!body) return 'Nothing to shift. Try "hello by 3".';
    return cShift(body, back ? -k : k);
  };
  U.break_cipher = function (text) {
    var body = text.trim().replace(/^"+|"+$/g, ""), i, letters = 0;
    for (i = 0; i < body.length; i++) if (/[a-z]/i.test(body[i])) letters++;
    if (letters < 8) return "Give me a longer message: finding a shift means counting letters, and that needs a sentence or so.";
    var tried = [];
    for (i = 0; i < 26; i++) tried.push([cEnglish(cShift(body, -i)), i]);
    tried.sort(function (a, b) { return b[0] - a[0] || b[1] - a[1]; });
    var best = tried[0][1], second = tried[1][1];
    var low = body.toLowerCase(), seen = null, most = -1;
    for (i = 0; i < low.length; i++) {
      if (CABC.indexOf(low[i]) < 0) continue;
      var n = low.split(low[i]).length - 1;
      if (n > most) { most = n; seen = low[i]; }
    }
    return "Shift " + best + ": " + cShift(body, -best) + "\n" +
      "I tried all 26 shifts and scored each on how English it reads. Shift " + best + " won and " + second + " came next. " +
      "The commonest letter in the message is " + seen + ", and shifting it back by " + best + " makes it " +
      cShift(seen, -best) + ". This works because a shift cipher has only 26 keys and leaves the letter pattern " +
      "intact. No modern cipher does either, so nothing here carries over to real encryption.";
  };
  U.discrete_log = function (text) {
    var nums = cNumbers(text);
    if (nums.length < 3) return 'Give me three numbers, like "3^x = 13 mod 17": the base, what it has to equal, and the prime.';
    var g = nums[0], h = nums[1], p = nums[2];
    if (p < 2n) return "The modulus has to be 2 or more.";
    if (p > BigInt(CWALK_CAP)) return "A modulus of " + p + " is past what this tool walks. Baby-step giant-step needs about the square root of it " +
      "in memory, and that is the point: on a real 2048-bit prime the square root is still far beyond any computer.";
    g = g % p; h = h % p;
    var m = cIsqrt(p) + 1n, baby = new Map(), cur = 1n, j;
    for (j = 0n; j < m; j++) { if (!baby.has(cur)) baby.set(cur, j); cur = cur * g % p; }
    var step = cInverse(cPowMod(g, m, p), p);
    if (step === null) return g + " shares a factor with " + p + ", so its powers never cover everything mod " + p + " and there may be no answer.";
    cur = h;
    for (var i = 0n; i <= m; i++) {
      if (baby.has(cur)) {
        var x = i * m + baby.get(cur);
        if (cPowMod(g, x, p) === h) return "x = " + x + ", because " + g + "^" + x + " mod " + p + " = " + h +
          ". Found with baby-step giant-step in about " + (2n * m) + " steps instead of " + (p - 1n) +
          ". That saving is only a square root, so it does not scale to real parameters.";
      }
      cur = cur * step % p;
    }
    return "No power of " + g + " gives " + h + " mod " + p + ": " + h + " is not in what " + g + " generates there.";
  };
  U.check_dh_prime = function (text) {
    var nums = cNumbers(text);
    if (!nums.length) return "Give me the prime to check.";
    var p = nums[0];
    if (p < 5n) return p + " is too small to be a parameter at all.";
    var bits = p.toString(2).length;
    if (p > BigInt(CFACTOR_CAP)) return p + " has " + bits + " bits. Factoring p - 1 to judge its shape is past this tool, which trial-divides. " +
      "On size alone: " + (bits >= 2048 ? "at or over 2048 bits, which is the floor real use asks for" :
        "under 2048 bits, so it is too small for real use whatever its shape") + ".";
    var pf = cFactor(p);
    if (!(pf.length === 1 && pf[0][1] === 1)) return p + " is not prime: " + p + " = " + cWritten(pf) + ". A Diffie-Hellman modulus has to be prime.";
    var f = cFactor(p - 1n), biggest = f[f.length - 1][0];
    var half = (p - 1n) / 2n, hf = cFactor(half);
    var safe = half > 1n && hf.length === 1 && hf[0][1] === 1;
    var shape = safe
      ? p + " - 1 = " + cWritten(f) + ", and " + half + " is prime, so " + p + " is a safe prime: there are no small " +
        "pieces for Pohlig-Hellman to split off apart from the factor 2."
      : p + " - 1 = " + cWritten(f) + ", whose biggest prime factor is " + biggest + ". Pohlig-Hellman splits the problem " +
        "into searches of at most " + biggest + " steps, so the work collapses.";
    var size = bits < 2048 ? p + " has " + bits + " bits, and real use starts at 2048" : p + " has " + bits + " bits, which clears the 2048 floor";
    var verdict = safe && bits < 2048 ? "Sound in shape, but far too small to use." : safe ? "Safe on both counts." : "Weak: do not use it.";
    return size + ". " + shape + " " + verdict;
  };
  U.base64_decode = function (text) {
    var t = text.trim();
    try {
      if (t.length % 4 || !/^[A-Za-z0-9+\/]*={0,2}$/.test(t)) throw new Error("bad");
      return decodeURIComponent(escape(atob(t)));
    } catch (e) { return "That is not valid base64 text."; }
  };
  U.word_count = function (text) {
    var words = text.trim() ? text.trim().split(/\s+/).length : 0;
    return words + " word" + (words === 1 ? "" : "s") + ", " + Array.from(text).length + " characters.";
  };
  U.reverse_text = function (text) { return Array.from(text).reverse().join(""); };
  U.shout = function (text) { return text.toUpperCase(); };
  var MORSE = {};
  ("abcdefghijklmnopqrstuvwxyz0123456789").split("").forEach(function (c, i) {
    MORSE[c] = (".- -... -.-. -.. . ..-. --. .... .. .--- -.- .-.. -- -. --- .--. --.- .-. ... - ..- ...- .-- -..- -.-- --.. " +
                "----- .---- ..--- ...-- ....- ..... -.... --... ---.. ----.").split(" ")[i];
  });
  U.morse_code = function (text) {
    var t = text.trim();
    if (t && /^[.\-/ ]+$/.test(t)) {
      var back = {};
      Object.keys(MORSE).forEach(function (k) { back[MORSE[k]] = k; });
      var words = t.split(/\s*\/\s*|\s{3,}/).filter(function (w) { return w.trim(); }).map(function (w) {
        return w.trim().split(/\s+/).map(function (c) { return back[c] || "?"; }).join("");
      });
      return words.join(" ").toUpperCase() || "Nothing there to translate.";
    }
    var out = text.toLowerCase().split("").filter(function (c) { return MORSE[c]; }).map(function (c) { return MORSE[c]; }).join(" ");
    return out || "Nothing there to translate.";
  };
  U.json_pretty = function (text) {
    try { return JSON.stringify(JSON.parse(text), null, 2).slice(0, 2000); } catch (e) { return "That is not valid JSON."; }
  };
  U.is_prime = function (number) {
    var s = String(number).trim();
    if (!/^\d+$/.test(s) || +s < 2 || +s > 1e12) return "Give me a whole number from 2 to a trillion.";
    var n = +s, factors = [], p = 2;
    while (p * p <= n) { while (n % p === 0) { factors.push(p); n /= p; } p += p === 2 ? 1 : 2; }
    if (n > 1) factors.push(n);
    return factors.length === 1 ? s + " is prime." : s + " is not prime: " + factors.join(" x ") + ".";
  };
  var ROMAN = { m: 1000, d: 500, c: 100, l: 50, x: 10, v: 5, i: 1 };
  U.roman_numeral = function (number) {
    var s = String(number).trim();
    if (s && /^[mdclxvi]+$/i.test(s)) {
      var lo = s.toLowerCase(), total = 0;
      for (var i = 0; i < lo.length; i++) { var a = ROMAN[lo[i]], b = i + 1 < lo.length ? ROMAN[lo[i + 1]] : 1; total += a < b ? -a : a; }
      return total >= 1 && total <= 3999 && U.roman_numeral(String(total)).toLowerCase() === lo ? String(total) : "That is not a roman numeral I can read.";
    }
    if (!/^\d+$/.test(s) || +s < 1 || +s > 3999) return "Roman numerals run from 1 to 3999.";
    var n = +s, out = "", table = [[1000, "M"], [900, "CM"], [500, "D"], [400, "CD"], [100, "C"], [90, "XC"], [50, "L"], [40, "XL"], [10, "X"], [9, "IX"], [5, "V"], [4, "IV"], [1, "I"]];
    table.forEach(function (row) { while (n >= row[0]) { out += row[1]; n -= row[0]; } });
    return out;
  };
  U.tip = function (amount) {
    var m = /^\$?\s*(-?\d+(?:\.\d+)?)(?:\s+at\s+(\d+(?:\.\d+)?)\s*%?)?$/.exec(String(amount).trim());
    var bill = m ? parseFloat(m[1]) : NaN;
    if (!isFinite(bill) || bill < 0) return "Give me the bill amount.";
    if (m[2]) { var p = parseFloat(m[2]); return "Tip on " + bill.toFixed(2) + " at " + String(p) + "% is " + (bill * p / 100).toFixed(2) + "."; }
    return "Tip on " + bill.toFixed(2) + ": " + [15, 18, 20].map(function (p) { return p + "% is " + (bill * p / 100).toFixed(2); }).join(", ") + ".";
  };
  // memory across visits: the same three tools as tools_util.py, kept in this browser's localStorage instead of a file
  function facts() { try { var g = JSON.parse(localStorage.getItem("samantha.memory") || "[]"); return Array.isArray(g) ? g.filter(function (f) { return typeof f === "string"; }) : []; } catch (e) { return []; } }
  function saveFacts(f) { try { localStorage.setItem("samantha.memory", JSON.stringify(f.slice(-500))); } catch (e) {} }
  function words(t) { var out = {}; (t.toLowerCase().match(/[a-z0-9']+/g) || []).forEach(function (w) { if (w.length > 2) out[w] = 1; }); return out; }
  function overlap(a, b) { return Object.keys(a).filter(function (w) { return b[w]; }).length; }
  U.remember = function (text) {
    var fact = text.split(/\s+/).filter(Boolean).join(" ").slice(0, 300);
    if (!fact) return "Tell me what to remember.";
    var all = facts();
    if (all.some(function (f) { return f.toLowerCase() === fact.toLowerCase(); })) return "I already know that.";
    saveFacts(all.concat([fact]));
    return "Remembered: " + fact;
  };
  U.recall = function (query) {
    var want = words(query), found = facts().map(function (f, i) { return [overlap(want, words(f)), i, f]; })
      .filter(function (t) { return t[0]; }).sort(function (a, b) { return b[0] - a[0] || b[1] - a[1]; }).slice(0, 3).map(function (t) { return t[2]; });
    return found.length ? found.join("\n") : "I do not remember anything about " + (query.trim() || "that") + ".";
  };
  U.forget = function (query) {
    var want = words(query);
    if (!Object.keys(want).length) return "Say what to forget.";
    var all = facts(), hit = all.filter(function (f) { return overlap(want, words(f)) === Object.keys(want).length; });
    if (!hit.length) return "I do not remember anything about " + query.trim() + ".";
    if (hit.length > 5) return "That matches " + hit.length + " things. Be more specific.";
    saveFacts(all.filter(function (f) { return hit.indexOf(f) < 0; }));
    return "Forgot " + hit.length + " thing" + (hit.length === 1 ? "" : "s") + ".";
  };
  // the facts that bear on a question, to read back into a model's answer (util_words.memory_context): up to three that share a
  // real word with it. The iPhone app asks for this before its on-phone model answers; the public page never calls it.
  var COMMON = {}; "the and you are was what who when where why how does did can could would should with for this that have has had not but his her its your our from about tell please".split(" ").forEach(function (w) { COMMON[w] = 1; });
  function memoryContext(question) {
    var want = words(question); Object.keys(COMMON).forEach(function (w) { delete want[w]; });
    return facts().map(function (f, i) { var fw = words(f); Object.keys(COMMON).forEach(function (w) { delete fw[w]; }); return [overlap(want, fw), i, f]; })
      .filter(function (t) { return t[0]; }).sort(function (a, b) { return b[0] - a[0] || b[1] - a[1]; }).slice(0, 3).map(function (t) { return t[2]; });
  }
  // the ten that read or touch a real Mac. The stand-in Mac on this page has no disk, network or clipboard to show.
  var REAL_MAC = "That one reads your real Mac, and this stand-in has no disk, memory or network. Run her on a Mac and it answers.";
  ["disk_space", "uptime", "memory_usage", "cpu_load", "ip_address", "wifi_name", "system_info", "copy_to_clipboard", "sleep_display", "reveal_in_finder", "list_shortcuts", "run_shortcut", "list_mcp_tools", "call_mcp_tool", "list_tabs", "switch_tab", "close_tab", "read_tab", "read_screen", "read_document", "find_in_document", "ask_document", "ask_screen", "transcribe_video", "unread_mail", "find_file", "recent_downloads", "download_file", "folder_size", "move_file", "copy_file", "rename_file", "zip_file", "unzip_file", "trash_file", "blender_info", "render_blend", "video_info", "check_page", "trim_audio", "extract_audio", "mute_video", "make_gif", "speed_video", "cut_out_video", "join_videos", "caption_video", "compress_video", "still_frame", "add_music", "convert_3d", "make_3d", "text_3d", "trim_video", "vertical_video"]
    .forEach(function (name) { U[name] = function () { return REAL_MAC; }; });
  U.NEEDS_MAC = ["disk_space", "uptime", "memory_usage", "cpu_load", "ip_address", "wifi_name", "system_info", "copy_to_clipboard", "sleep_display", "reveal_in_finder", "list_shortcuts", "run_shortcut", "list_mcp_tools", "call_mcp_tool", "list_tabs", "switch_tab", "close_tab", "read_tab", "read_screen", "read_document", "find_in_document", "ask_document", "ask_screen", "transcribe_video", "unread_mail", "find_file", "recent_downloads", "download_file", "folder_size", "move_file", "copy_file", "rename_file", "zip_file", "unzip_file", "trash_file", "blender_info", "render_blend", "video_info", "check_page", "trim_audio", "extract_audio", "mute_video", "make_gif", "speed_video", "cut_out_video", "join_videos", "caption_video", "compress_video", "still_frame", "add_music", "convert_3d", "make_3d", "text_3d", "trim_video", "vertical_video"];

  // the image tools, same table as tools_image.ROUTES and ahead of the utilities. The stand-in Mac has no photos on disk.
  var P = "(?:the )?(?:image |photo |picture |pic )?(?:at )?(\\S+\\.(?:jpe?g|png|heic|webp|tiff?))";
  ROUTES.push.apply(ROUTES, [
    [new RegExp("^(?:make|turn|convert) " + P + " (?:into )?(?:black and white|black & white|b&w|grayscale|greyscale)$|^(?:grayscale|greyscale|desaturate) " + P + "$", "i"),
     function (m) { return ["grayscale_image", m[1] || m[2]]; }],
    [new RegExp("^(?:remove|cut out|erase|delete|take out) the background (?:from|of|in|on) " + P + "$", "i"), function (m) { return ["remove_background", m[1]]; }],
    [new RegExp("^(?:upscale|enlarge|blow up) " + P + "$", "i"), function (m) { return ["upscale_image", m[1]]; }],
    [new RegExp("^(?:enhance|auto[- ]?enhance|fix up|improve) " + P + "$", "i"), function (m) { return ["enhance_image", m[1]]; }],
    [new RegExp("^(brighten|darken|sharpen) " + P + "$", "i"), function (m) { return ["enhance_image", m[2] + " " + m[1].toLowerCase().replace(/en$/, "er")]; }],
    [new RegExp("^make " + P + " (?:a (?:bit|little) )?(brighter|darker|sharper|(?:more|less) colou?rful)$", "i"),
     function (m) { return ["enhance_image", m[1] + " " + m[2].toLowerCase().replace("colour", "color")]; }],
    [new RegExp("^(?:(increase|raise|boost|turn up)|lower|reduce|turn down) (?:the )?contrast (?:of|on|in) " + P + "$", "i"),
     function (m) { return ["enhance_image", m[2] + (m[1] ? " more" : " less") + " contrast"]; }],
    [new RegExp("^rotate " + P + "(?: by (\\d+)(?: degrees)?)?$", "i"), function (m) { return ["rotate_image", m[1] + " by " + (m[2] || 90)]; }],
    [new RegExp("^flip " + P + "(?: (horizontally|vertically|horizontal|vertical|upside down))?$", "i"),
     function (m) { return ["flip_image", m[1] + (/^(?:vertically|vertical|upside down)$/i.test(m[2] || "") ? " vertical" : "")]; }],
    [new RegExp("^(?:resize|scale) " + P + " to (\\d+)(?: ?px| pixels)?(?: wide)?$", "i"), function (m) { return ["resize_image", m[1] + " to " + m[2]]; }],
    [new RegExp("^(?:crop|square up) " + P + "(?: (?:to |into )?(?:a )?square)?$", "i"), function (m) { return ["crop_square", m[1]]; }],
    [new RegExp("^convert " + P + " (?:to|into) (?:a |an )?(png|jpe?g|webp|heic|tiff?|pdf)$", "i"), function (m) { return ["convert_image", m[1] + " to " + m[2]]; }],
    [new RegExp("^(?:how big is " + P + "|(?:image )?(?:info|size|dimensions) (?:for|of|on) " + P + ")$", "i"), function (m) { return ["image_info", m[1] || m[2]]; }]
  ]);
  // the file tools, same table as tools_files.ROUTES. The stand-in Mac has no disk to search.
  ROUTES.push.apply(ROUTES, [
    [/^(?:find|locate|where(?:'s| is)|search for)(?: the| my| a)?(?: file)?(?: called| named)? (\S+\.\w{1,5})$/i, function (m) { return ["find_file", m[1]]; }],
    [/^(?:what(?:'s| is) in |show(?: me)? |list )?(?:my )?(?:recent |latest |newest )?downloads$|^what did i (?:just )?download$/i, function () { return ["recent_downloads", "5"]; }],
    [/^download (?:the file (?:at|from) |this (?:file )?(?:from )?)?(https?:\/\/\S+)$/i, function (m) { return ["download_file", m[1]]; }],
    [/^(?:how big is|(?:what(?:'s| is) the )?size of|folder size (?:of|for)) (?:the |my )?(?:folder )?(\S+)$/i, function (m) { return ["folder_size", m[1]]; }],
    [/^move (?:the )?(?:file |folder )?(\S+) (?:to|into) (?:the )?(?:folder )?(\S+)$/i, function (m) { return ["move_file", m[1] + "\t" + m[2]]; }],
    [/^copy (?:the )?(?:file |folder )?(\S+) (?:to|into) (?:the )?(?:folder )?(\S+)$/i, function (m) { return ["copy_file", m[1] + "\t" + m[2]]; }],
    [/^rename (?:the )?(?:file |folder )?(\S+) (?:to|as) (\S+)$/i, function (m) { return ["rename_file", m[1] + "\t" + m[2]]; }],
    [/^(?:zip|archive|compress(?! (?:the )?(?:file |folder )?\S+\.(?:mp4|mov|m4v|mkv|webm)$)) (?:the )?(?:file |folder )?(\S+)$/i, function (m) { return ["zip_file", m[1]]; }],
    [/^(?:unzip|extract|unarchive) (?:the )?(?:file |zip )?(\S+)$/i, function (m) { return ["unzip_file", m[1]]; }],
    [/^(?:trash|delete|remove|throw away|throw out) (?:the )?(?:file |folder )?(\S+)$/i, function (m) { return ["trash_file", m[1]]; }],
    [/^(?:what(?:'s| is) in|inspect) (?:the |my )?(\S+\.(?:blend|glb|gltf|obj|fbx|stl|ply))$/i, function (m) { return ["blender_info", m[1]]; }],
    [/^render (?:the |my )?(\S+\.blend)$/i, function (m) { return ["render_blend", m[1]]; }],
    [/^(?:make|create|build) (?:me )?(?:a |an )?(?:3d |3-d )?(cube|sphere|cone|cylinder|torus)(?: (?:at|as|in|to|called|named))? (?:the |my )?(\S+\.(?:blend|glb|gltf|obj|fbx|stl|ply))$/i, function (m) { return ["make_3d", m[1].toLowerCase() + "\t" + m[2]]; }],
    [/^(?:make|create|build) (?:me )?(?:a |an )?(?:3d |3-d )text (?:of |saying |that says )?["\u201c']?([A-Za-z0-9 ]+?)["\u201d']? (?:at|as|in|to|called|named) (?:the |my )?(\S+\.(?:blend|glb|gltf|obj|fbx|stl|ply))$/i, function (m) { return ["text_3d", m[1] + "\t" + m[2]]; }],
    [/^(?:make|design|draw|create|build)(?: me)? (?:a |an )?(?:symbol|glyph) (?:for|of) (.+)$/i, function (m) { return ["make_symbol", m[1].trim()]; }],
    [/^(?:make|design|draw|create|build)(?: me)? (?:a |an )?(?:wordmark|logotype|logo with (?:text|a name|the name)) (?:for|of) (.+)$/i, function (m) { return ["make_wordmark", m[1].trim()]; }],
    [/^(?:make|design|draw|create|build)(?: me)? (?:a |an )?(?:avatar|profile picture|profile pic|pfp) (?:for|of) (.+)$/i, function (m) { return ["make_avatar", m[1].trim()]; }],
    [/^convert (?:the |my )?(\S+\.(?:blend|glb|gltf|obj|fbx|stl|ply)) (?:to|into) (?:a |an )?\.?(glb|obj|stl|ply|fbx)$/i, function (m) { return ["convert_3d", m[1] + "\t" + m[2]]; }],
    [/^(?:how long is|what(?:'s| is) in|inspect) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["video_info", m[1]]; }],
    [/^(?:trim|cut|clip) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) from (\S+) (?:to|until) (\S+)$/i, function (m) { return ["trim_video", m[1] + "\t" + m[2] + "\t" + m[3]]; }],
    [/^(?:trim|cut|clip) (?:the |my )?(\S+\.(?:mp3|m4a|wav|aac|flac|ogg)) from (\S+) (?:to|until) (\S+)$/i, function (m) { return ["trim_audio", m[1] + "\t" + m[2] + "\t" + m[3]]; }],
    [/^(?:make|turn) (?:a |the |my )?(?:gif|animation) (?:of|from|out of) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) from (\S+) (?:to|until) (\S+)$/i, function (m) { return ["make_gif", m[1] + "\t" + m[2] + "\t" + m[3]]; }],
    [/^(?:make|turn) (?:a |the |my )?(?:gif|animation) (?:of|from|out of) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["make_gif", m[1]]; }],
    [/^(?:make|turn) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) into a gif$/i, function (m) { return ["make_gif", m[1]]; }],
    [/^(?:speed up|fast forward) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))(?: (?:by|to|at))? (\d{1,2}(?:\.\d{1,2})?x?)$/i, function (m) { return ["speed_video", m[1] + "\t" + m[2]]; }],
    [/^slow down (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) to (\d{1,2}(?:\.\d{1,2})?x?)$/i, function (m) { return ["speed_video", m[1] + "\t" + m[2]]; }],
    [/^(?:remove|delete|cut out) (?:the part from |the section from |from )?(\S+) (?:to|until) (\S+) (?:from|of|in) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["cut_out_video", m[3] + "\t" + m[1] + "\t" + m[2]]; }],
    [/^(?:join|merge|combine|stitch) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) (?:and|with|to|then) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["join_videos", m[1] + "\t" + m[2]]; }],
    [/^put (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) and (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) together$/i, function (m) { return ["join_videos", m[1] + "\t" + m[2]]; }],
    [/^(?:add|put) (?:the )?(?:captions|subtitles|subs) (?:to|on) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["caption_video", m[1]]; }],
    [/^(?:caption|subtitle) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["caption_video", m[1]]; }],
    [/^(?:compress|shrink) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["compress_video", m[1]]; }],
    [/^make (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) smaller$/i, function (m) { return ["compress_video", m[1]]; }],
    [/^(?:grab|save|get|take|pull) (?:a |the )?(?:still|frame|still frame|screenshot|picture) (?:of|from) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))(?: at (\S+))?$/i, function (m) { return ["still_frame", m[1] + (m[2] ? "\t" + m[2] : "")]; }],
    [/^screenshot (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) at (\S+)$/i, function (m) { return ["still_frame", m[1] + "\t" + m[2]]; }],
    [/^(?:add|put) (?:the )?(?:song |music |track )?(\S+\.(?:mp3|m4a|wav|aac|flac|ogg)) (?:to|under|on|over|behind) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))(?: as (?:background )?music)?$/i, function (m) { return ["add_music", m[2] + "\t" + m[1]]; }],
    [/^(?:add|put) (?:some )?(?:background )?music (?:to|under|on) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) (?:using|with|from) (\S+\.(?:mp3|m4a|wav|aac|flac|ogg))$/i, function (m) { return ["add_music", m[1] + "\t" + m[2]]; }],
    [/^(?:add|put) (?:the )?(?:captions|subtitles|subs) (?:from )?(\S+\.(?:srt|vtt)) (?:to|on|into) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["caption_video", m[2] + "\t" + m[1]]; }],
    [/^(?:caption|subtitle) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) (?:with|from|using) (\S+\.(?:srt|vtt))$/i, function (m) { return ["caption_video", m[1] + "\t" + m[2]]; }],
    [/^(?:mute|silence) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["mute_video", m[1]]; }],
    [/^(?:remove|strip|drop) the (?:audio|sound) (?:from|of) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["mute_video", m[1]]; }],
    [/^(?:extract|pull|rip|get) (?:the )?(?:audio|sound) (?:out )?(?:of|from) (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))(?: (?:as|to|into) (?:an? )?\.?(mp3|m4a|wav))?$/i, function (m) { return ["extract_audio", m[1] + "\t" + (m[2] || "mp3")]; }],
    [/^make (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm)) (?:vertical|portrait)$/i, function (m) { return ["vertical_video", m[1]]; }],
    [/^make a (?:vertical|portrait) (?:version|copy) of (?:the |my )?(\S+\.(?:mp4|mov|m4v|mkv|webm))$/i, function (m) { return ["vertical_video", m[1]]; }],
    [/^(?:check|test|debug|open and check) (?:the |my )?(?:page |site )?(\S+\.html?)$/i, function (m) { return ["check_page", m[1]]; }],
    [/^why is (?:the |my )?(?:page |site )?(\S+\.html?) (?:black|blank|empty|broken|dark|not working|not loading)$/i, function (m) { return ["check_page", m[1]]; }]
  ]);
  U.ask_llm = function () { return "On her real Mac she hands a hard question to another LLM running there: name one (ask qwen, ask llama, ask gemma) or say ask claude for the biggest. She asks you first and nothing leaves the Mac. This page never sends your words anywhere but its own lookup."; };
  U.NEEDS_MAC.push("ask_llm");
  U.research = function () { return "Research happens on her real Mac: she reads Wikipedia, her library and your notes, and a bigger local model writes a short brief that cites every source."; };
  U.NEEDS_MAC.push("research");
  U.save_research = function () { return "Saving a brief to a file happens on her real Mac, and she asks first."; };
  U.NEEDS_MAC.push("save_research");
  U.write_document = function () { return "Drafting and saving a file happens on her real Mac, with the local model, and she asks first."; };
  U.NEEDS_MAC.push("write_document");
  U.edit_file = function () { return "Editing a file happens on her real Mac: the local model rewrites it, she shows you the diff, and nothing saves without your yes."; };
  U.write_code = function () { return "Writing code to disk happens on her real Mac: the local model writes it, she shows you the whole file as a diff, and it lands only on your yes."; };
  U.edit_last_draft = function () { return "Editing a draft happens on her real Mac, on the file she just wrote there. Here there is no draft to edit."; };
  U.NEEDS_MAC.push("edit_file", "write_code", "edit_last_draft");
  U.run_code = function () { return "Running code happens on her real Mac: a local model writes a short script from your request and the CSV's header, and it only ever runs in a sandbox there, no network, a time and memory cap. This stand-in has no sandbox."; };
  U.NEEDS_MAC.push("run_code");
  ["see_screen", "see_image"].forEach(function (name) {
    U[name] = function () { return "Looking at pictures and the screen happens on her real Mac, with a vision model that runs there, and she asks first."; };
    U.NEEDS_MAC.push(name);
  });
  ["click_text", "type_text", "press_key"].forEach(function (name) {
    U[name] = function () { return "Clicking, typing and pressing keys happen on her real Mac, where she reads the screen to find what you named and asks before every step."; };
    U.NEEDS_MAC.push(name);
  });
  U.read_page = function () { return "Reading a page happens on her real Mac, which fetches it. Here I can open it for you: say \"go to\" and the address."; };
  U.summarize = function () { return "Summarizing happens on her real Mac, which reads the document or page and hands it to the biggest local model there. This stand-in has none of that."; };
  U.translate = function () { return "Translating happens on her real Mac, offline, through the biggest local model there. This stand-in has no model to do it with."; };
  var NO_PHOTOS = "That one edits a photo on your real Mac in Pixelmator, and this stand-in has no photos on disk. Ask me to draw something instead.";
  ["grayscale_image", "remove_background", "upscale_image", "enhance_image", "rotate_image", "flip_image", "resize_image", "crop_square", "convert_image", "image_info"]
    .forEach(function (name) { U[name] = function () { return NO_PHOTOS; }; U.NEEDS_MAC.push(name); });

  ROUTES.push.apply(ROUTES, [
    // deep research, same as tools_util.ROUTES
    [/^(?:research|do (?:some )?research (?:on|into)|deep dive (?:into|on)|write (?:me )?a (?:research )?brief (?:on|about)) (.+)$/i, function (m) { return ["research", m[1]]; }],
    [/^save (?:that|it|the brief|this brief)(?: to (.+))?$/i, function (m) { return ["save_research", m[1] || ""]; }],
    // edit any file, write code, edit the last draft: same phrasings as tools_write.route
    [/^(?:edit|rewrite|revise|change|update) (?:the file )?([~\/\w.-]+\.[A-Za-z0-9]+)(?: to|:|,)? (.+)$/i, function (m) { return ["edit_file", m[1] + "\t" + m[2]]; }],
    [/^write (?:me )?(?:a |some )?((?:\w+ )?(?:script|code|program|function|module|class)\b.*?) (?:to|as|into|in|at) ([~\/\w.-]+\.[A-Za-z0-9]+)$/i, function (m) { return ["write_code", m[1] + "\t" + m[2]]; }],
    [/^make (?:it|that|the draft)(?: a bit| a little)? (.+)$/i, function (m) { return ["edit_last_draft", m[1]]; }],
    [/^(?:draft|write)(?: me)? (?:a |an )?(?:doc(?:ument)?|email|file)(?: about| for| on)? (.+)$/i, function (m) { return ["write_document", m[1]]; }],
    // a sandboxed Python for CSV stats and charts, same as tools_util.ROUTES
    [/^(?:run |get |show )?stats (?:on|for) (\S*\.csv)$/i, function (m) { return ["run_code", m[0]]; }],
    [/^(?:what(?:'s| is)(?: the)? )?average(?: of)? (?:the )?(\w+) column (?:in|of) (\S*\.csv)$/i, function (m) { return ["run_code", m[0]]; }],
    [/^chart (\S*\.csv)$/i, function (m) { return ["run_code", m[0]]; }],
    [/^plot column (\w+) (?:of|in) (\S*\.csv)$/i, function (m) { return ["run_code", m[0]]; }],
    // her eyes, same as tools_util.ROUTES
    [/^(?:look at|describe|see|check out) (?:my |the )?screen(?:,? and (.+))?$|^what do you see(?: on (?:my |the )?screen)?$/i, function (m) { return ["see_screen", m[1] || ""]; }],
    [/^(?:what(?:'s| is) in|describe|look at) (\S+\.(?:png|jpe?g|heic|gif|webp|tiff?|bmp))(?:,? and (.+))?$/i, function (m) { return ["see_image", (m[2] || "") + "\t" + m[1]]; }],
    // her hands on the screen, same as tools_util.ROUTES: a named key before a click
    [/^(?:press|hit|push)(?: the)? (return|enter|tab|escape|esc|space|delete|backspace|up|down|left|right|page up|page down|home|end)(?: key| button)?$/i, function (m) { return ["press_key", m[1]]; }],
    [/^(?:click|tap|press)(?: on)?(?: the)? ["']?(.+?)["']?(?: button| link| tab)?$/i, function (m) { return ["click_text", m[1]]; }],
    [/^type(?: in| out)? ["']?(.+?)["']?$/i, function (m) { return ["type_text", m[1]]; }],
    // only by name, same as tools_util.ROUTES
    [/^(?:ask|have|let) (claude|chatgpt|gpt(?:-?\d[\w.]*)?|gemini|(?:an? |the )?(?:llm|(?:bigger|big) model)|qwen[\w.:-]*|llama[\w.:-]*|mistral[\w.:-]*|gemma[\w.:-]*|phi[\w.:-]*|deepseek[\w.:-]*)(?: to| about| whether| if|:|,)?\s+(.+)$|^(?:hey )?(claude|chatgpt|gpt(?:-?\d[\w.]*)?|gemini|(?:an? |the )?(?:llm|(?:bigger|big) model)|qwen[\w.:-]*|llama[\w.:-]*|mistral[\w.:-]*|gemma[\w.:-]*|phi[\w.:-]*|deepseek[\w.:-]*)[,:]\s*(.+)$/i, function (m) { return ["ask_llm", (m[1] || m[3]) + "\t" + (m[2] || m[4])]; }],
    // a time in one zone to another: ahead of convert_units, same as tools_util.ROUTES
    [/^(?:what(?:'s| is)(?: the time)?|what time is|when is|convert)?\s*((?:noon|midnight|\d{1,2}:\d{2}(?:\s*(?:am|pm|a\.m\.|p\.m\.))?|\d{1,2}\s*(?:am|pm|a\.m\.|p\.m\.))\s+.*\b(?:in|to)\s+.+)$/i,
     function (m) { return ["convert_time", m[1]]; }],
    [/^(?:if|when) (?:it(?:'s|s| is) )?(noon|midnight|\d{1,2}:\d{2}(?:\s*(?:am|pm))?|\d{1,2}\s*(?:am|pm))(?: (?:in |at )?([a-z .]+?))?,? (?:then )?what(?:'s|s| is)?(?: the)? time (?:is it |would it be |will it be |is )?in (.+)$/i,
     function (m) { return ["convert_time", (m[1] + " " + (m[2] || "") + " to " + m[3]).replace("  ", " ")]; }],
    [/^what(?:'s|s| is)?(?: the)? time (?:is it |would it be |will it be |is )?in (.+?),? (?:if|when) (?:it(?:'s|s| is) )?(noon|midnight|\d{1,2}:\d{2}(?:\s*(?:am|pm))?|\d{1,2}\s*(?:am|pm))(?: (?:in |at )?([a-z .]+?))?$/i,
     function (m) { return ["convert_time", (m[2] + " " + (m[3] || "") + " to " + m[1]).replace("  ", " ")]; }],
    [/^(?:calc(?:ulate)?|compute|work out|math)[: ]+(.+)$/i, function (m) { return ["calculate", m[1]]; }],
    [/^(?:convert )?(-?\d+) (?:to|in|into) roman(?: numerals?)?$/i, function (m) { return ["roman_numeral", m[1]]; }],
    [/^convert (?!.*\b(?:to|into) (?:java ?script|typescript|[jt]s|python|swift|kotlin|java|rust|go(?:lang)?|ruby|php|perl|bash|shell|sql|html|css|json|yaml|markdown|regex|haskell|scala|lua|c\+\+|c#)(?![\w+#]))(.+)$/i, function (m) { return ["convert_units", m[1]]; }],
    [/^(?:what(?:'s| is) )?(-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?\s*(?:light[ -]years?|[a-z°]+)\s+(?:to|in|into|as)\s+(?:light[ -]years?|[a-z°]+))\??$/i, function (m) { return ["convert_units", m[1]]; }],
    [new RegExp("^(how many (?:" + UNIT_WORDS + ") (?:are |is )?(?:there )?in (?:a |an |one )?(?:" + UNIT_WORDS + "))\\??$", "i"), function (m) { return ["convert_units", m[1]]; }],
    [new RegExp("^how many (" + UNIT_WORDS + ") (?:is|are) (-?(?:\\d{1,3}(?:,\\d{3})+|\\d+)(?:\\.\\d+)?) (" + UNIT_WORDS + ")\\??$", "i"), function (m) { return ["convert_units", m[2] + " " + m[3] + " to " + m[1]]; }],
    [/^how many (?:letters|characters|chars) (?:are )?(?:there )?in (.+?)\??$/i, function (m) { return ["word_count", m[1]]; }],
    [/^(?:what(?:'s| is) )?(?:the )?((?:square root|sqrt) of .+)$/i, function (m) { return ["calculate", m[1]]; }],
    [/^(?:define|look up|dictionary)[: ]+(?:the word )?["']?([\w' -]+?)["']?(?: in the dictionary)?$|^(?:what(?:'s| is) )?the (?:definition|dictionary meaning) of ["']?([\w' -]+?)["']?$/i, function (m) { return ["define_word", (m[1] || m[2])]; }],
    [/^what time is it in (.+)$|^(?:what(?:'s| is) )?(?:the )?time in (.+)$/i, function (m) { return ["time_in", (m[1] || m[2])]; }],
    [/^(?:what(?:'s| is) )?(?:the )?(?:time difference|difference in (?:time|hours)|hour difference) (?:between (.+?) and (.+?)|(?:with|to|from|in) (.+?))\??$/i, function (m) { return ["time_in", (m[1] || "here") + " and " + (m[2] || m[3])]; }],
    [/^how (?:many hours|far) (?:ahead|behind)(?: of (.+?))? is (.+?)\??$/i, function (m) { return ["time_in", (m[1] || "here") + " and " + m[2]]; }],
    [/^what(?:'s| is)(?: the)? date(?: today)?$|^what day is it(?: today)?$|^today'?s date$/i, function (m) { return ["current_date", ""]; }],
    [/^(?:how many )?days? between (.+?) and (.+)$/i, function (m) { return ["date_math", "between " + m[1] + " and " + m[2]]; }],
    [/^(?:what(?:'s| is| will be) )?(?:the )?date (?:in|after) ((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s?)\??$/i, function (m) { return ["date_math", m[1] + " from now"]; }],
    [/^what (?:was|is) the date ((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s?) ago\??$/i, function (m) { return ["date_math", m[1] + " ago"]; }],
    [/^(?:how many )?days? (?:until|till|to) (.+)$|^how long (?:until|till) (.+)$/i, function (m) { return ["days_until", (m[1] || m[2])]; }],
    [/^when(?:'s|s| is) ((?:easter|christmas|halloween|new year'?s?|canada day|valentine'?s day)(?: (?:in )?\d{4})?)$/i, function (m) { return ["days_until", m[1].replace(" in ", " ")]; }],
    [/^(?:what(?:'s| is)(?: the date)? |what day is |when is |what date is )?((?:\d{1,6}|a|an|one|two|three|four|five|six|seven|eight|nine|ten) (?:day|week|month|year)s? (?:from(?: .+)?|ago|after .+|before .+))$/i,
     function (m) { return ["date_math", m[1]]; }],
    [/^(?:what )?day of (?:the )?week (?:is|was|will be|for) (.+)$|^what day (?:is|was|will be) ((?:\w+ \d{1,2}(?:st|nd|rd|th)?,? \d{3,4})|(?:\d{1,2} \w+ \d{3,4})|\d{4}-\d{2}-\d{2})$/i,
     function (m) { return ["date_math", "weekday " + (m[1] || m[2])]; }],
    [/^(?:flip|toss) a coin$/i, function (m) { return ["flip_coin", ""]; }],
    [/^(?:flip|toss) (\d+|two|three|four|five) coins$/i, function (m) { return ["flip_coin", m[1]]; }],
    [/^roll (?:a |an )?(\d*d\d+)$/i, function (m) { return ["roll_dice", m[1]]; }],
    [/^roll (two|three|four|2|3|4) (?:dice|d(\d+)s?)$/i, function (m) { return ["roll_dice", ({ two: "2", three: "3", four: "4" }[m[1]] || m[1]) + "d" + (m[2] || "6")]; }],
    [/^roll (?:a |the )?(?:dice|die)$/i, function (m) { return ["roll_dice", "1d6"]; }],
    [/^(?:pick |give me |generate )?(?:a )?random number(?: (?:between|from) (.+))?$/i, function (m) { return ["random_number", (m[1] || "")]; }],
    [/^(?:generate|make|create|give me)(?: me)? (?:a |an )?(?:strong |secure |random )?password(?:(?: of| with)? (\d+)(?: char\w*)?)?$/i, function (m) { return ["make_password", (m[1] || "16")]; }],
    [/^(?:generate|make|create|give me)(?: me)? (?:a |an )?(?:new |random )?(?:uuid|guid)$/i, function (m) { return ["make_uuid", ""]; }],
    [/^sha-?256(?: of)?[: ]+(.+)$|^hash(?: of|:) (.+)$/i, function (m) { return ["hash_text", ((m[1] || m[2]))]; }],
    [/^base64 encode[: ]+(.+)$/i, function (m) { return ["base64_encode", m[1]]; }],
    [/^base64 decode[: ]+(.+)$/i, function (m) { return ["base64_decode", m[1]]; }],
    [/^(?:caesar|shift)(?: cipher)?(?: this)?[: ]+(.+?\bby\s*-?\d+)\s*$/i, function (m) { return ["caesar_cipher", m[1]]; }],
    [/^(?:unshift|shift back|caesar back|undo(?: the)? (?:caesar|shift))[: ]+(.+?\bby\s*-?\d+)\s*$/i, function (m) { return ["caesar_cipher", "back " + m[1]]; }],
    [/^(?:break|crack|solve|decode|decrypt|decipher|unscramble)(?: this| the)? (?:caesar|shift|cipher|code)(?: cipher)?[: ]+(.+)$/i, function (m) { return ["break_cipher", m[1]]; }],
    [/^(?:break|crack|decode|read) (?:this|it)?[: ]*(?:without (?:the|a) key|with no key)[: ]+(.+)$/i, function (m) { return ["break_cipher", m[1]]; }],
    [/^(?:find |what(?:'s| is) )?(?:the )?discrete log(?:arithm)?(?: of| for)?[: ]+(.+)$/i, function (m) { return ["discrete_log", m[1]]; }],
    [/^(?:find |solve )?(\d+)\s*\^\s*x\s*=\s*(\d+)\s*(?:mod|modulo)\s*(\d+)\s*$/i, function (m) { return ["discrete_log", m[1] + "^x = " + m[2] + " mod " + m[3]]; }],
    [/^(?:is )?(\d[\d,]*) a (?:good|safe|strong|weak|bad) (?:prime|parameter|modulus)(?: for (?:diffie.?hellman|dh))?\??$/i, function (m) { return ["check_dh_prime", m[1]]; }],
    [/^(?:check|audit|judge)(?: the)? (?:diffie.?hellman|dh)? ?(?:prime|parameters?|modulus)[: ]+(\d[\d,]*)\??$/i, function (m) { return ["check_dh_prime", m[1]]; }],
    [/^(?:count (?:the )?words in|word count(?: of)?|how many words (?:are )?(?:there )?in)[: ]+(.+?)\??$/i, function (m) { return ["word_count", m[1]]; }],
    [/^reverse(?: the)? (?:text|words?|string)[: ]+(.+)$|^reverse: (.+)$/i, function (m) { return ["reverse_text", ((m[1] || m[2]))]; }],
    [/^(?:shout|uppercase)(?: this)?[: ]+(.+)$/i, function (m) { return ["shout", m[1]]; }],
    [/^morse(?: code)?(?: for| of)?[: ]+(.+)$/i, function (m) { return ["morse_code", m[1]]; }],
    [/^([.\-]+(?:[ /]+[.\-]+)+)$/, function (m) { return ["morse_code", m[1]]; }],
    [/^what does ([.\-/ ]+?) (?:mean|say)(?: in morse(?: code)?)?\??$|^(?:decode|read|translate) (?:this |the )?morse(?: code)?[: ]+(.+)$/i, function (m) { return ["morse_code", (m[1] || m[2])]; }],
    [/^(?:pretty ?print|format|prettify) json[: ]+(.+)$/i, function (m) { return ["json_pretty", m[1]]; }],
    [/^(?:pretty ?print|prettify|tidy)(?: (?:this|the))?[: ]+([\[{].*)$/i, function (m) { return ["json_pretty", m[1]]; }],
    [/^is (-?\d+) (?:a )?prime$|^(?:prime factors of|factor|factorize) (-?\d+)$/i, function (m) { return ["is_prime", (m[1] || m[2])]; }],
    [/^roman numerals? (?:for |of )?(-?\d+)$|^(-?\d+) in roman numerals$/i, function (m) { return ["roman_numeral", (m[1] || m[2])]; }],
    [/^what(?:'s| is) ([mdclxvi]+) (?:in (?:numbers|arabic|decimal)|as a number)\??$/i, function (m) { return ["roman_numeral", m[1]]; }],
    [/^(?:(?:what(?:'s| is) )?(?:the |a )?tip on|tip(?: for)?) (-?\$?-?\d+(?:\.\d+)?(?: at \d+(?:\.\d+)?%?)?)\??$/i, function (m) { return ["tip", m[1]]; }],
    [/^(?:check )?disk space$|^how much (?:disk |storage )?space (?:do i have|is (?:left|free))(?: left)?$|^how much storage (?:do i have|is left)$/i, function (m) { return ["disk_space", ""]; }],
    [/^how long has (?:my mac|this mac|it) been (?:on|up|running)$|^uptime$/i, function (m) { return ["uptime", ""]; }],
    [/^(?:how much )?(?:ram|memory)(?: (?:do i have|is free|is left|am i using))?$|^(?:ram|memory) usage$/i, function (m) { return ["memory_usage", ""]; }],
    [/^(?:cpu|processor) (?:load|usage)$|^how busy is (?:my mac|the cpu)$|^load average$/i, function (m) { return ["cpu_load", ""]; }],
    [/^(?:what(?:'s| is) )?my (?:local )?ip(?: address)?$/i, function (m) { return ["ip_address", ""]; }],
    [/^(?:what|which) wi-?fi(?: network)?(?: am i (?:on|connected to))?$|^wi-?fi name$/i, function (m) { return ["wifi_name", ""]; }],
    [/^(?:system|mac) info$|^what mac (?:is this|am i on)$|^about this mac$/i, function (m) { return ["system_info", ""]; }],
    [/^copy (.+) to (?:the |my )?clipboard$/i, function (m) { return ["copy_to_clipboard", m[1]]; }],
    [/^(?:lock|sleep)(?: the| my)? (?:screen|display)$/i, function (m) { return ["sleep_display", ""]; }],
    [/^(?:reveal|show)(?: me)? (.+?) in finder$/i, function (m) { return ["reveal_in_finder", m[1]]; }],
    [/^(?:list|show)(?: me)?(?: all)?(?: my)? shortcuts$|^what shortcuts do i have$/i, function (m) { return ["list_shortcuts", ""]; }],
    [/^(?:list|show)(?: me)?(?: all)?(?: my)? mcp tools$|^what mcp tools do i have$/i, function (m) { return ["list_mcp_tools", ""]; }],
    [/^call mcp (\S+ \S+(?: .+)?)$/i, function (m) { return ["call_mcp_tool", m[1]]; }],
    [/^(?:list|show)(?: me)?(?: all)?(?: my| the)?(?: open)? (?:chrome )?tabs$|^what tabs (?:do i have(?: open)?|are open)(?: in chrome)?$/i, function (m) { return ["list_tabs", ""]; }],
    [/^switch to tab (\d+(?:\.\d+)?)$|^switch to (?:the )?(.+?) tab$/i, function (m) { return ["switch_tab", ((m[1] || m[2]))]; }],
    [/^close tab (\d+(?:\.\d+)?)$|^close (?:the )?(.+?) tab$/i, function (m) { return ["close_tab", ((m[1] || m[2]))]; }],
    [/^read tab (\d+(?:\.\d+)?)$|^read (?!(?:this|the current) tab$)(?:the )?(.+?) tab$|^read (?:this|the current) tab$/i, function (m) { return ["read_tab", ((m[1] || m[2] || ""))]; }],
    [/^(?:read|ocr) (?:my |the )?screen$|^what(?:'s| is) on my screen$|^what does my screen say$/i, function (m) { return ["read_screen", ""]; }],
    [/^find (.+) on (?:my |the )?screen$|^is (.+) on (?:my |the )?screen$/i, function (m) { return ["read_screen", ((m[1] || m[2]))]; }],
    [/^read (?:the )?(?:document|pdf|doc|file called) (.+)$/i, function (m) { return ["read_document", m[1]]; }],
    [/^transcribe (?:the )?(?:video|audio|recording|file) (.+)$/i, function (m) { return ["transcribe_video", m[1]]; }],
    [/^what does (?:the )?(?:video|audio|recording) (.+) say$/i, function (m) { return ["transcribe_video", m[1]]; }],
    [/^find (.+?) in (?:the )?(?:document|pdf|doc) (.+)$/i, function (m) { return ["find_in_document", m[1] + "\t" + m[2]]; }],
    [/^what does (?:the )?(?:document|pdf|doc) (\S+) say about (.+)$/i, function (m) { return ["ask_document", "what does it say about " + m[2] + "\t" + m[1]]; }],
    [/^in (?:the )?(?:document|pdf|doc) (\S+?),? (.+)$/i, function (m) { return ["ask_document", m[2] + "\t" + m[1]]; }],
    [/^(?:on|from) my screen,? (.+)$/i, function (m) { return ["ask_screen", m[1]]; }],
    [/^remember that (.+)$/i, function (m) { return ["remember", m[1]]; }],
    [/^(?:recall|what do you remember about|what did i tell you about) (.+)$/i, function (m) { return ["recall", m[1]]; }],
    [/^forget (?:that |about )?(.+)$/i, function (m) { return ["forget", m[1]]; }],
    [/^run (?:the |my )?shortcut (.+)$|^run (.+) shortcut$/i, function (m) { return ["run_shortcut", ((m[1] || m[2]))]; }]
  ]);

  // the organizer family, same tools as tools_organizer.py: Reminders, Calendar and Notes beyond what
  // tools_apps.py already covers. The stand-in Mac has none of those apps to read or write.
  ["list_reminders", "complete_reminder", "add_event", "calendar_tomorrow", "search_notes", "append_note"]
    .forEach(function (name) { U[name] = function () { return REAL_MAC; }; U.NEEDS_MAC.push(name); });
  // organizer's own phrasings go in FRONT of every route above: "search notes for X" would otherwise be
  // swallowed by the "search ... for" web_search catch-all near the top of ROUTES.
  ROUTES = [
    [/^(?:what are |list |show(?: me)? )?(?:my )?reminders(?: (?:about|for|named|called) (.+))?$/i, function (m) { return ["list_reminders", m[1] || ""]; }],
    [/^(?:complete|finish) (?:the )?reminder(?: to| for)? (.+)$/i, function (m) { return ["complete_reminder", m[1]]; }],
    [/^mark (.+?) as (?:done|complete|completed)$/i, function (m) { return ["complete_reminder", m[1]]; }],
    [/^check off (.+)$/i, function (m) { return ["complete_reminder", m[1]]; }],
    [/^what(?:'s| is) on (?:my |the )?(?:calendar|schedule|agenda) tomorrow\b|^(?:my )?(?:calendar|schedule|agenda) (?:for )?tomorrow$|^what do i have tomorrow/i,
     function () { return ["calendar_tomorrow", ""]; }],
    [/^search (?:my |the )?notes for (.+)$|^find (.+) in (?:my |the )?notes$/i, function (m) { return ["search_notes", m[1] || m[2]]; }],
    [/^add (.+) to (?:my |the )?(.+?) note$/i, function (m) { return ["append_note", m[1] + "\t" + m[2]]; }],
    [/^append (.+) to (?:the )?note (.+)$/i, function (m) { return ["append_note", m[1] + "\t" + m[2]]; }],
    [/^(?:add|put|schedule|create|new) (?:the event |an event |a )?(.+?)\s+(?:to|on)(?: my)? calendar\b(.*)$/i,
     function (m) { return ["add_event", (m[1].trim() + " " + m[2].trim()).trim()]; }]
  ].concat(ROUTES);

  // the system family, same tools as tools_system.py: dark mode, running apps, quit, do not disturb, bluetooth.
  // The stand-in Mac has no System Events, no Shortcuts and no real Bluetooth radio to read.
  ["dark_mode", "running_apps", "quit_app", "do_not_disturb", "set_bluetooth", "bluetooth_status", "make_shortcut", "keep_memory"]
    .forEach(function (name) { U[name] = function () { return REAL_MAC; }; U.NEEDS_MAC.push(name); });
  // system's own phrasings go in FRONT of every route above, same reason as organizer's: "close the app slack"
  // would otherwise fall through to nothing, and "what apps are running" would fall through to agent().
  ROUTES = [
    [/^turn on dark mode$|^dark mode on$|^switch to dark mode$/i, function () { return ["dark_mode", "on"]; }],
    [/^turn off dark mode$|^dark mode off$|^switch to light mode$/i, function () { return ["dark_mode", "off"]; }],
    [/^toggle dark mode$/i, function () { return ["dark_mode", "toggle"]; }],
    [/^(?:what apps are running|list open apps|what(?:'s| is) running|show(?: me)? (?:my )?open apps|what apps do i have open)\??$/i,
     function () { return ["running_apps", ""]; }],
    [/^(?:quit|kill(?! (?:(?:my|your|his|her|our|their|him|them|it)(?: ?sel(?:f|ves))?|me|us|you|some\w*|every\w*|people|time)\b)) (.+)$|^close the app (.+)$/i, function (m) { return ["quit_app", m[1] || m[2]]; }],
    [/^((?:make|create|build|write) (?:me )?a shortcut\b.+)$/i, function (m) { return ["make_shortcut", m[1]]; }],
    [/^(?:keep|put|store|sync|save) my (?:memory|facts)(?: in| with| to| on) icloud$/i, function () { return ["keep_memory", "icloud"]; }],
    [/^(?:keep|put|store|move) my (?:memory|facts) (?:on|to) this mac$|^stop syncing my (?:memory|facts)(?: with icloud)?$/i, function () { return ["keep_memory", "mac"]; }],
    [/^turn on (?:do not disturb|dnd|focus)$|^(?:do not disturb|dnd|focus) on$|^enable (?:do not disturb|dnd|focus)$/i,
     function () { return ["do_not_disturb", "on"]; }],
    [/^turn off (?:do not disturb|dnd|focus)$|^(?:do not disturb|dnd|focus) off$|^disable (?:do not disturb|dnd|focus)$/i,
     function () { return ["do_not_disturb", "off"]; }],
    [/^turn on bluetooth$|^enable bluetooth$/i, function () { return ["set_bluetooth", "on"]; }],
    [/^turn off bluetooth$|^disable bluetooth$|^bluetooth off$/i, function () { return ["set_bluetooth", "off"]; }],
    [/^(?:is )?bluetooth(?: status| on| enabled)?\??$|^what(?:'s| is) (?:my )?bluetooth (?:status|doing)\??$|^what(?:'s| is) connected (?:via |over )?bluetooth\??$/i,
     function () { return ["bluetooth_status", ""]; }]
  ].concat(ROUTES);

  // the dev family, same tools as tools_dev.py: git status, recent commits, run tests, open prs, open in the
  // editor. The stand-in Mac has no repos on disk, no git, no gh and no editor to open.
  ["git_status", "recent_commits", "run_tests", "open_prs", "open_in_editor", "jt_status", "jt_boot", "jt_stop", "jt_log", "jt_type", "jt_screenshot", "jt_look"]
    .forEach(function (name) { U[name] = function () { return REAL_MAC; }; U.NEEDS_MAC.push(name); });
  // dev's own phrasings go in FRONT of every route above, same reason as organizer's and system's: "run the
  // tests" and "open prs" would otherwise fall through to nothing, or agent().
  ROUTES = [
    [/^git status$/i, function () { return ["git_status", ""]; }],
    [/^git status (?:of|for) (.+)$/i, function (m) { return ["git_status", m[1]]; }],
    [/^what(?:'s| is) changed in (.+?)\??$|^what changed in (.+?)\??$/i,
     function (m) { return ["git_status", m[1] || m[2]]; }],
    [/^recent commits$|^last commits$/i, function () { return ["recent_commits", ""]; }],
    [/^recent commits (?:in|for|of) (.+)$|^last commits (?:in|for|of) (.+)$/i,
     function (m) { return ["recent_commits", m[1] || m[2]]; }],
    [/^run (?:the )?tests$/i, function () { return ["run_tests", ""]; }],
    [/^run (.+?)'s tests$/i, function (m) { return ["run_tests", m[1]]; }],
    [/^run (.+?) tests$/i, function (m) { return ["run_tests", m[1]]; }],
    [/^open prs$|^open pull requests$/i, function () { return ["open_prs", ""]; }],
    [/^(?:any )?open (?:pull requests|prs) (?:on|for|in) (.+?)\??$/i, function (m) { return ["open_prs", m[1]]; }],
    [/^(?:joshua ?tree|jt) status$|^how(?:'s| is) joshua ?tree(?: doing)?\??$/i, function () { return ["jt_status", ""]; }],
    [/^(?:boot|start|launch|run|fire up) (?:up )?(?:joshua ?tree|jt)(?: headless)?$/i, function () { return ["jt_boot", ""]; }],
    [/^(?:stop|shut ?down|halt|kill) (?:joshua ?tree|jt)$/i, function () { return ["jt_stop", ""]; }],
    [/^(?:what (?:did|does|is) (?:joshua ?tree|jt) say(?:ing)?|(?:joshua ?tree|jt) (?:serial )?log|show (?:me )?(?:the )?(?:joshua ?tree|jt) (?:serial )?log)\??$/i, function () { return ["jt_log", ""]; }],
    [/^type (.+?) (?:into|in|to) (?:joshua ?tree|jt)((?: (?:and|then) (?:press |hit )?(?:enter|return))?)$/i, function (m) { return ["jt_type", m[1] + (m[2] ? "\n" : "")]; }],
    [/^(?:press|hit) (?:enter|return) (?:in|on) (?:joshua ?tree|jt)$/i, function () { return ["jt_type", "\n"]; }],
    [/^(?:(?:take |grab )?(?:a )?screenshot (?:of )?(?:joshua ?tree|jt)(?:'s screen)?|what(?:'s| is| does) (?:on )?(?:joshua ?tree|jt)(?:'s)? screen(?: look like| showing)?)\??$/i, function () { return ["jt_screenshot", ""]; }],
    [/^(?:what(?:'s| is) (?:joshua ?tree|jt) showing|look at (?:joshua ?tree|jt)(?:'s screen)?|what do you see (?:on|in) (?:joshua ?tree|jt)|describe (?:joshua ?tree|jt)(?:'s screen)?)\??$/i, function () { return ["jt_look", ""]; }],
    [/^open (?:the )?(.+?)(?: repo)? in (?:the editor|vs ?code)$/i, function (m) { return ["open_in_editor", m[1]]; }]
  ].concat(ROUTES);

  // the character family, same tools as tools_character.py: her voice and her look. The stand-in Mac has no
  // ElevenLabs key and no Higgsfield account, and a new look costs real money, so the page only routes them.
  ["list_voices", "set_voice", "restyle", "keep_look"]
    .forEach(function (name) { U[name] = function () { return REAL_MAC; }; U.NEEDS_MAC.push(name); });
  ROUTES = [
    [/^(?:what|which) voices (?:do you have|can you (?:use|do)|are there)\??$|^(?:list|show)(?: me)? (?:your |the )?voices$/i,
     function () { return ["list_voices", ""]; }],
    [/^(?:change|switch|set) your voice to (.+?)\.?$/i, function (m) { return ["set_voice", m[1]]; }],
    [/^change your look(?::| to)? (.+)$|^make yourself (.+)$/i, function (m) { return ["restyle", m[1] || m[2]]; }],
    [/^keep (?:that|this|the new) look\.?$/i, function () { return ["keep_look", ""]; }]
  ].concat(ROUTES);

  // the newer families, same tools and the same order as app/tools_more.py. Most work on files, and the stand-in Mac has none.
  function onMac(names) { names.forEach(function (name) { U[name] = function () { return REAL_MAC; }; U.NEEDS_MAC.push(name); }); }
  function to(name, pick) { return function (m) { return [name, pick ? pick(m) : ""]; }; }
  function first(m) { for (var i = 1; i < m.length; i++) if (m[i]) return m[i]; return ""; }
  function whole(m) { return m[0]; }
  function both(m) { return m[1] + (m[2] ? "\t" + m[2] : ""); }
  function unquote(s) { return s.replace(/^"|"$/g, ""); }
  onMac(["undo_last", "can_undo", "convert_file", "make_slides", "join_pdfs", "pdf_pages", "count_pages", "make_chart", "table_answer",
    "save_routine", "keep_steps", "list_routines", "forget_routine", "schedule_ask", "list_schedule", "cancel_schedule", "keep_chats", "temporary_chat", "delete_chats", "save_chat",
    "search_chats", "chats_on", "add_instruction", "list_instructions", "forget_instructions", "list_memories", "forget_everything", "export_memories", "import_memories",
    "watch_page", "check_pages", "list_watched", "stop_watching", "make_flashcards", "start_quiz", "compare_files", "find_duplicates", "search_files", "headlines", "forecast", "pith_file", "unpith_file"]);
  var SPANS = { "tonight": "today", "this week": "days", "this weekend": "days", "the next few days": "days" };
  function WHEN(day, place) { day = (day || "today").toLowerCase(); return (SPANS[day] || day) + (place ? " in " + place : ""); }
  var KIND = "powerpoint presentation|excel spreadsheet|word document|slide deck|excel file|presentation|spreadsheet|plain text|powerpoint|slideshow|text file|html page|word file|markdown|web page|word doc|csv file|pdf file|json file|webpage|slides|excel|docx|deck|pptx|xlsx|html|json|text|word|doc|pdf|csv|txt|md";
  var DOC = "([^\\s\"']+\\.(?:md|markdown|txt|log|csv|tsv|json|xlsx|docx?|pptx|pdf|rtf|rtfd|html?|odt|webarchive)|\"[^\"]+\\.\\w{2,10}\")";
  var TABLE = "([^\\s\"']+\\.(?:csv|tsv|xlsx)|\"[^\"]+\\.(?:csv|tsv|xlsx)\")", PAGES = "(?:pdf|png|jpe?g|heic|tiff?|gif|bmp|webp)", ONE = "(?:\"[^\"]+\\." + PAGES + "\"|[^\\s\"',]+\\." + PAGES + ")";
  var CMP = "(\"[^\"]+\\.\\w{1,10}\"|[^\\s\"']+\\.(?:md|markdown|txt|log|csv|tsv|json|xlsx|docx?|pptx|pdf|rtf|rtfd|html?|odt|webarchive|py|js|swift|sh))";
  function two(m) { return m[1] + "\t" + m[2]; }
  var WHERE = "(\"[^\"]+\"|~(?:/\\S*)?|downloads|documents|desktop)";
  function inFolder(m) { return m[2] + "\t" + unquote(m[1]); }
  var MORE = [
    // Joshua's own compressor, tools_pith.ROUTES
    [/^(?:compress|pack|shrink|squeeze|archive|zip)(?: up)? (?:the |my )?(?:file |folder )?("[^"]+"|\S+)(?: folder| file)? (?:with|using|into|in|to|as) (?:a )?\.?pith(?: file)?$/i, to("pith_file", function (m) { return unquote(m[1]); })],
    [/^pith (?:the |my )?(?:file |folder )?("[^"]+"|~\/\S+|\S+\.\w{1,10})$/i, to("pith_file", function (m) { return unquote(m[1]); })],
    [/^(?:unpack|unpith|decompress|extract|unzip|unarchive) (?:the |my )?(?:file )?("[^"]+\.pith"|\S+\.pith)$/i, to("unpith_file", function (m) { return unquote(m[1]); })],
    // two files, copies and words inside files, tools_compare.ROUTES
    [new RegExp("^(?:search|look)(?: inside| through| in)?(?: the| my)?(?: files (?:in|inside|under)(?: the| my)?)?(?: folder)? " + WHERE + "(?: folder)? for (.+)$", "i"), to("search_files", inFolder)],
    [new RegExp("^(?:which|find|show(?: me)?|list)(?: the| my| all)* files (?:in|inside|under)(?: the| my)?(?: folder)? " + WHERE + "(?: folder)?(?: that)? (?:mentions?|contains?|says?) (.+)$", "i"), to("search_files", inFolder)],
    [new RegExp("^(?:compare|diff)(?: the)?(?: files?| documents?)? " + CMP + " (?:and|with|to|against) " + CMP + "$", "i"), to("compare_files", two)],
    [new RegExp("^(?:what(?:'s| is| has)? )?(?:the difference|different|changed) between " + CMP + " and " + CMP + "$", "i"), to("compare_files", two)],
    [/^(?:find|show(?: me)?|list|check for|look for)(?: all)?(?: the| my| any)? duplicates?(?: files?)? (?:in|inside|under) (?:the |my )?(?:folder )?("[^"]+"|\S+)(?: folder)?$/i, to("find_duplicates", function (m) { return unquote(m[1]); })],
    [/^(?:what(?:'s|s| is)|anything) (?:happening |going on |new |up )?(?:in |on )?(?:the |today's )?(?:(entertainment|technology|business|politics|canadian|american|european|science|health|canada|europe|africa|world|tech|asia|us) )?(?:news|headlines)(?: today| right now| this morning| tonight)?$/i, to("headlines", function (m) { return (m[1] || "").toLowerCase(); })],
    [/^what(?:'s|s| is) (?:happening|going on) in the world(?: today| right now)?$/i, to("headlines", function () { return "world"; })],
    [/^(?:(?:what(?:'s|s| is)|any|show me|get|read)(?: me)? )?(?:the )?(?:latest )?(?:news|headlines) (?:about|on|from) (?:the )?(.+)$/i, to("headlines", function (m) { return m[1].toLowerCase(); })],
    [/^(?:(?:what(?:'s|s| is| will)|how(?:'s| is| will)) )?(?:the )?(?:weather|forecast)(?: be)?(?: like)? (?:in|for) (.+?) (tomorrow|this week|this weekend|the next few days)$/i, to("forecast", function (m) { return WHEN(m[2], m[1]); })],
    [/^(?:(?:show|give|read|tell|get)(?: me)? )?(?:the |today's |todays |latest |the latest |top )*(?:(entertainment|technology|business|politics|canadian|american|european|science|health|canada|europe|africa|world|tech|asia|us) )?(?:news|headlines)(?: today)?$/i, to("headlines", function (m) { return (m[1] || "").toLowerCase(); })],
    [/^(?:will it|is it (?:going to|gonna)) (?:rain|snow|be (?:hot|cold|warm|sunny|nice|windy|wet|dry))(?: (today|tonight|tomorrow))?(?: in (.+))?$/i, to("forecast", function (m) { return WHEN(m[1], m[2]); })],
    [/^do i need (?:an umbrella|a coat|a jacket)(?: (today|tonight|tomorrow))?(?: in (.+))?$/i, to("forecast", function (m) { return WHEN(m[1], m[2]); })],
    [/^(?:(?:what(?:'s|s| is| will)|how(?:'s| is| will)) )?(?:the )?(?:weather|forecast)(?: be)?(?: like)?(?: for)? (tomorrow|this week|this weekend|the next few days)(?: in (.+))?$/i, to("forecast", function (m) { return WHEN(m[1], m[2]); })],
    [/^(?:(?:what(?:'s|s| is)|show me|check) )?(?:the )?(?:weather )?forecast(?: (today))?(?: (?:in|for) (.+))?$/i, to("forecast", function (m) { return WHEN(m[1] || "this week", m[2]); })],
    // undo, tools_undo.ROUTES
    [/^undo(?: (?:it|that|this|the last (?:one|thing|step|move|rename|copy|edit|change|file)|what you (?:just )?did|your last (?:step|change|edit)))?$|^put (?:it|that) back(?: (?:where it was|how it was))?$/i, to("undo_last")],
    [/^what can (?:you|i) undo$|^(?:show|list)(?: me)? (?:the )?undo (?:list|history)$/i, to("can_undo")],
    // the ways you teach her, tools_routines.ROUTES and tools_schedule.ROUTES
    [/^(?:when(?:ever)? i say|(?:make|create|add|save|teach (?:you|yourself)|learn) a (?:new )?(?:routine|skill|shortcut phrase) (?:called|named)) [\"']?([\w][\w' -]{1,40}?)[\"']?(?:,|:| do| then| that does)+ (?:do |run )?(.+)$/i, to("save_routine", both)],
    [/^(?:save|keep|remember|turn) (?:that|this|it|what (?:you|we|i) just did|(?:the|those|these) last (\d{1,2}) (?:steps|things|commands)) (?:as|into) a (?:routine|skill)(?: called| named) [\"']?([\w][\w' -]{1,40}?)[\"']?$/i, to("keep_steps", function (m) { return (m[1] || 1) + "\t" + m[2]; })],
    [/^(?:list|show(?: me)?|what are) (?:all )?(?:my |the )?(?:routines|skills)$|^what (?:routines|skills) (?:do i have|have i taught you|do you know)$/i, to("list_routines")],
    [/^(?:forget|delete|remove) (?:the |my )?(?:routine|skill) (?:called |named )?[\"']?([\w][\w' -]{1,40}?)[\"']?$|^(?:forget|delete|remove) (?:the |my )?[\"']?([\w][\w' -]{1,40}?)[\"']? (?:routine|skill)$/i, to("forget_routine", first)],
    [/^(?:every|each) (hour|day|morning|evening|night|weekday|weekend|monday|tuesday|wednesday|thursday|friday|saturday|sunday)s?(?: at (?:(\d{1,2})(?::(\d\d))? ?(am|pm|a\.m\.|p\.m\.)?|(noon|midnight)))?(?:,|:)? (?:please |go |do )*(.+)$|^(?:daily|hourly)(?: at (?:(\d{1,2})(?::(\d\d))? ?(am|pm|a\.m\.|p\.m\.)?|(noon|midnight)))?(?:,|:)? (.+)$/i, to("schedule_ask", whole)],
    [/^(?:what(?:'s| is)|show(?: me)?|list)(?: all)?(?: my| the)? (?:scheduled(?: (?:asks|tasks|things))?|schedules|scheduled tasks)$/i, to("list_schedule")],
    [/^(?:cancel|delete|remove|stop) (?:the |my )?(?:scheduled (?:ask|task|thing)s? )(?:number |#)?(.+)$|^(?:cancel|delete|remove|stop) (all)(?: of)?(?: my| the)? scheduled (?:asks|tasks|things)$|^(?:cancel|delete|remove|stop) (?:the |my )?(\d{1,2}(?::\d\d)? ?(?:am|pm)) one$/i, to("cancel_schedule", first)],
    // what is kept between chats, tools_chats.ROUTES and tools_about.ROUTES
    [/^what did (?:we|i) (?:talk|chat) about ((?:last |on )?(?:yesterday|today|\w+day))$/i, to("chats_on", first)],
    [/^(?:keep|remember|start (?:keeping|saving)|save all) (?:my |our |the |all )*(?:old |past |previous |kept )?(?:chats?|conversations?|chat history)(?: from now on)?$|^turn on (?:my )?chat history$/i, to("keep_chats", function () { return "on"; })],
    [/^(?:stop|quit|don't|do not) (?:keep(?:ing)?|sav(?:e|ing)|remember(?:ing)?) (?:my |our |the |all )*(?:old |past |previous |kept )?(?:chats?|conversations?|chat history)$|^turn off (?:my )?chat history$/i, to("keep_chats", function () { return "off"; })],
    [/^(?:start|open|begin|have) a (?:new )?(?:temporary|private|incognito|secret) chat$|^(?:go )?incognito$|^temporary chat$/i, to("temporary_chat", function () { return "on"; })],
    [/^(?:end|stop|leave|close) (?:the |this )?(?:temporary|private|incognito|secret) chat$/i, to("temporary_chat", function () { return "off"; })],
    [/^(?:delete|erase|clear|forget|remove) (?:my |our |the |all )*(?:old |past |previous |kept )?(?:chats?|conversations?|chat history)$/i, to("delete_chats")],
    [/^(?:save|export|download) (?:this|our|the) (?:chat|conversation)(?: (?:as|to) (?:a )?(?:file|markdown|my desktop|the desktop))?$/i, to("save_chat")],
    [/^(?:search|look (?:through|in)|find in) (?:my |our |the |all )*(?:old |past |previous |kept )?(?:chats?|conversations?|chat history) (?:for|about) (.+)$|^(?:find|search for) (.+) in (?:my |our |the |all )*(?:old |past |previous |kept )?(?:chats?|conversations?|chat history)$|^when did (?:we|i) (?:last )?talk about (.+)$|^what did (?:we|i|you) (?:say|talk) about (.+?)(?: last time| before)?$/i, to("search_chats", first)],
    [/^from now on,? (?:please )?(.+)$|^always ((?:answer|reply|respond|write|speak|talk|use|keep|be|give|explain|call) .+)$|^((?:never|don't ever) (?:use|say|write|answer|reply|call) .+)$|^(call me (?!an? |at |on |in |when |back|later|tomorrow)[\w' -]{1,30})$/i, to("add_instruction", first)],
    [/^(?:what are|list|show(?: me)?) (?:my |the |your )?(?:standing |custom )?instructions$/i, to("list_instructions")],
    [/^(?:forget|delete|clear|remove) (?:all )?(?:my |the )?(?:standing |custom )?instructions?(?: (?:number |#)?(\d+))?$/i, to("forget_instructions", first)],
    [/^what do you (?:remember|know)(?: about me)?$|^what have (?:i|you) (?:told you to remember|remembered)$|^(?:list|show(?: me)?|what's in) (?:all )?(?:my |your |the )?(?:memory|memories)$/i, to("list_memories")],
    [/^forget (?:everything|all of it|it all)(?: (?:about me|you know(?: about me)?|you remember))?$|^(?:clear|erase|delete|wipe) (?:all )?(?:my |your |the )?(?:memory|memories)$/i, to("forget_everything")],
    [/^(?:export|save|download|back ?up) (?:all )?(?:my |your |the )?(?:memory|memories)(?: to (?:a file|my desktop|the desktop))?$/i, to("export_memories")],
    [/^(?:import|load|add) (?:all )?(?:my |your |the )?(?:memory|memories)(?: from)? (?:the file )?(\S+\.\w+|\"[^\"]+\")$/i, to("import_memories", first)],
    // pages and studying, tools_watch.ROUTES and tools_study.ROUTES
    [/^(?:watch|monitor|keep an eye on|track) (?:the page |the site |the website )?((?:https?:\/\/)?[\w-]+(?:\.[\w-]+)+(?:[\/?]\S*)?)(?: (?:for|and tell me (?:when|if)(?: it says)?) (?:any |new )?(?:changes?|updates?|it changes|something changes|(?:the words? )?\"?(.+?)\"?))?$/i, to("watch_page", both)],
    [/^tell me (?:when|if) ((?:https?:\/\/)?[\w-]+(?:\.[\w-]+)+(?:[\/?]\S*)?) (?:changes|(?:says|has) \"?(.+?)\"?)$/i, to("watch_page", both)],
    [/^check (?:on )?(?:my |the )?(?:watched )?(?:pages|sites|websites)(?: (?:i'm|you're|i am|you are) watching)?$|^(?:did|have) (?:my |the |any )(?:watched )?(?:pages|sites) changed?$/i, to("check_pages")],
    [/^(?:what|which) (?:pages|sites) are you watching$|^(?:list|show)(?: me)? (?:my |the )?watched (?:pages|sites)$/i, to("list_watched")],
    [/^stop (?:watching|monitoring|tracking) (?:the page |the site )?((?:https?:\/\/)?[\w-]+(?:\.[\w-]+)+(?:[\/?]\S*)?|all|everything|all pages)$/i, to("stop_watching", first)],
    [/^(?:make|create|build|write) (?:me )?(?:some |a set of )?(?:flash ?cards|study cards) (?:from|out of|for|about|on|with) (?:my |the )?(?:file |notes (?:in|on) )?(.+)$|^(?:turn|make|convert) (\S+\.\w{2,10}) into (?:flash ?cards|study cards)$/i, to("make_flashcards", first)],
    [/^(?:quiz|test) me (?:on|about|with|from) (?:my |the )?(?:file |notes (?:in|on) )?(.+)$|^(?:make|give|start) (?:me )?a (?:practice )?(?:quiz|test) (?:on|about|from) (?:my |the )?(?:file )?(.+)$/i, to("start_quiz", first)],
    // PDFs, tools_pdf.ROUTES
    [new RegExp("^(?:combine|merge|join|put together) (?:the )?(?:pdfs? |files? |pictures? |images? )?((?:" + ONE + "(?:,? and |,? with |, | \\+ | ))+" + ONE + ")(?: (?:in)?to (?:a|one)(?: single)? (?:pdf|file|document))?$", "i"), to("join_pdfs", function (m) { return m[1]; })],
    [new RegExp("^(?:turn|convert|make|change|put) (?:the )?((?:" + ONE + "(?:,? and |, ))*" + ONE.replace(/pdf\|/g, "") + ") (?:in)?to (?:an? |one )(?:single )?pdf$", "i"), to("join_pdfs", function (m) { return m[1]; })],
    [/^(?:combine|merge|join|turn|convert|put|make) ((?:all )?(?:the |my )?(?:pictures|images|photos|scans|pdfs|pdf files) (?:in|from) (?:the )?(?:folder )?(?:"[^"]+"|\S+))(?: (?:in)?to (?:an? |one )(?:single )?pdf)?$/i, to("join_pdfs", function (m) { return m[1]; })],
    [/^(?:extract|take|get|save|pull|copy|split) (?:out )?(?:pages? )?((?:the )?(?:first|last)(?: \d+)?(?= pages?)|\d[\d ,\-\u2013toandhrug]*)(?: pages?)?(?: out)? (?:of|from) (?:the )?("[^"]+\.pdf"|[^\s"']+\.pdf)$/i, to("pdf_pages", function (m) { return unquote(m[2]) + "\t" + m[1]; })],
    [/^how many pages (?:are |does |is )?(?:there )?(?:in |of |has )?(?:the )?("[^"]+\.pdf"|[^\s"']+\.pdf)(?: have| has)?$/i, to("count_pages", function (m) { return unquote(m[1]); })],
    // finished files, tools_make.ROUTES
    [new RegExp("^(?:convert|turn|change|export|save|make) (?:the )?(?:file |document )?" + DOC + " (?:in)?(?:to|as) (?:an? )?(" + KIND + ")$", "i"), to("convert_file", function (m) { return unquote(m[1]) + "\t" + m[2]; })],
    [new RegExp("^(?:make|create|build) (?:me )?(?:an? |some )?(" + KIND + ") (?:from|out of|of) (?:the )?(?:file )?" + DOC + "$", "i"), to("convert_file", function (m) { return unquote(m[2]) + "\t" + m[1]; })],
    [/^(?:make|create|build|write|draft) (?:me )?(?:an? |some )?(?:powerpoint presentation|powerpoint|presentation|slide ?deck|slideshow|slides|deck) (?:about|on) (.+)$/i, to("make_slides", function (m) { return m[1]; })],
    // charts and tables, tools_chart.ROUTES and tools_table.ROUTES
    [new RegExp("^(?:make |draw |create |show )?(?:me )?(?:an? )?(?:(?:bar|line|pie|column) )?(?:chart|graph|plot)(?: of)? .+ (?:by|per|over|against) .+ (?:in|from|of) " + TABLE + "(?: where .+)?$", "i"), to("make_chart", function (m) { return m[0]; })],
    [/^(?:make |draw |create |show )?(?:me )?(?:an? )?(?:(?:bar|line|pie|column) )?(?:chart|graph|plot)(?: of|:)? (?:[^,:=]+?[ :=]+[$\u20ac\u00a3]?-?[\d.]+%?(?:, ?(?:and )?| and |$))+$/i, to("make_chart", function (m) { return m[0]; })],
    [new RegExp("^(?:what|which|list|show(?: me)?)(?: are)?(?: the)? columns(?: (?:are|does))?(?: (?:there|in|of))* " + TABLE + "(?: have)?$", "i"), to("table_answer", function (m) { return m[0]; })],
    [new RegExp("^(?:how many|count(?: the)?|show(?: me)?|list|find)?(?: the| all)? ?rows .*(?:in|of|from) " + TABLE + ".*$", "i"), to("table_answer", function (m) { return m[0]; })],
    [new RegExp("^(?!(?:what(?:'s| is)(?: the)? )?average(?: of)? (?:the )?\\w+ column (?:in|of) \\S*\\.csv$)(?:(?:what(?:'s| is| are|'re)|show(?: me)?|tell me|find|get|give me|how much is) )?(?:the )?(?:sum|total|add up|average|avg|mean|median|top|bottom|min(?:imum)?|max(?:imum)?|lowest|smallest|highest|largest|biggest) .+ (?:in|of|from) (?:the )?(?:file )?" + TABLE + "(?: (?:by|per|for each|grouped by|where|when|with) .+)?$", "i"), to("table_answer", function (m) { return m[0]; })]
  ];
  ROUTES = MORE.concat(ROUTES);

  // every Apple app since 2001: what it is and which one does a job (web/macapps.js, from app/mac_apps.py)
  var A = root.SamanthaApps;
  if (A) {
    ROUTES = [[{ exec: function (q) { return A.route(q); }, test: function (q) { return !!A.route(q); } }, function (m) { return m; }]].concat(ROUTES);
    U.about_app = A.about_app; U.app_to_use = A.app_to_use;
  }

  root.Samantha = { route: route, chain: chain, exact: exact, aboutHer: aboutHer, urgent: urgent, bare: bare, urlOf: urlOf, appMatch: appMatch, APPS: APPS, SITES: SITES,
                    stem: stem, keywords: keywords, isProject: isProject, memoryContext: memoryContext,
                    pageRoute: pageRoute, section: section, sound: sound, EFFECTS: EFFECTS, effectName: effectName, duration: duration, COLORS: COLORS, util: U };
})(typeof globalThis !== "undefined" ? globalThis : this);
