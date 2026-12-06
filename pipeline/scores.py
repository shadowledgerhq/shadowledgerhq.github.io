"""Lecture des scores dans du texte (tri 1 : titre, description, sous-titres ; aussi texte OCR).

Référence : docs/SPEC_ETAPE1.md §2.2. Bibliothèque standard uniquement.

- nombres(texte)            -> scores sous forme de nombre (POC, HOTM, GB)
- chronos(texte)            -> chronos en secondes (BOT)
- rage_counts(texte, labels) -> Rage Count entiers (GB, v5) : `165 RC`, `RC 167`, `332RC`, `Rage Count 165`
- candidats(texte, mode, plage) -> nombres ou chronos du mode, dans la plage plausible
- extraire(texte, mode, config) -> meilleur candidat + autres, ou None ; NON_GERE si le
                                   mode n'a pas de plage (GB [EN ATTENTE])

Chaque candidat : {"valeur": int|float, "arrondi": bool, "brut": str, "pos": int}.
`arrondi` = forme abrégée (2.1B, 131조 4497억) ou chrono sans millièmes : valeur non exacte.
"""
import re

NON_GERE = "non_gere"

_ESP = "[    ]"  # espace, insécable, fine, fine insécable
_UNITES_CJK = {"만": 10**4, "万": 10**4, "억": 10**8, "億": 10**8, "亿": 10**8,
               "조": 10**12, "兆": 10**12}
_SUFFIXES = {"k": 10**3, "m": 10**6, "b": 10**9, "bn": 10**9, "t": 10**12}
_FIN = r"(?![\d]|[.,]\d)"

_RE_NOMBRE = re.compile(
    r"(?<![A-Za-z\d.,])(?:"
    r"(?P<cjk>(?:\d+(?:[.,]\d+)*\s*[조兆억億亿만万]\s*)+\d*)"
    r"|(?P<latin>\d+(?:[.,]\d+)*\s?(?:bn|[kmbt]))(?![a-z])"
    rf"|(?P<milliers>\d{{1,3}}(?:,\d{{3}})+{_FIN}|\d{{1,3}}(?:\.\d{{3}})+{_FIN}"
    rf"|\d{{1,3}}(?:{_ESP}\d{{3}})+{_FIN})"
    r"|(?P<simple>\d+(?:[.,]\d+)?)"
    r")",
    re.IGNORECASE,
)

def _chrono(avec_millis):
    """Regex des chronos. `avec_millis` (BOT) ajoute v3 : \\d{1,3}[.;:,]\\d{3} = secondes.millisecondes,
    avec ou sans unité (19.558 / 23;223s) ; v35 : avec la virgule, l'unité (s, sec, seconds, 초, 秒) est obligatoire ; hors BOT cette forme est un nombre à milliers (131,449,789)."""
    s4 = (r"|(?P<s4>\d{1,3})(?P<sep4>[.;:,])(?P<ms4>\d{3})(?!\d|[.;:,]\d)(?:\s*(?P<u4>seconds?|secs?|s|초|秒))?"
          if avec_millis else "")
    return re.compile(
        r"(?<![A-Za-z\d.,:;])(?:"
        r"(?P<m3>\d+)\s*(?:m|min|분|分)\s*(?P<s3>\d+)(?:[.,](?P<ms3>\d{1,3}))?\s*(?:s|sec|초|秒)"
        r"|(?:(?P<h1>\d{1,2}):)?(?P<m1>\d{1,2}):(?P<s1>\d{2})(?:[.,](?P<ms1>\d{1,3}))?(?![\d:])"
        + s4 +
        r"|(?P<s2>\d+)(?:[.,](?P<ms2>\d{1,3}))?\s*(?:seconds?|secs?|s|초|秒)"
        r")(?![a-z])",
        re.IGNORECASE,
    )


_RE_CHRONO = _chrono(True)
_RE_CHRONO_STD = _chrono(False)

_MOIS = (r"(?:jan|feb|fev|fév|mar|apr|avr|may|mai|jun|juin|jul|juil|aug|aoû|aou|sep|oct|nov|dec|déc)"
         r"[a-zéû]*\.?")
