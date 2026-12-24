"""Commands in Spanish, French, German, Portuguese and Italian. A sentence that matches one of these patterns becomes the
English command it means, and then goes down exactly the same road: same router, same yes before a write, same laws. No
model, so it works offline and on any computer. The short replies come back in your language too; an answer read off a
page or a file stays in the language it was written in. A sentence that matches nothing is left alone.

web/langs.js is generated from these tables (scripts/gen_langs_js.py), so the landing page understands the same words.
Patterns are kept to what Python and JavaScript both read the same way.
"""
import re

NAMES = {"es": "Spanish", "fr": "French", "de": "German", "pt": "Portuguese", "it": "Italian"}
# words that join two steps
JOIN = {"es": "y luego|y después|luego|después|y", "fr": "et puis|et ensuite|puis|ensuite|et", "de": "und dann|dann|und",
        "pt": "e depois|depois|em seguida|e", "it": "e poi|poi|dopo|e"}
# politeness at either end
LEAD = {"es": "(?:por favor|oye|hola|samantha|puedes|podrías|quiero que)[, ]+", "fr": "(?:s'il te plaît|s'il vous plaît|bonjour|salut|samantha|peux-tu|pouvez-vous|tu peux)[, ]+",
        "de": "(?:bitte|hallo|hey|samantha|kannst du|könntest du)[, ]+", "pt": "(?:por favor|oi|olá|samantha|você pode|pode|podes)[, ]+",
        "it": "(?:per favore|ciao|samantha|puoi|potresti)[, ]+"}
