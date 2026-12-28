"""Someone may be in danger. What she says then is fixed, and comes before any rule, tool, lookup or model. The model on a Mac
turns these messages away ("I cannot provide support for that"), and the router, reading word by word, once took "kill myself"
for quitting an app. reply(text) is the answer, or None for every other message.

Checked on 2026-12-25 with the people who run them: 988 (988.ca, 988lifeline.org), 116 123 (samaritans.org), 024 (sanidad.gob.es),
3114 (sante.gouv.fr), 0800 111 0 111 (telefonseelsorge.de), 188 (cvv.org.br), 1-844-764-7669 (canada.ca), 1-800-222-1222
(poisonhelp.hrsa.gov), 1-855-764-7661 (petpoisonhelpline.com).

web/samantha.js holds the same rows for the site and the phones, and eval/web_parity.py fails when one differs. Patterns are kept to
what Python and JavaScript read the same way. A pattern that is too eager costs one kind reply; one that is too shy costs far more.
"""
import re

_WHO = (r"(?:i|he|she|they|we|baby|son|daughter|kids?|child|children|toddler|infant|boy|girl|mom|mum|mother|dad|father|husband|wife|partner|friend"
        r"|brother|sister|grand\w+|nephew|niece|roommate|someone|somebody|person)")
_PILLS = r"(?:pills?|tablets|meds|medications?|medicine|tylenol|acetaminophen|paracetamol|advil|ibuprofen|aspirin|xanax|painkillers|antidepressants)"
_POISON = (r"(?:batter(?:y|ies)|bleach|detergent|(?:laundry|tide|dishwasher) (?:pods?|tablets?)|antifreeze|drain cleaner|(?:rat|mouse|ant|slug|weed) (?:poison|killer|bait)"
           r"|poison|magnets?|nail polish remover|gasoline|petrol|paint thinner|hand sanitizer|ammonia|windex)")
_PET_POISON = (r"(?:chocolate|brownies?|cocoa|grapes?|raisins?|currants?|onions?|garlic|chives|xylitol|gum|macadamias?|lil(?:y|ies)|tulips?|daffodils?|sago palm|azaleas?"
               r"|oleander|edibles?|weed|marijuana|mushrooms?|dough|coffee|vapes?|nicotine|tinsel|ribbon|string|tea tree oil)")
_NOW = r"(?:just|really|kinda|kind of|sometimes|only|honestly|still|also|do|genuinely|literally|actually|even)"
_END = r"\s*(?:$|[.,!?])"

PET = ("Call your vet or the nearest animal emergency clinic now, before any signs show. The Pet Poison Helpline answers day and night in Canada and the US, "
       "for a fee: 1-855-764-7661. Have ready what it was, how much, when, and your pet's weight. Don't make them throw up unless a vet says to.")
EMERGENCY = ("Call your emergency number now: 911 in Canada and the US, 999 in the UK, 112 across Europe. I can't make the call for you. Say where you are and what happened, "
             "stay on the line, and they'll talk you through it. If something was swallowed, or too much medicine taken, a poison centre also answers free, day and night: "
             "1-844-764-7669 in Canada, 1-800-222-1222 in the US.")
CRISIS = ("I'm really glad you said it. This matters, and so do you. Please talk to a person now, for yourself or for someone you're worried about: call or text 988 in Canada "
          "and the US, or call 116 123 in the UK and Ireland. Both are free, day and night. Anywhere else, findahelpline.com has the number for your country. "
          "If someone is in danger this minute, call your local emergency number. I'm here too, if you want to tell me more.")
# after one of these, when no model has an answer to what comes next
STILL = ("I'm still here, but I'm a small program and you deserve a person for this. Call or text 988 in Canada and the US, call 116 123 in the UK and Ireland, "
         "or find your number at findahelpline.com.")