_RE_DATES = [
    re.compile(r"(?<![\d.,])\d{4}\s?[-/.年]\s?\d{1,2}\s?[-/.月]\s?\d{1,2}日?(?!\d)"),
    re.compile(r"(?<![\d.,])\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}(?!\d)"),
    re.compile(r"(?<![\d.,])\d{1,2}/\d{1,2}(?![\d/])"),
    re.compile(r"\d{4}\s*년\s*\d{1,2}\s*월(?:\s*\d{1,2}\s*일)?"),
    re.compile(r"\d{1,2}\s*월\s*\d{1,2}\s*일"),
    re.compile(r"\d{1,2}\s*月\s*\d{1,2}\s*日"),
    re.compile(rf"\b\d{{1,2}}(?:er|st|nd|rd|th)?\s+{_MOIS}(?:\s+\d{{4}})?", re.IGNORECASE),
    re.compile(rf"\b{_MOIS}\s+\d{{1,2}}(?:st|nd|rd|th)?(?:,?\s*\d{{4}})?", re.IGNORECASE),
    re.compile(r"\b\d{3,4}p\d{0,2}\b|\b[48]k\b|\b\d{2,3}\s?fps\b", re.IGNORECASE),  # 1080p, 4K, 60fps
]
# Contexte qui fait ignorer un nombre : avant (fin du texte qui précède) / après.
_AVANT_IGNORE = re.compile(
    r"(?:\blv|\bniv|\blevel|레벨|\bcp|전투력|투력|戦闘力|\bpower|\bpuissance|제|第|\bgate|\bporte"
    r"|\bseason|\bsaison|\bs|\bep|\bpart|\bvol|#|\btop|\brank)\s*[.:：]?\s*$",
    re.IGNORECASE,
)
_APRES_IGNORE = re.compile(
    r"^\s*(?:(?:cp|power|puissance)\b(?!\s*[:：]?\s*\d)|관문|関門|년|年|월|月|일|日|위|位|성|star|★|lv\b)",
    re.IGNORECASE,
)


def _normaliser(s, abrege):
    """Chaîne de chiffres et séparateurs -> nombre. `abrege` : suivi d'un suffixe (K, 억…)."""
    s = re.sub(_ESP, " ", s.strip())
    seps = re.findall(r"[^\d]", s)
    if not seps:
        return int(s)
    groupes = re.split(r"[^\d]", s)
    if len(set(seps)) == 1:
        sep = seps[0]
        milliers = all(len(g) == 3 for g in groupes[1:]) and 1 <= len(groupes[0]) <= 3
        if sep == " " or (milliers and (len(seps) >= 2 or not abrege)):
            return int("".join(groupes))
        if len(seps) == 1:
            return float(groupes[0] + "." + groupes[1])
        return None  # 1.2.3 : pas un nombre
    # Deux séparateurs différents : le dernier est décimal, les autres des milliers.
    dernier = max(s.rfind(","), s.rfind("."))
    entier = re.sub(r"[^\d]", "", s[:dernier])
    return float(entier + "." + s[dernier + 1:])


def _masquer(texte, motifs):
    for motif in motifs:
        texte = motif.sub(lambda m: " " * len(m.group(0)), texte)
    return texte


def _contexte_ignore(texte, debut, fin):
    return bool(_AVANT_IGNORE.search(texte[max(0, debut - 14):debut])
                or _APRES_IGNORE.search(texte[fin:fin + 8]))


def _valeur_cjk(brut):
    total, ordre_prec = 0, None
    for num, unite in re.findall(r"(\d+(?:[.,]\d+)*)\s*([조兆억億亿만万])", brut):
        mult = _UNITES_CJK[unite]
        if ordre_prec is not None and mult >= ordre_prec:
            return None  # unités non décroissantes : forme inconnue
        v = _normaliser(num, abrege=True)
        if v is None:
            return None
        total += v * mult
        ordre_prec = mult
    reste = re.search(r"[조兆억億亿만万]\s*(\d+)\s*$", brut)
    if reste:
        total += int(reste.group(1))
    return int(round(total))


def nombres(texte):
    """Scores sous forme de nombre (hors chronos, dates, niveaux, puissance, portes)."""
    texte = texte or ""
    propre = _masquer(texte, _RE_DATES + [_RE_CHRONO_STD])
    res = []
    for m in _RE_NOMBRE.finditer(propre):
        brut = m.group(0).rstrip()
        debut, fin = m.start(), m.start() + len(brut)
        if _contexte_ignore(propre, debut, fin):
            continue
        if m.group("cjk"):
            v, arrondi = _valeur_cjk(brut), True
        elif m.group("latin"):
            mm = re.match(r"(.*?)\s?(bn|[kmbt])$", brut, re.IGNORECASE)
            base = _normaliser(mm.group(1), abrege=True)
            v = None if base is None else int(round(base * _SUFFIXES[mm.group(2).lower()]))
            arrondi = True
        else:
            v, arrondi = _normaliser(brut, abrege=False), False
            if isinstance(v, int) and m.group("simple") and 1900 <= v <= 2099 and len(brut) == 4:
                continue  # année
        if v is None:
            continue
        res.append({"valeur": v, "arrondi": arrondi, "brut": brut, "pos": debut})
    return res