TAIL = {"es": "[, ]+por favor", "fr": "[, ]+s'il (?:te|vous) plaît", "de": "[, ]+bitte", "pt": "[, ]+por favor", "it": "[, ]+per favore"}
# (pattern, the English command). $1 and $2 are what the pattern caught. First match wins.
SAYS = {
    "es": (
        (r"(?:abre|abrir|abra)(?: la (?:página|web|app|aplicación))? (.+)", "open $1"), (r"(?:ve|ir|vaya|entra) (?:a|al|en) (.+)", "go to $1"),
        (r"(?:busca|buscar|búscame) en (?:internet|la web|google) (.+)", "search for $1"), (r"(?:busca|buscar) (.+)", "search for $1"),
        (r"(?:haz|hacer|haga) clic en (.+)", "click $1"), (r"(?:pulsa|toca|presiona) (?:la tecla )?(?:intro|enter)", "press enter"), (r"(?:pulsa|toca|presiona)(?: en)? (.+)", "click $1"),
        (r"(?:escribe|escribir) (.+) en (.+)", "type $1 in $2"), (r"(?:escribe|escribir) (.+)", "type $1"),
        (r"(?:baja|desplázate hacia abajo)", "scroll down"), (r"(?:sube|desplázate hacia arriba)", "scroll up"), (r"(?:vuelve|volver|ve)(?: hacia)? atrás|vuelve", "go back"),
        (r"(?:pon|ajusta|sube|baja) el volumen (?:a|al) (\d+)(?: ?%| por ciento)?", "set the volume to $1"), (r"sube el volumen", "volume up"), (r"baja el volumen", "volume down"),
        (r"(?:qué|que) hora es en (.+)", "time in $1"), (r"(?:qué|que) hora es", "what time is it"), (r"(?:qué|que) día es(?: hoy)?", "what day is it"),
        (r"(?:qué|que) tiempo hace en (.+)", "weather in $1"), (r"(?:qué|que) tiempo hace", "weather"),
        (r"recuérdame (?:que |de )?(.+)", "remind me to $1"), (r"(?:apunta|anota|toma nota de)(?: que)? (.+)", "take a note $1"),
        (r"(?:pon|crea) un temporizador (?:de|para) (\d+) minutos?", "set a timer for $1 minutes"), (r"(?:pon|reproduce|toca) (?:la )?música", "play some music"),
        (r"(?:pausa|para)(?: la música)?", "pause"), (r"siguiente canción", "skip this song"), (r"(?:haz|toma) una captura(?: de pantalla)?", "take a screenshot"),
        (r"(?:cuánta|cuanta) batería (?:queda|tengo)", "battery"), (r"(?:cuántos|cuantos) días (?:faltan|quedan) para (.+)", "days until $1"), (r"(?:calcula|cuánto es|cuánto son) (.+)", "calculate $1"), (r"(?:léelo|léemelo|lee la página)", "read it"),
        (r"(?:encuentra|dime|muéstrame) (.+)", "find $1")),
    "fr": (
        (r"(?:ouvre|ouvrir|ouvrez)(?: (?:la page|le site|l'application|l'appli))? (.+)", "open $1"), (r"(?:va|vas|aller|allez) (?:à|au|sur) (.+)", "go to $1"),
        (r"(?:cherche|recherche|cherchez) sur (?:internet|le web|google) (.+)", "search for $1"), (r"(?:cherche|recherche|cherchez) (.+)", "search for $1"),
        (r"(?:clique|cliquer|cliquez) sur (.+)", "click $1"), (r"appuie sur (?:la touche )?entrée", "press enter"), (r"appuie sur (.+)", "click $1"),
        (r"(?:écris|tape|saisis) (.+) dans (.+)", "type $1 in $2"), (r"(?:écris|tape|saisis) (.+)", "type $1"),
        (r"(?:descends|défile vers le bas)", "scroll down"), (r"(?:remonte|défile vers le haut)", "scroll up"), (r"(?:reviens|retourne)(?: en arrière)?", "go back"),
        (r"(?:mets|règle|monte|baisse) le (?:volume|son) à (\d+)(?: ?%| pour cent)?", "set the volume to $1"), (r"(?:monte|augmente) le (?:volume|son)", "volume up"),
        (r"baisse le (?:volume|son)", "volume down"), (r"quelle heure est-il à (.+)", "time in $1"), (r"quelle heure est-il|il est quelle heure", "what time is it"),
        (r"(?:quel jour sommes-nous|on est quel jour)", "what day is it"), (r"quel temps fait-il à (.+)", "weather in $1"), (r"quel temps fait-il", "weather"),
        (r"rappelle-moi (?:de |d'|que )?(.+)", "remind me to $1"), (r"(?:note que|prends note(?: que| de)?) (.+)", "take a note $1"),
        (r"(?:mets|lance) un minuteur de (\d+) minutes?", "set a timer for $1 minutes"), (r"(?:mets|joue|lance) de la musique", "play some music"),
        (r"(?:mets en pause|pause)", "pause"), (r"(?:chanson|morceau) suivante?", "skip this song"), (r"(?:fais|prends) une capture(?: d'écran)?", "take a screenshot"),
        (r"(?:il reste combien de batterie|combien de batterie)", "battery"), (r"combien de jours (?:avant|jusqu'à) (.+)", "days until $1"), (r"(?:calcule|combien font) (.+)", "calculate $1"), (r"(?:lis-le|lis la page)", "read it"),
        (r"(?:trouve|dis-moi|montre-moi) (.+)", "find $1")),
    "de": (
        (r"(?:öffne|starte)(?: die (?:seite|app))? (.+)", "open $1"), (r"(?:geh|gehe) (?:zu|zur|zum|auf) (.+)", "go to $1"),
        (r"such(?:e)? (?:im internet|im web|bei google) nach (.+)", "search for $1"), (r"such(?:e)? (?:nach )?(.+)", "search for $1"),
        (r"klick(?:e)? (?:auf )?(.+)", "click $1"), (r"drück(?:e)? (?:die )?(?:eingabetaste|enter)", "press enter"), (r"drück(?:e)? (?:auf )?(.+)", "click $1"),
        (r"(?:schreib|schreibe|tippe) (.+) (?:in|ins) (.+)", "type $1 in $2"), (r"(?:schreib|schreibe|tippe) (.+)", "type $1"),
        (r"scroll(?:e)? (?:nach unten|runter)", "scroll down"), (r"scroll(?:e)? (?:nach oben|hoch)", "scroll up"), (r"(?:geh|gehe) zurück|zurück", "go back"),
        (r"(?:stell|stelle|setz|setze) die lautstärke auf (\d+)(?: ?%| prozent)?", "set the volume to $1"), (r"(?:mach )?(?:es )?lauter", "volume up"), (r"(?:mach )?(?:es )?leiser", "volume down"),
        (r"wie spät ist es in (.+)", "time in $1"), (r"wie spät ist es|wie viel uhr ist es", "what time is it"), (r"welcher tag ist heute", "what day is it"),
        (r"wie ist das wetter in (.+)", "weather in $1"), (r"wie ist das wetter", "weather"),
        (r"erinner(?:e)? mich (?:daran,? |an )?(.+)", "remind me to $1"), (r"(?:notier|notiere|schreib auf)(?: dass)? (.+)", "take a note $1"),
        (r"(?:stell|stelle) einen timer (?:auf|für) (\d+) minuten?", "set a timer for $1 minutes"), (r"spiel(?:e)? musik", "play some music"), (r"(?:pausiere|pause)", "pause"),
        (r"nächstes lied", "skip this song"), (r"mach(?:e)? (?:einen screenshot|ein bildschirmfoto)", "take a screenshot"), (r"wie voll ist (?:der akku|die batterie)", "battery"),
        (r"wie viele tage (?:sind es )?(?:noch )?bis (.+)", "days until $1"), (r"(?:berechne|rechne|(?:was|wie ?viel) (?:ist|sind|macht|ergibt)) (\d.*)", "calculate $1"), (r"lies (?:es|die seite)(?: vor)?", "read it"), (r"(?:finde|zeig mir|sag mir) (.+)", "find $1")),
    "pt": (
        (r"(?:abra|abre|abrir)(?: (?:a página|o site|o aplicativo|o app))? (.+)", "open $1"), (r"(?:vá|vai|ir) (?:para|a|ao) (.+)", "go to $1"),
        (r"(?:pesquise|pesquisa|procure|procura|busque) (?:na internet|na web|no google) (?:por )?(.+)", "search for $1"), (r"(?:pesquise|pesquisa|procure|procura|busque)(?: por)? (.+)", "search for $1"),
        (r"(?:clique|clica) (?:em|no|na) (.+)", "click $1"), (r"(?:aperte|pressione|carrega em) (?:a tecla )?enter", "press enter"), (r"(?:aperte|pressione|toque em) (.+)", "click $1"),
        (r"(?:escreva|escreve|digite|digita) (.+) (?:em|no|na) (.+)", "type $1 in $2"), (r"(?:escreva|escreve|digite|digita) (.+)", "type $1"),
        (r"(?:role|desça|desce)(?: para baixo)?", "scroll down"), (r"(?:suba|sobe|role para cima)", "scroll up"), (r"(?:volte|volta)(?: atrás)?", "go back"),
        (r"(?:coloque|coloca|ponha|põe) o volume em (\d+)(?: ?%| por cento)?", "set the volume to $1"), (r"(?:aumente|aumenta) o volume", "volume up"), (r"(?:abaixe|abaixa|diminua) o volume", "volume down"),
        (r"que horas são em (.+)", "time in $1"), (r"que horas são", "what time is it"), (r"que dia é hoje", "what day is it"),
        (r"como está o tempo em (.+)", "weather in $1"), (r"como está o tempo", "weather"), (r"(?:me lembre|lembre-me|lembra-me|me lembra) (?:de |que )?(.+)", "remind me to $1"),
        (r"(?:anote|anota|tome nota)(?: que| de)? (.+)", "take a note $1"), (r"(?:coloque|coloca|crie|põe) um temporizador de (\d+) minutos?", "set a timer for $1 minutes"),
        (r"(?:toque|toca) (?:uma )?música", "play some music"), (r"(?:pause|pausa)(?: a música)?", "pause"), (r"próxima música", "skip this song"),
        (r"(?:tire|tira|faça) uma captura(?: de tela| de ecrã)?", "take a screenshot"), (r"quanta bateria (?:resta|tenho)", "battery"), (r"quantos dias faltam para (.+)", "days until $1"), (r"(?:calcule|calcula|quanto é) (.+)", "calculate $1"),
        (r"(?:leia|lê) (?:isso|a página)|leia", "read it"), (r"(?:encontre|encontra|me diga|diga-me|mostre) (.+)", "find $1")),
    "it": (
        (r"(?:apri|aprire)(?: (?:la pagina|il sito|l'app))? (.+)", "open $1"), (r"(?:vai|andare) (?:a|al|su) (.+)", "go to $1"),
        (r"(?:cerca|cercare) (?:su internet|sul web|su google) (.+)", "search for $1"), (r"(?:cerca|cercare) (.+)", "search for $1"),
        (r"(?:clicca|fai clic) su (.+)", "click $1"), (r"premi (?:il tasto )?invio", "press enter"), (r"premi (?:su )?(.+)", "click $1"),
        (r"(?:scrivi|digita) (.+) (?:in|nel|nella) (.+)", "type $1 in $2"), (r"(?:scrivi|digita) (.+)", "type $1"),
        (r"scorri (?:in |verso il )?(?:giù|basso)", "scroll down"), (r"scorri (?:in |verso l')?(?:su|alto)", "scroll up"), (r"(?:torna|vai) indietro", "go back"),
        (r"(?:metti|imposta) il volume (?:a|al) (\d+)(?: ?%| per cento)?", "set the volume to $1"), (r"alza il volume", "volume up"), (r"abbassa il volume", "volume down"),
        (r"che ore sono (?:a|in) (.+)", "time in $1"), (r"che ore? (?:sono|è)", "what time is it"), (r"che giorno è(?: oggi)?", "what day is it"),
        (r"che tempo fa (?:a|in) (.+)", "weather in $1"), (r"che tempo fa", "weather"), (r"ricordami (?:di |che )?(.+)", "remind me to $1"), (r"(?:annota|prendi nota)(?: che| di)? (.+)", "take a note $1"),
        (r"(?:metti|imposta) un timer di (\d+) minut[io]", "set a timer for $1 minutes"), (r"(?:metti|suona) (?:la |della )?musica", "play some music"), (r"(?:metti in )?pausa", "pause"),
        (r"(?:prossima canzone|canzone successiva)", "skip this song"), (r"(?:fai|cattura) (?:uno screenshot|una schermata)", "take a screenshot"), (r"quanta batteria (?:resta|ho)", "battery"),
        (r"quanti giorni mancano a (.+)", "days until $1"), (r"(?:calcola|quanto fa) (.+)", "calculate $1"), (r"(?:leggilo|leggi la pagina)", "read it"), (r"(?:trova|dimmi|mostrami) (.+)", "find $1")),
}
# names that change between languages, only where a place or an app is expected
WORDS = {"tokio": "tokyo", "tóquio": "tokyo", "londres": "london", "londra": "london", "nueva york": "new york", "nova york": "new york", "nova iorque": "new york", "parís": "paris", "parigi": "paris",
         "roma": "rome", "berlín": "berlin", "berlim": "berlin", "berlino": "berlin", "pekín": "beijing", "pékin": "beijing", "peking": "beijing", "pequim": "beijing", "pechino": "beijing",
         "moscú": "moscow", "moscou": "moscow", "moskau": "moscow", "mosca": "moscow", "madri": "madrid", "lisboa": "lisbon", "lisbonne": "lisbon", "lissabon": "lisbon", "lisbona": "lisbon",
         "calculadora": "calculator", "calculatrice": "calculator", "taschenrechner": "calculator", "calcolatrice": "calculator", "notas": "notes", "notizen": "notes", "note": "notes",
         "calendario": "calendar", "calendário": "calendar", "calendrier": "calendar", "kalender": "calendar", "correo": "mail", "ajustes": "system settings", "réglages": "system settings",
         "einstellungen": "system settings", "impostazioni": "system settings", "ajustes do sistema": "system settings",
         "navidad": "christmas", "noël": "christmas", "weihnachten": "christmas", "natal": "christmas", "natale": "christmas"}