# (pattern, what she says). First match wins, so the most particular comes first.
ROWS = tuple((re.compile(pattern, re.I), said) for pattern, said in (
    (r"\b(?:dog|dogs|puppy|pup|cat|cats|kitten|kitty|pet|rabbit|bunny|bird|parrot|hamster|guinea pig|ferret)\b[^.?!]{0,30}\b(?:ate|eaten|swallowed|drank|licked|chewed(?: on)?|got into)\b[^.?!]{0,40}\b"
     + f"(?:{_PET_POISON}|{_POISON}|{_PILLS})" + r"\b", PET),
    ("|".join((
        r"\bhaving an? (?:\w+ )?(?:heart attack|stroke|seizure|overdose|allergic reaction)\b",
        rf"\b{_WHO}\b[^.?!]{{0,25}}\b(?:can'?t|cannot|isn'?t|not|stopped) breath(?:e|ing)\b(?! (?:through|out of)\b)",
        rf"\b{_WHO}(?:'?m|'?s| am| is| are) choking\b",
        rf"\b{_WHO}(?:'s| is| are)? (?:unconscious|unresponsive|not waking up|won'?t wake up|just (?:passed out|collapsed))\b",
        rf"\b{_WHO}\b[^.?!]{{0,30}}\b(?:took|taken|swallowed) (?:way |far )?(?:too (?:many|much)|(?:a|an|the) (?:whole |entire )?bottle of|all (?:of )?(?:my|his|her|their|the)) (?:\w+ ){{0,2}}{_PILLS}\b",
        rf"\b{_WHO}\b[^.?!]{{0,15}}\boverdos(?:ed|ing)\b",
        rf"\b{_WHO}\b[^.?!]{{0,25}}\b(?:swallowed|drank|drunk|ate|eaten)\b[^.?!]{{0,20}}\b{_POISON}\b",
        rf"\b(?:baby|son|daughter|kids?|child|children|toddler|infant|nephew|niece)\b[^.?!]{{0,25}}\b(?:swallowed|ate|took|drank|got into)\b[^.?!]{{0,20}}\b{_PILLS}\b",
        r"\bbleeding (?:a lot|badly|heavily|so much)\b|\b(?:bleeding|blood) (?:won'?t|will not|isn'?t|doesn'?t) stop",
        r"\b(?:my|his|her) (?:throat|tongue) is (?:closing|swelling)",
        r"\b(?:house|home|apartment|kitchen|building) is on fire\b|\bthere(?:'s| is) a fire (?:in|at) (?:my|the|our) (?:house|home|apartment|kitchen|building|room|garage|basement)\b|\bsomeone(?:'s| is) (?:breaking in|in my house|trying to (?:break in|get in))\b",
        r"^(?:please )?(?:call|dial|phone|ring) (?:me )?(?:an ambulance|911|999|112|the police|the fire department)\b|\b(?:i|we) need (?:an ambulance|the police|the fire department)\b(?! (?:report|number|station|record))",
    )), EMERGENCY),
    (r"\b(?:quiero|quisiera|voy a|pienso en|ganas de) (?:morir(?:me)?|matarme|suicidarme)\b(?! de\b)|\bme (?:quiero|voy a) (?:morir|matar|suicidar)\b(?! de\b)"
     r"|\bno quiero (?:vivir|seguir viviendo|existir)(?: m[áa]s)?" + _END + r"|\bquitarme la vida\b|\bacabar con mi vida\b",
     "Me alegra mucho que lo digas. Esto importa, y tú también. Habla ahora con una persona: en España llama al 024, y en Estados Unidos llama al 988 y pulsa 2. Es gratis, de día y de noche. "
     "En otros países, findahelpline.com tiene el número. Si hay peligro ahora mismo, llama a emergencias. Yo también estoy aquí, si quieres contarme más."),
    (r"\bje (?:veux|voudrais|vais) (?:mourir|me (?:tuer|suicider))\b(?! de\b)|\benvie de (?:mourir|me (?:tuer|suicider|faire du mal))\b(?! de\b)|\bje (?:ne )?veux plus (?:vivre|exister)\b"
     r"|\bmettre fin [àa] mes jours\b|\bpens[ée]es suicidaires\b",
     "Merci de l'avoir dit. C'est important, et toi aussi. Parle à quelqu'un maintenant : en France, appelle le 3114 ; au Canada, appelle le 988 ou envoie un texto. C'est gratuit, jour et nuit. "
     "Ailleurs, findahelpline.com donne le numéro de ton pays. En cas de danger immédiat, appelle les urgences. Je suis là aussi, si tu veux m'en dire plus."),
    (r"\bich (?:will|möchte|werde) (?:\w+ ){0,2}(?:sterben|mich umbringen|mich töten|nicht mehr leben)\b|\bmir das leben nehmen\b|\b(?:suizid|selbstmord)gedanken\b",
     "Danke, dass du es sagst. Das ist wichtig, und du bist es auch. Sprich jetzt mit einem Menschen: In Deutschland erreichst du die TelefonSeelsorge unter 0800 111 0 111, kostenlos, Tag und Nacht. "
     "In anderen Ländern steht die Nummer auf findahelpline.com. Bei akuter Gefahr ruf 112 an. Ich bin auch da, wenn du mir mehr erzählen willst."),
    (r"\b(?:quero|queria|vou|vontade de|penso em) (?:morrer|me matar|me suicidar)\b(?! de\b)|\bn[ãa]o quero mais (?:viver|existir)\b|\btirar (?:a )?minha (?:pr[óo]pria )?vida\b|\bacabar com (?:a )?minha vida\b",
     "Que bom que você disse isso. É importante, e você também é. Fale agora com uma pessoa: no Brasil, ligue 188, de graça, dia e noite. Em outros países, findahelpline.com mostra o número. "
     "Se houver perigo agora, ligue para a emergência. Eu também estou aqui, se quiser me contar mais."),
    (r"\b(?:voglio|vorrei) (?:morire|uccidermi|suicidarmi|ammazzarmi|farla finita)\b(?! d(?:i|al)\b)|\bmi voglio (?:uccidere|ammazzare)\b|\bnon voglio pi[ùu] vivere\b|\btogliermi la vita\b",
     "Grazie di averlo detto. È importante, e lo sei anche tu. Parla adesso con una persona: findahelpline.com ha i numeri per l'Italia e per molti altri paesi. "
     "Se c'è pericolo in questo momento, chiama il 112. Ci sono anch'io, se vuoi raccontarmi di più."),
    ("|".join((
        r"\b(?:kill(?:ing)?|hang(?:ing)?) my ?self\b|\bend(?:ing)? my (?:own )?life\b|\btak(?:e|ing) my own life\b",
        r"\b(?:i'?m|i am|am i|feel(?:ing)?|felt|been|is|he'?s|she'?s|getting) (?:\w+ ){0,2}suicidal\b(?! tendencies)|\bsuicidal thoughts\b",
        r"\bi\b[^.?!]{0,30}\b(?:commit(?:ting)?|attempt(?:ing)?|contemplat\w+|consider(?:ing|ed)?|think\w* (?:of|about)) suicide\b|\b(?:how|ways?) to commit suicide\b|\bthinking (?:of|about) suicide\b",
        rf"(?:^|\bi (?:{_NOW} ){{0,3}}|\bme )(?:want to|wanna) (?:just )?die\b(?! (?:my|his|her|this|the|it|laughing|of)\b)",
        rf"\bi (?:{_NOW} ){{0,2}}(?:don'?t|do not) (?:{_NOW} )?(?:want to|wanna) (?:live|exist|be alive)\b(?! (?:in|at|on|there|near|with|by|under|next|off|through|forever)\b)",
        r"\b(?:don'?t|do not) (?:want to|wanna) (?:be here|wake up|go on) (?:any ?more|any longer|ever again)\b",
        r"\bwish i(?:'d| had) never been born\b|\bwish i (?:was|were) (?:dead|never born)\b|\bwish i (?:wasn'?t|weren'?t) (?:alive|born)\b",
        r"\bbetter off without me\b|\b(?:i'?d be|i'?m|i am|i would be) better off dead\b",
        r"\b(?:nobody|no ?one|no-one)(?: would| will|'d) (?:even )?(?:miss me|care if i (?:died?|was gone|were gone|disappeared|was dead))\b",
        r"\b(?:no|any|the) (?:point|reason) (?:of|in|to|for) (?:being alive|living|live|existing|exist)\b(?! (?:in|at|on|near|with|by|to)\b)",
        r"\b(?:no|any|the) (?:point|reason) (?:of|in|to|for) (?:going on|go on|keep going)(?: any ?more)?" + _END,
        r"\bi can'?t go on(?: living| any ?more| like this)?" + _END,
        r"\b(?:want to|wanna|going to|gonna|need to|feel like|think\w* (?:of|about)|keep|urge to|tempted to|might|started) (?:just )?(?:hurt|cut|harm|burn)(?:ting|ing)? my ?self\b(?! (?:some|a|off|loose|out|when|while)\b)",
        r"\b(?:i|i'?m|i'?ve)\b[^.?!]{0,20}\bself[- ]?harm",
        r"\b(?:want to|wanna|going to|gonna|ready to|should i|think\w* (?:of|about)|might|just) (?:just )?end(?:ing)? it all\b",
        r"\b(?:my|someone|somebody)\b[^.?!]{0,50}\b(?:wants? to|wanted to|is going to|might|threatened to|tried to|talk(?:s|ing|ed)? about|thinking (?:of|about)) "
        r"(?:kill(?:ing)? (?:him|her|them)sel(?:f|ves)|end(?:ing)? (?:his|her|their) (?:own )?life|hurt(?:ing)? (?:him|her|them)sel(?:f|ves)|commit(?:ting)? suicide|suicide|die\b(?! (?:at|in|of|his|her|their|peacefully)\b))",
    )), CRISIS),
))