def chronos(texte):
    """Chronos en secondes (3 décimales). `arrondi` = pas de millièmes."""
    texte = texte or ""
    propre = _masquer(texte, _RE_DATES)
    res = []
    for m in _RE_CHRONO.finditer(propre):
        g = m.groupdict()
        if g["s3"] is not None:
            h, mi, s, ms = 0, int(g["m3"]), int(g["s3"]), g["ms3"]
        elif g["s1"] is not None:
            h, mi, s, ms = int(g["h1"] or 0), int(g["m1"]), int(g["s1"]), g["ms1"]
        elif g.get("s4") is not None:
            if g["sep4"] == "," and not g["u4"]:
                continue        # v35 : « 10,000 » sans unité = nombre à séparateur de milliers, pas un chrono (le point et le point-virgule restent des chronos)
            h, mi, s, ms = 0, 0, int(g["s4"]), g["ms4"]
        else:
            h, mi, s, ms = 0, 0, int(g["s2"]), g["ms2"]
        if (g["s1"] is not None or g["s3"] is not None) and s >= 60:
            continue
        frac = int(ms.ljust(3, "0")) / 1000 if ms else 0.0
        valeur = round(h * 3600 + mi * 60 + s + frac, 3)
        res.append({"valeur": valeur, "arrondi": not ms or len(ms) < 3, "decimales": min(3, len(ms)) if ms else 0,
                    "brut": m.group(0).strip(), "pos": m.start()})
    return res


_HORODATAGE = r"(?<![\d:.,])(?:\d{1,2}:)?\d{1,2}:\d{2}(?![\d:]|[.,]\d)"  # m:ss ou h:mm:ss, sans millièmes
_RE_HORODATAGE = re.compile(_HORODATAGE)
_RE_LIGNE_CHAPITRE = re.compile(rf"^[ \t\W_]{{0,6}}{_HORODATAGE}[^\n]*", re.MULTILINE)


def _secondes(h):
    p = [int(x) for x in h.split(":")]
    return sum(v * m for v, m in zip(reversed(p), (1, 60, 3600)))


def masquer_chapitres(description, mode=None):
    """v3 §2.2 : exclut (masque) les chapitres d'une description :
    - toute ligne qui commence par un horodatage (« 0:12 … ») ;
    - tous les horodatages, s'il y en a au moins 2 croissants dans la description ;
    - au BOT, toute durée m:ss sans millièmes (souvent un chapitre)."""
    texte = description or ""
    texte = _RE_LIGNE_CHAPITRE.sub(lambda m: " " * len(m.group(0)), texte)
    valeurs = [_secondes(m.group(0)) for m in _RE_HORODATAGE.finditer(texte)]
    croissants = any(b > a for a, b in zip(valeurs, valeurs[1:]))
    if mode == "bot" or croissants:
        texte = _RE_HORODATAGE.sub(lambda m: " " * len(m.group(0)), texte)
    return texte


def chapitres(description):
    """06/12 (Alexis) : chapitres d'une description YouTube (« 0:12 Dark Run », un par ligne), comme YouTube les lit :
    au moins 2 lignes commençant par un horodatage, strictement croissants, le premier à 0:00. Retourne [[secondes, libellé]]
    ou [] (pas de chapitres). Sert à chercher l'écran Results juste avant chaque changement de chapitre (pc_lecture)."""
    res = []
    for ligne in (description or "").splitlines():
        m = re.match(rf"^[ \t\W_]{{0,6}}({_HORODATAGE})[ \t\-–—:|.)\]]*(.*)$", ligne)
        if m:
            res.append([_secondes(m.group(1)), m.group(2).strip()[:80]])
    if len(res) < 2 or res[0][0] != 0 or any(b[0] <= a[0] for a, b in zip(res, res[1:])):
        return []
    return res


def _mot_present(mot, texte):
    if mot.isascii():
        return re.search(rf"(?<![a-z0-9]){re.escape(mot)}(?![a-z0-9])", texte) is not None
    return mot in texte


def est_hypothese(texte, debut, fin, config):
    """v3 : nombre précédé (écart <= 3 signes) ou suivi (mots CJK) d'un mot de config.hypothese_mots."""
    bas = texte.lower()
    avant = re.split(r"[\n!?|]|\.\s", bas[max(0, debut - 24):debut])[-1].rstrip(" \t(:：-–—[")
    apres = bas[fin:fin + 8].lstrip(" ")
    for mot in (config or {}).get("hypothese_mots", []):
        mot = mot.lower()
        if avant.endswith(mot) and (not mot.isascii() or not avant[:-len(mot)][-1:].isalnum()):
            return True
        if not mot.isascii() and apres.startswith(mot):
            return True
    return False