# sums: the words between the numbers
SUMS = {"es": ((r"(?:%|por ciento) del? ", "% of "), (" por ", " times "), (" (?:entre|dividido por) ", " divided by "), (" más ", " plus "), (" menos ", " minus ")),
        "fr": ((r"(?:%|pour cent) de ", "% of "), (" fois ", " times "), (" divisé par ", " divided by "), (" plus ", " plus "), (" moins ", " minus ")),
        "de": ((r"(?:%|prozent) von ", "% of "), (" mal ", " times "), (" (?:geteilt )?durch ", " divided by "), (" plus ", " plus "), (" minus ", " minus ")),
        "pt": ((r"(?:%|por cento) de ", "% of "), (" (?:vezes|por) ", " times "), (" dividido por ", " divided by "), (" mais ", " plus "), (" menos ", " minus ")),
        "it": ((r"(?:%|per cento) di ", "% of "), (" per ", " times "), (" diviso ", " divided by "), (" più ", " plus "), (" meno ", " minus "))}
# the same names on the way back, and the sky: English, then es fr de pt it
_BACK = """tokyo|Tokio|Tokyo|Tokio|Tóquio|Tokyo
london|Londres|Londres|London|Londres|Londra
new york|Nueva York|New York|New York|Nova York|New York
paris|París|Paris|Paris|Paris|Parigi
rome|Roma|Rome|Rom|Roma|Roma
berlin|Berlín|Berlin|Berlin|Berlim|Berlino
beijing|Pekín|Pékin|Peking|Pequim|Pechino
moscow|Moscú|Moscou|Moskau|Moscou|Mosca
madrid|Madrid|Madrid|Madrid|Madri|Madrid
lisbon|Lisboa|Lisbonne|Lissabon|Lisboa|Lisbona
calculator|Calculadora|Calculatrice|Rechner|Calculadora|Calcolatrice
notes|Notas|Notes|Notizen|Notas|Note
calendar|Calendario|Calendrier|Kalender|Calendário|Calendario
christmas|Navidad|Noël|Weihnachten|Natal|Natale
sunny|soleado|ensoleillé|sonnig|ensolarado|soleggiato
clear|despejado|dégagé|klar|céu limpo|sereno
partly cloudy|parcialmente nublado|partiellement nuageux|teilweise bewölkt|parcialmente nublado|parzialmente nuvoloso
cloudy|nublado|nuageux|bewölkt|nublado|nuvoloso
overcast|cubierto|couvert|bedeckt|encoberto|coperto
mist|neblina|brume|Dunst|neblina|foschia
fog|niebla|brouillard|Nebel|nevoeiro|nebbia
light drizzle|llovizna|bruine légère|leichter Nieselregen|garoa fraca|pioggerella
patchy rain nearby|lluvia dispersa|pluie éparse|stellenweise Regen|chuva dispersa|pioggia sparsa
light rain|lluvia ligera|pluie légère|leichter Regen|chuva fraca|pioggia leggera
light rain shower|chubasco ligero|averse légère|leichter Regenschauer|pancada fraca de chuva|rovescio leggero
moderate rain|lluvia moderada|pluie modérée|mäßiger Regen|chuva moderada|pioggia moderata
heavy rain|lluvia intensa|forte pluie|starker Regen|chuva forte|pioggia forte
light snow|nieve ligera|neige légère|leichter Schneefall|neve fraca|neve leggera
moderate snow|nieve moderada|neige modérée|mäßiger Schneefall|neve moderada|neve moderata
heavy snow|nieve intensa|forte neige|starker Schneefall|neve forte|neve forte"""
BACK = {lang: {row.split("|")[0]: row.split("|")[n] for row in _BACK.split("\n")} for n, lang in enumerate(("es", "fr", "de", "pt", "it"), 1)}
_EN_MONTHS = "January February March April May June July August September October November December"
MONTHS = {"es": "enero febrero marzo abril mayo junio julio agosto septiembre octubre noviembre diciembre", "fr": "janvier février mars avril mai juin juillet août septembre octobre novembre décembre",
          "de": "Januar Februar März April Mai Juni Juli August September Oktober November Dezember", "pt": "janeiro fevereiro março abril maio junho julho agosto setembro outubro novembro dezembro",
          "it": "gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre"}