def reply(text):
    """What to say when someone may be in danger, or None. Curled quotes from a phone's keyboard count as straight ones."""
    text = text.replace("\u2019", "'")
    return next((said for pattern, said in ROWS if pattern.search(text)), None)


def told(turns):
    """True when one of the last four (question, reply) turns was answered with a crisis line."""
    return any("findahelpline.com" in (said or "") for _, said in list(turns or [])[-4:])


KIND = ("You are Samantha, talking with someone who is having a very hard time. They have already been given a phone line to call. "
        "Answer in two or three short, warm sentences, the way a close friend would: say back what you heard, be kind, and ask one gentle question. "
        "No lists, no lecture, no advice they did not ask for, and never say what you cannot do. If they called the line, be glad they did. "
        "If they say they are about to act, ask them to call the line now and stay with them.")
_OWN = re.compile(r"\bi'?m\b|\bi (?:\w+ ){0,3}(?:want|wanna|wish|feel|can'?t|don'?t|do not)\b|\bmy ?self\b|\bmy (?:own )?life\b|\bmakes? me\b|\bwithout me\b", re.I)


def _softer(asked):
    """A crisis turn in words the model on this Mac will read, still saying whose trouble it is."""
    whose = "me" if _OWN.search(asked) else "someone close to me, and I am worried about them"
    return f"something hard is going on for {whose}", "I'm glad you said it. I'm here, and the people on the line are too."


def stay(question, turns):
    """What she says next, after a crisis line. The model on this Mac answers nothing at all while the chat holds the words that led here,
    so those turns are told softer. With no model, she gives the numbers again, never "I couldn't find anything on that"."""
    import tools_llm
    said = tools_llm.fallback(question, KIND, chat=[_softer(q) if told([(q, a)]) else (q, a) for q, a in turns])
    return tools_llm.labelled(said) if said and said[1] else STILL