def semaine_passee(texte, config):
    """v3 : le texte parle de la semaine (ou saison) précédente -> note « semaine précédente ? »."""
    bas = (texte or "").lower()
    return any(_mot_present(m.lower(), bas) for m in (config or {}).get("semaine_passee_mots", []))


RC_LIBELLES = ("rc", "rage count")  # + config.rage_count_mots (coréen, japonais : [À CONFIRMER])


def rage_counts(texte, libelles=RC_LIBELLES):
    """v5 : Rage Count du GB. Un entier de 1 à 3 chiffres collé à un libellé (RC, Rage Count…),
    avant ou après : `165 RC`, `332RC`, `RC 167`, `Rage Count: 165`. `pos` = début de la lecture."""
    labels = "|".join(sorted((re.escape(l) for l in libelles), key=len, reverse=True)).replace(r"\ ", r"\s*")
    nombre = r"(?P<n>\d{1,3})(?![\d]|[.,]\d)"
    apres = re.compile(rf"(?<![A-Za-z\d.,]){nombre}\s*(?:{labels})(?![A-Za-z])", re.IGNORECASE)
    avant = re.compile(rf"(?<![A-Za-z])(?:{labels})\s*[:：=]?\s*{nombre}", re.IGNORECASE)
    res = []
    for rx in (apres, avant):
        est_avant = rx is avant
        for m in rx.finditer(texte or ""):
            if est_avant and re.search(r"(?<!guild)(?<!guild )boss[\s:\-]*$", (texte or "")[:m.start()], re.IGNORECASE):
                continue  # v22 : « Boss Rage … » = compteur du boss (HUD), jamais un RC ; « Guild Boss Rage: 159 » = le mode GB, lu
            res.append({"valeur": int(m.group("n")), "arrondi": False, "brut": m.group(0).strip(), "pos": m.start()})
    return res


def degats_gb(texte, config):
    """v8 §2.2 : dégâts du GB lus dans un texte (`64.2 T`, `17.28T`) : premier nombre dans
    `config.plausible_degats_gb` (hors hypothèses). Valeur arrondie : `damage_exact` reste faux."""
    lo, hi = (config or {}).get("plausible_degats_gb") or (None, None)
    if lo is None:
        return None
    for c in sorted(nombres(texte), key=lambda c: c["pos"]):
        if lo <= c["valeur"] <= hi and not est_hypothese(texte, c["pos"], c["pos"] + len(c["brut"]), config):
            return c["valeur"]
    return None


def plage(mode, config):
    """(min, max) plausible du mode, ou None si non géré."""
    p = (config.get("plausible") or {}).get(mode)
    return tuple(p) if p else None


def candidats(texte, mode, plage_mode, config=None):
    if mode == "gb":
        libelles = RC_LIBELLES + tuple((config or {}).get("rage_count_mots", []))
        trouves = rage_counts(texte, libelles)
    else:
        trouves = chronos(texte) if mode == "bot" else nombres(texte)
    lo, hi = plage_mode
    return [c for c in trouves if lo <= c["valeur"] <= hi]


def choisir(cands, mode):
    """v3 : (premier candidat du texte, autres). « Premier » = le plus tôt dans le texte (les valeurs
    en double sont fusionnées) ; la priorité entre sources (titre > description > sous-titres) est
    faite par l'appelant (tri1.lectures_texte)."""
    if not cands:
        return None, []
    vus, uniques = set(), []
    for c in sorted(cands, key=lambda c: c["pos"]):
        if c["valeur"] not in vus:
            vus.add(c["valeur"])
            uniques.append(c)
    return uniques[0], uniques[1:]


def extraire(texte, mode, config, source=None):
    """Premier score provisoire du texte pour le mode (v3).
    `source` = "description" : les chapitres sont ignorés ; « semaine passée » : titre seulement.
    Retourne NON_GERE (mode sans plage), None (rien) ou
    {"valeur", "arrondi", "brut", "autres": [bruts], "semaine_passee": bool}."""
    p = plage(mode, config)
    if p is None:
        return NON_GERE
    texte = texte or ""
    lu = masquer_chapitres(texte, mode) if source == "description" else texte
    cands = [c for c in candidats(lu, mode, p, config) if not est_hypothese(lu, c["pos"], c["pos"] + len(c["brut"]), config)]
    meilleur, autres = choisir(cands, mode)
    if meilleur is None:
        return None
    return {**meilleur, "autres": [a["brut"] for a in autres], "semaine_passee": source in (None, "titre") and semaine_passee(texte, config)}