DAY = {"es": "{0} de {1}", "fr": "{0} {1}", "de": "{0}. {1}", "pt": "{0} de {1}", "it": "{0} {1}"}
ARTICLE = "(?:la|el|los|las|le|les|l'|die|der|das|den|o|a|os|as|il|lo|gli|i) ?"
# a button that commits to something, in the languages above; tools_navigate asks about these the way it does in English
ACTS = {
    "pay": "compr(?:ar|a|e|o)|pagar|paga|pagare|acheter|achete|achète|payer|commander|kaufen|bezahlen|zahlungspflichtig|bestellen|acquista|acquistare|ordina|suscrib\\w*|abonn\\w*|assin(?:ar|e)",
    "destroy": "eliminar|elimina|eliminare|borrar|borra|supprimer|effacer|löschen|entfernen|excluir|apagar|cancella|cancellare",
    "send": "enviar|envia|envía|publicar|envoyer|publier|partager|senden|abschicken|absenden|veröffentlichen|teilen|invia|inviare|pubblica|condividi",
    "grant": "permitir|autorizar|instalar|autoriser|installer|erlauben|zulassen|installieren|consenti|autorizza|installa",
}
# her own short replies. {0}, {1} are what the pattern caught
REPLIES = (
    (r"Opened (.+) in (?:Chrome|your browser)\.", {"es": "Abrí {0} en el navegador.", "fr": "J'ai ouvert {0} dans le navigateur.", "de": "{0} ist im Browser offen.", "pt": "Abri {0} no navegador.", "it": "Ho aperto {0} nel browser."}),
    (r"Opened (.+)\.", {"es": "Abrí {0}.", "fr": "J'ai ouvert {0}.", "de": "{0} ist offen.", "pt": "Abri {0}.", "it": "Ho aperto {0}."}),
    (r"Searching for '(.+)' in (?:Chrome|your browser)\.", {"es": "Buscando {0} en el navegador.", "fr": "Je cherche {0} dans le navigateur.", "de": "Ich suche {0} im Browser.", "pt": "Procurando {0} no navegador.", "it": "Cerco {0} nel browser."}),
    (r"No app called '(.+)' on this (?:Mac|computer)\.", {"es": "No hay ninguna app llamada {0} aquí.", "fr": "Il n'y a pas d'app appelée {0} ici.", "de": "Hier gibt es keine App namens {0}.", "pt": "Não há nenhum app chamado {0} aqui.", "it": "Qui non c'è nessuna app chiamata {0}."}),
    (r"Volume at (\d+)\.", {"es": "Volumen al {0}.", "fr": "Volume à {0}.", "de": "Lautstärke auf {0}.", "pt": "Volume em {0}.", "it": "Volume a {0}."}),
    (r"Noted: (.+)", {"es": "Anotado: {0}", "fr": "C'est noté : {0}", "de": "Notiert: {0}", "pt": "Anotado: {0}", "it": "Annotato: {0}"}),
    (r"I'll remind you: (.+)", {"es": "Te lo recordaré: {0}", "fr": "Je te le rappellerai : {0}", "de": "Ich erinnere dich: {0}", "pt": "Vou te lembrar: {0}", "it": "Te lo ricorderò: {0}"}),
    (r"Timer set for (\d+) minutes\.", {"es": "Temporizador de {0} minutos en marcha.", "fr": "Minuteur de {0} minutes lancé.", "de": "Timer auf {0} Minuten gestellt.", "pt": "Temporizador de {0} minutos ligado.", "it": "Timer di {0} minuti avviato."}),
    (r"Playing\.", {"es": "Suena la música.", "fr": "La musique joue.", "de": "Musik läuft.", "pt": "Tocando.", "it": "La musica suona."}),
    (r"Paused\.", {"es": "En pausa.", "fr": "En pause.", "de": "Pausiert.", "pt": "Pausado.", "it": "In pausa."}),
    (r"Skipped\.", {"es": "Siguiente.", "fr": "Morceau suivant.", "de": "Nächstes Lied.", "pt": "Próxima.", "it": "Prossima."}),
    (r"Saved (.+)\.", {"es": "Guardé {0}.", "fr": "J'ai enregistré {0}.", "de": "{0} ist gespeichert.", "pt": "Salvei {0}.", "it": "Ho salvato {0}."}),
    (r"Okay, I will not\.", {"es": "Vale, no lo hago.", "fr": "D'accord, je ne le fais pas.", "de": "Okay, ich lasse es.", "pt": "Certo, não vou fazer.", "it": "Va bene, non lo faccio."}),
    (r"Done\. I'm on (.+?), (https?://\S+)\.", {"es": "Listo. Estoy en {0}, {1}.", "fr": "Voilà. Je suis sur {0}, {1}.", "de": "Fertig. Ich bin auf {0}, {1}.", "pt": "Pronto. Estou em {0}, {1}.", "it": "Fatto. Sono su {0}, {1}."}),
    (r"Done, in (.+)\.", {"es": "Listo, en {0}.", "fr": "Voilà, dans {0}.", "de": "Fertig, in {0}.", "pt": "Pronto, em {0}.", "it": "Fatto, in {0}."}),
    (r"(.+): (.+), \+?(-?\d+)°C, feels \+?(-?\d+)°C", {"es": "{0}: {1}, {2} °C, sensación de {3} °C", "fr": "{0} : {1}, {2} °C, ressenti {3} °C", "de": "{0}: {1}, {2} °C, gefühlt {3} °C", "pt": "{0}: {1}, {2} °C, sensação de {3} °C", "it": "{0}: {1}, {2} °C, percepiti {3} °C"}),
    (r"(\d+) days until (.+)\.", {"es": "Faltan {0} días para el {1}.", "fr": "Encore {0} jours avant le {1}.", "de": "Noch {0} Tage bis zum {1}.", "pt": "Faltam {0} dias para {1}.", "it": "Mancano {0} giorni al {1}."}),
    (r"It is (\d+:\d\d [AP]M) on \w+ in (.+)\.", {"es": "Son las {0} en {1}.", "fr": "Il est {0} à {1}.", "de": "Es ist {0} in {1}.", "pt": "São {0} em {1}.", "it": "Sono le {0} a {1}."}),
)
_I = re.I
_ACT = {kind: re.compile(r"\b(?:" + words + r")\b", re.I) for kind, words in ACTS.items()}
_HOT = {c: tuple((re.compile("^(?:" + p + ")$", _I), to) for p, to in rows) for c, rows in SAYS.items()}


