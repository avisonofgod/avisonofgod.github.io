"""Transliteración académica (SBL simplificada) del hebreo vocalizado del WLC.

Se usa para publicar la fonética de cada palabra hebrea bajo el texto (campo `tr` de
`v1/he/<libro>/<cap>.json`). Es determinista y solo depende del texto con niqqud:
no inventa vocalización, la lee.

Reglas (consonantes):
    א ʾ (muda; ʾ solo si lleva vocal y no cierra la palabra)   ח ḥ
    ב v / בּ b        ט ṭ          ע ʿ (igual que א)            צ ṣ
    ג g / גּ g        י y          פ f / פּ p                  ק q
    ד d / דּ d        כ ḵ / כּ k    צ ץ ṣ                     ר r
    ה h              ל l          ש š (שׂ ś)                  ת t / תּ t
    ו w (o/u cuando es mater)     מ ם m   נ ן n   ס s

Reglas (vocales y signos):
    qamats/patah a · tsere/segol e · hiriq i · holam o · qubuts u · sheva ə
    sheva mudo tras vocal corta o en posición final
    vav con holam → o · vav con dagesh (shuruq) → u · yod sin signos tras i/e → i
    maqqef → - · sof pasuq → . · paseq → "" (se conserva el hueco en la lista)

El tetragrámaton (יהוה sin marcas) se translitera como «Adonai»: así se lee en la
tradición y evita una forma híbrida (las vocales del códice son las de Adonai).
"""

import re

TEAMIM = "\u0591-\u05af"
VOW = {"\u05b1": "e", "\u05b2": "a", "\u05b3": "o", "\u05b4": "i", "\u05b5": "e",
       "\u05b6": "e", "\u05b7": "a", "\u05b8": "a", "\u05b9": "o", "\u05ba": "o",
       "\u05bb": "u", "\u05c7": "a"}
SHORT = {"\u05b4", "\u05b6", "\u05b7", "\u05b2"}
MARKS = set(VOW) | {"\u05b0", "\u05bc", "\u05bd", "\u05bf", "\u05c1", "\u05c2", "\u05c4", "\u05c5"}
DAGESH, HIRIQ, SHEVA, SHIN_DOT, SIN_DOT = "\u05bc", "\u05b4", "\u05b0", "\u05c1", "\u05c2"
BGADKEFAT = set("בגדכפת")
LET = {"א": "", "ב": "v", "ג": "g", "ד": "d", "ה": "h", "ו": "w", "ז": "z", "ח": "ḥ",
       "ט": "ṭ", "י": "y", "כ": "ḵ", "ך": "ḵ", "ל": "l", "מ": "m", "ם": "m", "נ": "n",
       "ן": "n", "ס": "s", "ע": "", "פ": "f", "ף": "f", "צ": "ṣ", "ץ": "ṣ", "ק": "q",
       "ר": "r", "ש": "š", "ת": "t"}
DAGESH_LET = {"ב": "b", "ג": "g", "ד": "d", "כ": "k", "פ": "p", "ת": "t"}
YHWH = "יהוה"
SOF_PASUQ = "\u05c3"
MAQQEF = "\u05be"


def translit(word):
    """Fonética de una palabra del WLC (con niqqud y te'amim). Paseq → ""."""
    w = re.sub("[" + TEAMIM + "]", "", word or "")
    tail = ""
    if w.endswith(SOF_PASUQ):
        w, tail = w[:-1], "."
    return "-".join(x for x in (_segment(p) for p in w.split(MAQQEF)) if x) + tail


def verse(he):
    """Lista de transliteraciones paralela a `he.split()` (misma longitud)."""
    return [translit(w) for w in (he or "").split()]


def _units(segment):
    units = []
    for ch in segment:
        if "\u05d0" <= ch <= "\u05ea":
            units.append([ch, ""])
        elif ch in MARKS and units:
            units[-1][1] += ch
    return units


def _segment(segment):
    units = _units(segment)
    if not units:
        return ""
    if "".join(letter for letter, _ in units) == YHWH:
        return "Adonai"
    out, n = [], len(units)
    for i, (letter, marks) in enumerate(units):
        previous = next((m for _, mm in reversed(units[:i]) for m in mm if m in VOW), "")
        vowels = [VOW[m] for m in marks if m in VOW]
        dagesh = DAGESH in marks
        latin = LET.get(letter, "")
        if letter == "ש":
            if SIN_DOT in marks:
                latin = "ś"
            elif SHIN_DOT in marks:
                latin = "š"
        if dagesh and letter in BGADKEFAT:
            latin = DAGESH_LET[letter]
        if letter == "ו":
            if "\u05b9" in marks or "\u05ba" in marks:      # holam vav
                latin, vowels = "o", []
            elif dagesh and not vowels:                      # shuruq
                latin, vowels = "u", []
        if letter == "י" and HIRIQ in marks and not dagesh and i > 0:
            latin = "y"                                      # consonántica: šamayim
        elif letter == "י" and not marks and VOW.get(previous) in ("i", "e"):
            latin, vowels = "i", []                          # mater: bərēšit
        if letter in ("א", "ע"):
            if i == n - 1:
                latin, vowels = "", []                       # muda al final: bara, lo
            else:
                latin = "ʾ" if letter == "א" else "ʿ"
                if not vowels:                               # muda intermedia: bərēšit
                    latin = ""
        text = latin
        if vowels:
            text += vowels[0]
        elif SHEVA in marks and letter not in ("א", "ע"):
            mute = (i == n - 1) or (previous in SHORT)
            if not mute:
                text += "ə"
        out.append(text)
    return "".join(out).replace("ii", "i")
