# Copied from the JHAI blog-gate skill (skills/blog-gate/tests/snowball_en.py), unchanged.
import re

STOP_WORDS = frozenset("""i me my myself we our ours ourselves you you're you've you'll you'd your yours
yourself yourselves he him his himself she she's her hers herself it it's its itself they them their theirs
themselves what which who whom this that that'll these those am is are was were be been being have has had
having do does did doing a an the and but if or because as until while of at by for with about against between
into through during before after above below to from up down in out on off over under again further then once
here there when where why how all any both each few more most other some such no nor not only own same so than
too very s t can will just don don't should should've now d ll m o re ve y ain aren aren't couldn couldn't didn
didn't doesn doesn't hadn hadn't hasn hasn't haven haven't isn isn't ma mightn mightn't mustn mustn't needn
needn't shan shan't shouldn shouldn't wasn wasn't weren weren't won won't wouldn wouldn't""".split())

if len(STOP_WORDS) != 179:
    raise AssertionError("STOP_WORDS must have 179 entries, got %d" % len(STOP_WORDS))

_V = "aeiouy"
_EXC1 = {
    "skis": "ski", "skies": "sky", "dying": "die", "lying": "lie",
    "tying": "tie", "idly": "idl", "gently": "gentl", "ugly": "ugli",
    "early": "earli", "only": "onli", "singly": "singl",
    "sky": "sky", "news": "news", "howe": "howe", "atlas": "atlas",
    "cosmos": "cosmos", "bias": "bias", "andes": "andes",
}
_EXC2 = frozenset(["inning", "outing", "canning", "herring", "earring",
                   "proceed", "exceed", "succeed"])
_DOUBLES = ("bb", "dd", "ff", "gg", "mm", "nn", "pp", "rr", "tt")
_LI = "cdeghkmnrt"

_S2 = [
    ("ization", "ize"), ("ational", "ate"), ("fulness", "ful"),
    ("ousness", "ous"), ("iveness", "ive"), ("tional", "tion"),
    ("biliti", "ble"), ("lessli", "less"), ("entli", "ent"),
    ("ation", "ate"), ("alism", "al"), ("aliti", "al"), ("ousli", "ous"),
    ("iviti", "ive"), ("fulli", "ful"), ("enci", "ence"), ("anci", "ance"),
    ("abli", "able"), ("izer", "ize"), ("ator", "ate"), ("alli", "al"),
    ("bli", "ble"), ("ogi", "og"), ("li", ""),
]
_S3 = [
    ("ational", "ate"), ("tional", "tion"), ("alize", "al"),
    ("icate", "ic"), ("iciti", "ic"), ("ative", ""), ("ical", "ic"),
    ("ness", ""), ("ful", ""),
]
_S4 = ["ement", "ance", "ence", "able", "ible", "ment", "ant", "ent",
       "ism", "ate", "iti", "ous", "ive", "ize", "ion", "al", "er", "ic"]


def _is_short_syl(w, i):
    # short syllable ending at index i (inclusive) of w
    if i == 1:
        return w[0] in _V and w[1] not in _V
    if i >= 2:
        return (w[i] not in _V and w[i] not in "wxY"
                and w[i - 1] in _V and w[i - 2] not in _V)
    return False


def _regions(w):
    n = len(w)
    r1 = n
    for p in ("gener", "commun", "arsen"):
        if w.startswith(p):
            r1 = len(p)
            break
    else:
        for i in range(1, n):
            if w[i] not in _V and w[i - 1] in _V:
                r1 = i + 1
                break
    r2 = n
    for i in range(r1 + 1, n):
        if w[i] not in _V and w[i - 1] in _V:
            r2 = i + 1
            break
    return r1, r2


def _longest(w, table):
    best = None
    for s in table:
        suf = s[0] if isinstance(s, tuple) else s
        if w.endswith(suf) and (best is None or len(suf) > len(best)):
            best = suf
    return best


def stem(word):
    w = word
    if w.startswith("'"):
        w = w[1:]
    if len(w) <= 2:
        return w
    if w in _EXC1:
        return _EXC1[w]
    if w[0] == "y":
        w = "Y" + w[1:]
    chars = list(w)
    for i in range(1, len(chars)):
        if chars[i] == "y" and chars[i - 1] in _V:
            chars[i] = "Y"
    w = "".join(chars)
    r1, r2 = _regions(w)

    # step 0
    for s in ("'s'", "'s", "'"):
        if w.endswith(s):
            w = w[:-len(s)]
            break

    # step 1a
    if w.endswith("sses"):
        w = w[:-2]
    elif w.endswith("ied") or w.endswith("ies"):
        w = w[:-3] + ("i" if len(w) > 4 else "ie")
    elif w.endswith("us") or w.endswith("ss"):
        pass
    elif w.endswith("s"):
        if any(c in _V for c in w[:-2]):
            w = w[:-1]

    if w in _EXC2:
        return w

    # step 1b
    suf = _longest(w, ["eedly", "eed", "ingly", "edly", "ing", "ed"])
    if suf in ("eed", "eedly"):
        if len(w) - len(suf) >= r1:
            w = w[:-len(suf)] + "ee"
    elif suf:
        base = w[:-len(suf)]
        if any(c in _V for c in base):
            w = base
            if w.endswith(("at", "bl", "iz")):
                w += "e"
            elif w.endswith(_DOUBLES):
                w = w[:-1]
            elif r1 >= len(w) and len(w) >= 2 and _is_short_syl(w, len(w) - 1):
                w += "e"

    # step 1c
    if len(w) > 2 and w[-1] in "yY" and w[-2] not in _V:
        w = w[:-1] + "i"

    # step 2
    suf = _longest(w, _S2)
    if suf is not None and len(w) - len(suf) >= r1:
        rep = dict(_S2)[suf]
        if suf == "ogi":
            if w[:-3].endswith("l"):
                w = w[:-3] + rep
        elif suf == "li":
            if len(w) > 2 and w[-3] in _LI:
                w = w[:-2]
        else:
            w = w[:-len(suf)] + rep

    # step 3
    suf = _longest(w, _S3)
    if suf is not None and len(w) - len(suf) >= r1:
        rep = dict(_S3)[suf]
        if suf == "ative":
            if len(w) - 5 >= r2:
                w = w[:-5]
        else:
            w = w[:-len(suf)] + rep

    # step 4
    suf = _longest(w, _S4)
    if suf is not None and len(w) - len(suf) >= r2:
        if suf == "ion":
            if w[:-3].endswith(("s", "t")):
                w = w[:-3]
        else:
            w = w[:-len(suf)]

    # step 5
    if w.endswith("e"):
        pos = len(w) - 1
        if pos >= r2 or (pos >= r1 and not _is_short_syl(w, pos - 1)):
            w = w[:-1]
    elif w.endswith("l"):
        if len(w) - 1 >= r2 and w[-2] == "l":
            w = w[:-1]

    return w.replace("Y", "y")


def stems(text, synonyms=None):
    toks = re.findall(r"[a-z0-9]+", text.lower())
    out = set(stem(t) for t in toks if t not in STOP_WORDS)
    if synonyms:
        mapping = {}
        for group in synonyms:
            gs = sorted(set(stem(str(g).lower()) for g in group))
            if not gs:
                continue
            for s in gs:
                mapping[s] = gs[0]
        out = set(mapping.get(s, s) for s in out)
    return sorted(out)