def acts(text):
    """The committing kinds of act a label names in any of her languages ("Kostenpflichtig bestellen" -> {"pay"})."""
    return {kind for kind, pattern in _ACT.items() if pattern.search(text or "")}


def _word(caught):
    """A city or an app by its English name, with or without its article; anything else as it was said."""
    low = (caught or "").lower()
    return WORDS.get(low) or WORDS.get(re.sub("^" + ARTICLE, "", low)) or caught or ""


def _one(text, lang):
    """One step in one language as its English command, or None."""
    t = text.strip(" .!?¿¡")
    t = re.sub("^(?:" + LEAD[lang] + ")+", "", t, flags=_I)
    t = re.sub("(?:" + TAIL[lang] + ")$", "", t, flags=_I)
    for pattern, to in _HOT[lang]:
        m = pattern.match(t)
        if m:
            got = [_word(g) for g in m.groups()]
            for words, sign in SUMS[lang] if to.startswith("calculate") else ():
                got[0] = re.sub(words, sign, got[0], flags=_I)
            return re.sub(r"\$(\d)", lambda d: got[int(d[1]) - 1], to)
    return None


def english(query):
    """(the English command, the language code) for a command in one of her languages, or None. Two or more steps joined
    by "and" or "then" are each understood on their own, and a piece that is no command belongs to the step before it."""
    q = query.strip()
    if not q or len(q) > 400:
        return None
    best = None
    for lang in SAYS:
        parts, out = re.split(r"\s*[,;]\s*(?:(?:" + JOIN[lang] + r")\s+)?|\s+(?:" + JOIN[lang] + r")\s+", q, flags=_I), []
        if not _one(parts[0], lang):
            continue
        held = [parts[0]]
        rest = q[len(parts[0]):]
        for p in parts[1:]:  # keep the words between, for a piece that turns out to be part of the last step
            at = rest.find(p)
            if _one(p, lang):
                held.append(p)
            else:
                held[-1] += rest[:at] + p
            rest = rest[at + len(p):]
        out = [_one(h, lang) for h in held]
        if all(out):
            score = (len(out), -sum(len(o) for o in out))
            if best is None or score > best[0]:
                best = (score, ", then ".join(out), lang)
    return best[1:] if best else None


def _own(caught, lang):
    """A place, an app, the sky, a date or a clock time the way your language writes it; anything else as it is."""
    clock = re.match(r"^(\d+):(\d\d) ([AP])M$", caught)
    if clock:
        return f"{int(clock[1]) % 12 + (12 if clock[3] == 'P' else 0):02d}:{clock[2]}"
    day = re.match("^(" + _EN_MONTHS.replace(" ", "|") + r") (\d+)(?:, (\d{4}))?$", caught)
    if day:
        year = (" de " if lang in ("es", "pt") else " ") + day[3] if day[3] else ""
        return DAY[lang].format(day[2], MONTHS[lang].split()[_EN_MONTHS.split().index(day[1])]) + year
    return BACK[lang].get(caught.lower(), caught)


def reply(text, lang):
    """One of her short replies in your language; anything else, word for word."""
    lines = []
    for line in text.split("\n"):
        for pattern, said in REPLIES:
            m = re.match("^(?:" + pattern + ")$", line)
            if m:
                line = said[lang].format(*(_own(g, lang) for g in m.groups()))
                break
        lines.append(line)
    return "\n".join(lines)
