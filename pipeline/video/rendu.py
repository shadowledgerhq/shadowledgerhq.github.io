"""Rendu d'une vidéo Shadow Ledger (schémas seulement, sans voix) à partir de video.json.

Usage : python3 pipeline/video/rendu.py <video.json> <racine_depot> <fr|en> <sortie.mp4> [--images dossier] [--vertical]
Gabarit : videos/GABARIT.md. Aucune image de tiers : tout est dessiné.
"""
import io, json, os, re, subprocess, sys, tempfile
from PIL import Image, ImageDraw, ImageFont

W, H, FPS = 1920, 1080, 30
VERT = False  # format vertical 1080 × 1920 (TikTok, Shorts, Reels) : zone sûre = rien dans les 20 % du bas ni le bord droit
BG = (11, 13, 23); PANEL = (22, 24, 40); LINE = (48, 50, 72)  # charte RESEAUX.md §1
TXT = (237, 235, 255); MUTED = (146, 146, 176); WARN = (248, 113, 113)
SJW = (124, 92, 255); HUN = (79, 209, 255); TAG = (245, 158, 11); OK = (74, 222, 128)
F_INTER = "/usr/share/fonts/opentype/inter/Inter-{}.otf"
F_CJK = "/usr/share/fonts/opentype/noto/NotoSansCJK-{}.ttc"
_cache = {}
_logo = {}
BAS_CONTENU_VERT = 1180  # vertical : bas de la bande de contenu (au-dessus du mot-clé avec 3 lignes de sous-titres)
_HAUT_BAS = 1500  # vertical : y du haut du bloc mot-clé + sous-titres (dernière image dessinée par base()) ; sert au zoom des plans


def logo_layers(svg, size):
    """Hexagone et « S » du logo, rendus séparément (fond transparent) avec rsvg-convert."""
    k = (svg, size)
    if k not in _logo:
        src = open(svg, encoding="utf-8").read()
        src = re.sub(r'<rect width="512" height="512"[^>]*/>', "", src)
        hexa = re.sub(r"<path[^>]*/>|<rect x=[^>]*/>", "", src)
        lettre = re.sub(r"<polygon[^>]*/>", "", src)
        out = []
        for part in (hexa, lettre):
            png = subprocess.run(["rsvg-convert", "-w", str(size), "-h", str(size)], input=part.encode(),
                                 capture_output=True, check=True).stdout
            out.append(Image.open(io.BytesIO(png)).convert("RGBA"))
        _logo[k] = out
    return _logo[k]



def font(size, weight="Regular", cjk=False):
    k = (size, weight, cjk)
    if k not in _cache:
        if cjk:
            _cache[k] = ImageFont.truetype(F_CJK.format("Bold" if weight in ("Bold", "SemiBold") else "Regular"), size, index=1)  # 1 = KR
        else:
            _cache[k] = ImageFont.truetype(F_INTER.format(weight), size)
    return _cache[k]


def has_cjk(s):
    return any(ord(c) > 0x2E80 for c in s)


def tf(s, size, weight="Regular"):
    """Police adaptée au texte (CJK si besoin)."""
    return font(size, weight, cjk=has_cjk(s))


def L(v, lang):
    return v.get(lang, v.get("fr", "")) if isinstance(v, dict) else v


def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split(" "):
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw:
            cur = t
        else:
            lines.append(cur); cur = w
    if cur:
        lines.append(cur)
    return lines


def ease(x):
    x = max(0.0, min(1.0, x))
    return 1 - (1 - x) ** 3


# ---------- éléments communs ----------
def base(video, scene, lang, t):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    # bandeau essai
    b = L(video["badge"], lang)
    f = font(22, "SemiBold")
    tw = d.textlength(b, font=f)
    bx = 60 if VERT else W - tw - 80
    by = 180 if VERT else 36              # vertical : zone sûre Réseaux, rien au-dessus de y = 130
    d.rounded_rectangle((bx, by, bx + tw + 40, by + 44), 10, outline=WARN, width=2)
    d.text((bx + 20, by + 9), b, font=f, fill=WARN)
    d.text((60, 140 if VERT else 44), "SHADOW LEDGER", font=font(24, "Bold"), fill=MUTED)
    if scene["type"] not in ("intro", "titre", "outro"):
        title = L(scene["title"], lang)
        if VERT:
            ft = tf(title, 52, "Bold")
            for i, ln in enumerate(wrap(d, title, ft, W - 200)):
                d.text((60, 260 + 64 * i), ln, font=ft, fill=TXT)
        else:
            d.text((60, 110), title, font=tf(title, 56, "Bold"), fill=TXT)
    # sources (vertical : sous le titre, hors de la zone du bas)
    if scene.get("sources") and VERT:
        s = ("Sources : " if lang == "fr" else "Sources: ") + " · ".join(scene["sources"])
        for i, ln in enumerate(wrap(d, s, font(18), W - 200)[:2]):
            d.text((60, 420 + 24 * i), ln, font=font(18), fill=MUTED)
    elif scene.get("sources"):
        s = ("Sources : " if lang == "fr" else "Sources: ") + " · ".join(scene["sources"])
        while d.textlength(s, font=font(18)) > W - 120 and len(s) > 10:        # une seule ligne, jamais hors de l'image
            s = s[:-2].rstrip(" ·") + "…"
        d.text((60, H - 205), s, font=font(18), fill=MUTED)
    _sous_titres(scene, lang, t, d)
    return im, d


def _sous_titres(scene, lang, t, d):
    global _HAUT_BAS
    # narration (sous-titres, en attendant la voix)
    cur = None
    for seg in scene.get("narration", []):
        if t >= seg["t"]:
            cur = seg
    if cur:
        txt = L(cur, lang)
        f = tf(txt, 36, "Regular")
        maxw = W - 260 if VERT else W - 240
        lines = wrap(d, txt, f, maxw)
        bas = int(H * 0.8) - 30 if VERT else H - 12
        y0 = bas - 48 * len(lines)
        d.rectangle((0, y0 - 24, W, bas + 18 if VERT else H), fill=(6, 8, 12))
        cx = (W - 100) / 2 if VERT else W / 2
        for i, ln in enumerate(lines):
            lw = d.textlength(ln, font=f)
            d.text((cx - lw / 2, y0 + 48 * i), ln, font=f, fill=TXT)
        if VERT:
            _HAUT_BAS = y0 - 24
            if cur.get("kw"):          # gabarit v4 : mot-clé ≈ 96 px, gras, centré, juste au-dessus des sous-titres
                _HAUT_BAS = _mot_cle(d, L(cur["kw"], lang), y0 - 24 - 16)
    elif VERT:
        _HAUT_BAS = int(H * 0.8) - 30


def _mot_cle(d, kw, bas):
    """Dessine le mot-clé (1 à 3 mots) centré, bas à y = bas ; réduit la police si la ligne dépasse la zone sûre (x de 70 à 910). Retourne le y du haut."""
    taille = 96
    while taille > 48 and d.textlength(kw, font=tf(kw, taille, "Bold")) > 840:
        taille -= 6
    f = tf(kw, taille, "Bold")
    w = d.textlength(kw, font=f)
    haut = bas - int(taille * 1.25)
    d.text(((W - 100 - w) / 2, haut), kw, font=f, fill=TXT)
    return haut


def tag_estime(d, x, y, lang):
    s = "ESTIMATION" if lang == "fr" else "ESTIMATE"
    f = font(18, "Bold"); w = d.textlength(s, font=f)
    d.rounded_rectangle((x, y, x + w + 20, y + 30), 6, fill=(60, 45, 10))
    d.text((x + 10, y + 4), s, font=f, fill=TAG)


# ---------- types de scènes ----------
def s_intro(video, sc, lang, t, ctx):
    """Intro 2 s : hexagone qui se trace (0-0,6 s), « S » (0,6-1,2 s), nom + bandeau du mode (1,2-2 s)."""
    im = Image.new("RGB", (W, H), BG)
    hexa, lettre = logo_layers(video["logo"], 420)
    cx, cy = W // 2 - 210, (560 if VERT else 170)
    a = ease(t / 0.6)
    mask = Image.new("L", hexa.size, 0)
    ImageDraw.Draw(mask).pieslice((-200, -200, 620, 620), -90, -90 + 360 * a, fill=255)
    hm = hexa.copy(); hm.putalpha(Image.composite(hexa.getchannel("A"), mask, mask))
    im.paste(hm, (cx, cy), hm)
    b = ease((t - 0.6) / 0.4)
    if b > 0:
        lm = lettre.copy(); lm.putalpha(lettre.getchannel("A").point(lambda v: int(v * b)))
        im.paste(lm, (cx, cy + int(20 * (1 - b))), lm)
    d = ImageDraw.Draw(im)
    c = ease((t - 1.2) / 0.4)
    if c > 0:
        col = lambda rgb: tuple(int(v * c + BG[i] * (1 - c)) for i, v in enumerate(rgb))
        f = font(84, "Bold"); s = "SHADOW LEDGER"; w = d.textlength(s, font=f)
        d.text(((W - w) / 2, cy + 470), s, font=f, fill=col(TXT))
        s = L(sc["subtitle"], lang); f = font(36, "SemiBold"); w = d.textlength(s, font=f)
        d.rounded_rectangle(((W - w) / 2 - 24, cy + 600, (W + w) / 2 + 24, cy + 660), 10, fill=col(SJW))
        d.text(((W - w) / 2, cy + 608), s, font=f, fill=col(TXT))
    return im


def s_titre(video, sc, lang, t, ctx):
    im, d = base(video, sc, lang, t)
    for txt, y, size, col in ((L(sc["title"], lang), 360, 80, TXT), (L(sc["subtitle"], lang), 470, 44, MUTED)):
        f = font(size, "SemiBold"); w = d.textlength(txt, font=f)
        d.text(((W - w) / 2, y), txt, font=f, fill=col)
    return im


def s_outro(video, sc, lang, t, ctx):
    """Outro 5 s (RESEAUX.md §4) : support de l'écran de fin YouTube."""
    im, d = base(video, sc, lang, t)
    hexa, lettre = logo_layers(video["logo"], 380)
    if VERT:  # 3 s, texte en haut (zone sûre), pas d'écran de fin YouTube
        for layer in (hexa, lettre):
            im.paste(layer, ((W - 380) // 2 - 50, 300), layer)
        y = 720
        textes = [("SHADOW LEDGER", 64, TXT, "Bold")]
        if sc.get("cta"):          # gabarit v4 : appel à l'action avant le site
            textes.append((L(sc["cta"], lang), 38, OK, "SemiBold"))
        textes += [(L(sc["subtitle"], lang), 34, TXT, "SemiBold"), (L(sc["credits"], lang), 26, MUTED, "Regular")]
        for txt, size, col, wt in textes:
            f = tf(txt, size, wt)
            for ln in wrap(d, txt, f, W - 260):
                d.text(((W - 100 - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=col)
                y += int(size * 1.35)
            y += 30
        return im
    for layer in (hexa, lettre):
        im.paste(layer, (170, 200), layer)
    d.text((170, 600), "SHADOW LEDGER", font=font(56, "Bold"), fill=TXT)
    for k in range(2):  # emplacements vides pour l'écran de fin (vidéo suivante, abonnement)
        x = 900 + 480 * k
        d.rounded_rectangle((x, 230, x + 420, 466), 16, outline=LINE, width=3)
    s = L(sc["subtitle"], lang); f = font(36, "SemiBold"); w = d.textlength(s, font=f)
    d.text(((W - w) / 2, 730), s, font=f, fill=TXT)
    c = L(sc["credits"], lang); f = tf(c, 26); w = d.textlength(c, font=f)
    d.text(((W - w) / 2, 800), c, font=f, fill=MUTED)
    return im


def s_liste(video, sc, lang, t, ctx):
    """Ouverture verticale (gabarit v4) : logo petit en haut (y ≥ 130), titre en gros, lignes numérotées révélées une par une (≈ 0,4 s). Ignorée en horizontal."""
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    hexa, lettre = logo_layers(video["logo"], 110)
    for layer in (hexa, lettre):
        im.paste(layer, (60, 150), layer)
    d.text((190, 180), "SHADOW LEDGER", font=font(32, "Bold"), fill=MUTED)
    ft = tf(L(sc["title"], lang), 60, "Bold")
    y = 360
    for ln in wrap(d, L(sc["title"], lang), ft, 920):
        d.text((60, y), ln, font=ft, fill=TXT)
        y += 76
    y += 40
    for i, it in enumerate(sc["items"]):
        a = ease((t - 0.2 - 0.4 * i) / 0.25)
        if a <= 0:
            continue
        xo = 60 * (1 - a)
        txt = L(it, lang)
        f = tf(txt, 44, "SemiBold")
        lines = wrap(d, txt, f, 700)
        h = 36 + 54 * len(lines)
        d.rounded_rectangle((60 + xo, y, 930 + xo, y + h), 16, fill=PANEL)
        d.ellipse((84 + xo, y + h / 2 - 30, 144 + xo, y + h / 2 + 30), fill=SJW)
        n = str(it.get("n", i + 1)); fn = font(36, "Bold")
        d.text((114 + xo - d.textlength(n, font=fn) / 2, y + h / 2 - 24), n, font=fn, fill=BG)
        for k, ln in enumerate(lines):
            d.text((170 + xo, y + 18 + 54 * k), ln, font=f, fill=TXT)
        y += h + 20
    # sous-titres et mot-clé de la ligne de narration (même zone que les autres scènes)
    _sous_titres(sc, lang, t, d)
    return im


def s_classement_vert(video, sc, lang, t, ctx):
    """Classement BOT en vertical (zone sûre x ≤ 940, y de 520 à 1380) : rang, joueur, chrono sur une ligne ; origine et badge sous le joueur."""
    im, d = base(video, sc, lang, t)
    y0, rh, x1 = 490, 120, 930          # 5 lignes + note finissent avant le mot-clé (y ≈ 1200)
    for i, r in enumerate(sc["rows"]):
        a = ease((t - 0.4 - 0.35 * i) / 0.5)
        if a <= 0:
            continue
        y = y0 + rh * i + 20 * (1 - a)
        d.rounded_rectangle((40, y, x1 + 10, y + rh - 14), 12, fill=PANEL)
        d.text((62, y + 10), str(i + 1), font=font(40, "Bold"), fill=TXT)
        d.text((130, y + 10), r["player"], font=tf(r["player"], 38, "Bold"), fill=TXT)
        tmps = r["time"] + " s"
        d.text((x1 - d.textlength(tmps, font=font(38, "Bold")), y + 10), tmps, font=font(38, "Bold"), fill=SJW)
        note = L(r["note"], lang)
        fn = tf(note, 24)
        d.text((130, y + 68), note, font=fn, fill=MUTED)
        _etat_badge(d, x1 - 175, y + 66, lang, 22)
    if t > 3:
        fn = tf(L(sc["footnote"], lang), 28, "SemiBold")
        for k, ln in enumerate(wrap(d, L(sc["footnote"], lang), fn, 860)[:3]):          # zone sûre : rien à droite de x = 940
            d.text((60, y0 + rh * len(sc["rows"]) + 6 + 36 * k), ln, font=fn, fill=OK)
    return im


def s_classement(video, sc, lang, t, ctx):
    if VERT:
        return s_classement_vert(video, sc, lang, t, ctx)
    im, d = base(video, sc, lang, t)
    x0, y0, rh = 160, 230, 92
    heads = ["#", "Joueur" if lang == "fr" else "Player", "Chrono" if lang == "fr" else "Time", "Origine" if lang == "fr" else "Source", ""]
    xs = [x0, x0 + 90, x0 + 640, x0 + 900, x0 + 1360]
    for x, h in zip(xs, heads):
        d.text((x, y0), h, font=font(26, "SemiBold"), fill=MUTED)
    for i, r in enumerate(sc["rows"]):
        a = ease((t - 0.4 - 0.35 * i) / 0.5)
        if a <= 0:
            continue
        y = y0 + 55 + rh * i + 20 * (1 - a)
        d.rounded_rectangle((x0 - 30, y - 12, W - 160, y + rh - 26), 12, fill=PANEL)
        d.text((xs[0], y), str(i + 1), font=font(40, "Bold"), fill=TXT)
        d.text((xs[1], y - 4), r["player"], font=tf(r["player"], 40, "Bold"), fill=TXT)
        d.text((xs[2], y), r["time"] + " s", font=font(40, "Bold"), fill=SJW)
        d.text((xs[3], y + 8), L(r["note"], lang), font=font(28), fill=MUTED)
        s = "à vérifier" if lang == "fr" else "to check"
        d.rounded_rectangle((xs[4], y + 2, xs[4] + 170, y + 46), 8, outline=WARN, width=2)
        d.text((xs[4] + 18, y + 8), s, font=font(26, "SemiBold"), fill=WARN)
    if t > 3:
        d.text((x0, y0 + 55 + rh * 5 + 10), L(sc["footnote"], lang), font=font(30, "SemiBold"), fill=OK)
    return im


def s_phases_vert(video, sc, lang, t, ctx):
    """Phases en vertical : axe 80-930 sur la largeur, une barre par run, joueur et note au-dessus."""
    im, d = base(video, sc, lang, t)
    x0, x1, vmax, top, rh = 80, 930, 20.0, 540, 230
    X = lambda v: x0 + (x1 - x0) * v / vmax
    cols = [(64, 54, 110), (98, 70, 170), (140, 110, 235)]
    yb = top + rh * len(sc["rows"])
    for k in range(0, 21, 4):
        d.line((X(k), top - 10, X(k), yb - 40), fill=LINE, width=1)
        d.text((min(X(k) - 10, 905), yb - 36), str(k), font=font(22), fill=MUTED)
    for i, r in enumerate(sc["rows"]):
        y = top + rh * i
        d.text((x0, y), r["player"], font=tf(r["player"], 36, "Bold"), fill=TXT)
        d.text((x0 + d.textlength(r["player"], font=tf(r["player"], 36, "Bold")) + 20, y + 12), L(r["note"], lang), font=tf(L(r["note"], lang), 22), fill=MUTED)
        prev = 0.0
        grow = ease((t - 0.5 - 0.6 * i) / 1.5) * vmax
        for p, end in enumerate(r["phases"]):
            e = min(end, grow)
            if e > prev:
                d.rectangle((X(prev), y + 60, X(e), y + 140), fill=cols[p])
                if e == end:
                    dur = f"{end - prev:.3f}".replace(".", "," if lang == "fr" else ".")
                    lab = f"{p + 1} · {dur} s"
                    if d.textlength(lab, font=font(24, "SemiBold")) + 12 < X(e) - X(prev):
                        d.text((X(prev) + 8, y + 86), lab, font=font(24, "SemiBold"), fill=TXT)
            prev = end
    if t > 5 and len(sc["rows"]) >= 2:
        a, b = sc["rows"][:2]
        g = (b["phases"][1] - b["phases"][0]) - (a["phases"][1] - a["phases"][0])
        txt = (f"Écart en phase 2 : {g:.3f} s".replace(".", ",") if lang == "fr" else f"Phase 2 gap: {g:.3f} s")
        d.text((x0, yb + 6), txt, font=font(32, "Bold"), fill=TAG)
    return im


def s_phases(video, sc, lang, t, ctx):
    if VERT:
        return s_phases_vert(video, sc, lang, t, ctx)
    im, d = base(video, sc, lang, t)
    x0, x1, vmax = 420, 1760, 20.0
    X = lambda v: x0 + (x1 - x0) * v / vmax
    cols = [(64, 54, 110), (98, 70, 170), (140, 110, 235)]
    for k in range(0, 21, 2):
        d.line((X(k), 260, X(k), 640), fill=LINE, width=1)
        d.text((X(k) - 10, 650), str(k), font=font(24), fill=MUTED)
    for i, r in enumerate(sc["rows"]):
        y = 300 + 170 * i
        d.text((80, y + 10), r["player"], font=tf(r["player"], 40, "Bold"), fill=TXT)
        d.text((80, y + 70), L(r["note"], lang), font=font(20), fill=MUTED)
        prev = 0.0
        grow = ease((t - 0.5 - 0.6 * i) / 1.5) * vmax
        for p, end in enumerate(r["phases"]):
            e = min(end, grow)
            if e > prev:
                d.rectangle((X(prev), y, X(e), y + 90), fill=cols[p])
                if e == end:
                    dur = f"{end - prev:.3f}".replace(".", "," if lang == "fr" else ".")
                    lab = ("Phase " if lang == "fr" else "Phase ") + f"{p + 1} · {dur} s"
                    d.text((X(prev) + 14, y + 28), lab, font=font(26, "SemiBold"), fill=TXT)
            prev = end
    if t > 5 and len(sc["rows"]) >= 2:
        a, b = sc["rows"]
        g = (b["phases"][1] - b["phases"][0]) - (a["phases"][1] - a["phases"][0])
        s = (f"Écart en phase 2 : {g:.3f} s".replace(".", ",") if lang == "fr" else f"Phase 2 gap: {g:.3f} s")
        d.text((X(a["phases"][0]), 700), s, font=font(34, "Bold"), fill=TAG)
    return im


def choisir_run(runs, run_index=None):
    """Entrée de `runs[]` du relevé de rotation : celle dont `run_index` (1, 2…) correspond (POC : équipe, GB : groupe), sinon la
    position `run_index` (1-based) ; sans `run_index` : la dernière (défaut, BOT)."""
    if run_index is None:
        return runs[-1]
    for r in runs:
        if r.get("run_index") == run_index:
            return r
    if 1 <= run_index <= len(runs):
        return runs[run_index - 1]
    raise SystemExit(f"run_index {run_index} absent du relevé ({len(runs)} run(s))")


def charger_events(root, row):
    """Événements d'une run avec t_game ; t_game manquant = interpolé sur t_run (estimé). `row["run_index"]` choisit la run (défaut : la dernière)."""
    data = json.load(open(os.path.join(root, row["file"]), encoding="utf-8"))
    ev = choisir_run(data["runs"], row.get("run_index"))["events"]
    known = [(e["t_run"], e["t_game"]) for e in ev if e.get("t_game") is not None]
    out = []
    for e in ev:
        tg, est = e.get("t_game"), False
        if tg is None and known:
            est = True
            before = [k for k in known if k[0] <= e["t_run"]]
            after = [k for k in known if k[0] >= e["t_run"]]
            if before and after and after[0][0] > before[-1][0]:
                (r0, g0), (r1, g1) = before[-1], after[0]
                tg = g0 + (g1 - g0) * (e["t_run"] - r0) / (r1 - r0)
            elif before:
                tg = before[-1][1] + (e["t_run"] - before[-1][0])
            else:
                tg = max(0.0, after[0][1] - (after[0][0] - e["t_run"]))
        if tg is None:
            continue
        kind = "sjw" if e["hunter"] == "sjw" else ("tag" if e["slot"] == "tag" else "hun")
        lab = {"sjw_skill_1": "S1", "sjw_skill_2": "S2", "sjw_ultimate": "ULT", "skill_1": "S1", "skill_2": "S2", "ultimate": "ULT", "core": "N", "tag": ""}.get(e["slot"], "")
        out.append({"tg": tg, "kind": kind, "lab": lab, "est": est})
    return out


def marker(d, x, y, kind, est, r=16):
    col = {"sjw": SJW, "hun": HUN, "tag": TAG}[kind]
    if kind == "sjw":
        pts = [(x, y - r), (x + r, y), (x, y + r), (x - r, y)]
    elif kind == "tag":
        pts = [(x, y - r), (x + r, y + r * 0.8), (x - r, y + r * 0.8)]
    else:
        pts = None
    if pts:
        d.polygon(pts, fill=None if est else col, outline=col, width=3)
    else:
        d.ellipse((x - r, y - r, x + r, y + r), fill=None if est else col, outline=col, width=3)


def s_timeline(video, sc, lang, t, ctx):
    im, d = base(video, sc, lang, t)
    vmax = float(sc["axis_max"])
    if VERT:
        x0, x1, top, rh = 80, 900, 560, 225          # zone sûre : cadres jusqu'à x = 940
    else:
        x0, x1, top, rh = 470, 1820, 250, 165
    X = lambda v: x0 + (x1 - x0) * v / vmax
    rows = sc["rows"]
    yb = top + rh * len(rows)
    for k in range(0, int(vmax) + 1, 2):
        d.line((X(k), top - 10, X(k), yb - 30), fill=LINE, width=1)
        d.text((X(k) - 10, yb - 20), f"{k}", font=font(22), fill=MUTED)
    for pm in sc.get("phase_marks", []):
        for yy in range(top - 10, yb - 30, 18):
            d.line((X(pm), yy, X(pm), yy + 9), fill=MUTED, width=2)
        s = (f"fin phase {sc['phase_marks'].index(pm) + 1}" if lang == "fr" else f"end of phase {sc['phase_marks'].index(pm) + 1}")
        d.text((min(X(pm) + 6, 935 - d.textlength(s, font=font(20))) if VERT else X(pm) + 6, top - 40), s, font=font(20), fill=MUTED)
    play = min(vmax, max(0.0, (t - 0.5) * vmax / (sc["duration"] - 1.5)))
    for i, r in enumerate(rows):
        y = top + rh * i
        d.rounded_rectangle((40, y, x1 + 40, y + rh - 30), 12, fill=PANEL)
        if VERT:
            d.text((70, y + 12), r["player"], font=tf(r["player"], 34, "Bold"), fill=TXT)
            d.text((70 + d.textlength(r["player"], font=tf(r["player"], 34, "Bold")) + 20, y + 24), L(r["sub"], lang), font=font(20), fill=MUTED)
            ym = y + 130
        else:
            d.text((70, y + 22), r["player"], font=tf(r["player"], 36, "Bold"), fill=TXT)
            d.text((70, y + 78), L(r["sub"], lang), font=font(20), fill=MUTED)
            ym = y + (rh - 30) / 2
        d.line((x0, ym, x1, ym), fill=LINE, width=2)
        evs = ctx["events"][i]
        for e in evs:
            if e["tg"] <= play:
                yy = ym + {"sjw": -34, "hun": 0, "tag": 34}[e["kind"]]
                marker(d, X(e["tg"]), yy, e["kind"], e["est"])
                if e["lab"]:
                    fl = font(20, "SemiBold")
                    lx_ = X(e["tg"]) + 20
                    if VERT and lx_ + d.textlength(e["lab"], font=fl) > 935:       # dernier libellé : à gauche du marqueur
                        lx_ = X(e["tg"]) - 20 - d.textlength(e["lab"], font=fl)
                    d.text((lx_, yy - 13), e["lab"], font=fl, fill=TXT)
    d.line((X(play), top - 10, X(play), yb - 30), fill=TXT, width=3)
    d.text((min(X(play) - 120, 830) if VERT else X(play) - 120, yb + 4), f"{play:5.2f} s", font=font(24, "Bold"), fill=TXT)
    # légende
    lg = L(sc["legend"], lang)
    lx, ly = 60, yb + (45 if VERT else 50)
    for kind, txt in zip(("sjw", "hun", "tag"), lg[:3]):
        marker(d, lx + 14, ly + 14, kind, False, r=12)
        d.text((lx + 36, ly), txt, font=font(24), fill=TXT)
        lx += 60 + d.textlength(txt, font=font(24))
    if VERT:
        lx, ly = 60, ly + 44
    marker(d, lx + 14, ly + 14, "hun", True, r=12)
    d.text((lx + 36, ly), lg[3], font=font(24), fill=TAG)
    return im


def s_points(video, sc, lang, t, ctx):
    im, d = base(video, sc, lang, t)
    pts = sc["points"]
    step = min(2.5, (sc["duration"] - 3) / len(pts))
    est = {int(s.split("[")[1].rstrip("]")) for s in sc.get("estimates", [])}
    y = 520 if VERT else 240
    for i, p in enumerate(pts):
        a = ease((t - 0.5 - step * i) / 0.5)
        if a <= 0:
            continue
        txt = L(p, lang)
        if VERT:          # zone sûre : texte replié sur 740 px (x de 150 à 890), jamais à droite de x = 940
            f = tf(txt, 28, "SemiBold")
            lines = wrap(d, txt, f, 740)
            h = 30 + 36 * len(lines) + (40 if i in est else 0)
            xo = 40 * (1 - a)
            d.rounded_rectangle((40 + xo, y, 930, y + h), 14, fill=PANEL)
            d.ellipse((58 + xo, y + 16, 106 + xo, y + 64), fill=SJW)
            n = str(i + 1); fn = font(28, "Bold")
            d.text((82 + xo - d.textlength(n, font=fn) / 2, y + 24), n, font=fn, fill=BG)
            for k, ln in enumerate(lines):
                d.text((130 + xo, y + 15 + 36 * k), ln, font=f, fill=TXT)
            if i in est:
                tag_estime(d, 130 + xo, y + h - 42, lang)
            y += h + 14
            continue
        f = tf(txt, 36, "SemiBold")
        lines = wrap(d, txt, f, 1480)
        h = 40 + 46 * len(lines)
        xo = 40 * (1 - a)
        d.rounded_rectangle((140 + xo, y, 1780, y + h), 14, fill=PANEL)
        d.ellipse((165 + xo, y + h / 2 - 28, 221 + xo, y + h / 2 + 28), fill=SJW)
        n = str(i + 1); fn = font(32, "Bold")
        d.text((193 + xo - d.textlength(n, font=fn) / 2, y + h / 2 - 20), n, font=fn, fill=BG)
        for k, ln in enumerate(lines):
            d.text((260 + xo, y + 20 + 46 * k), ln, font=f, fill=TXT)
        if i in est:
            tag_estime(d, 1600, y + h / 2 - 15, lang)
        y += h + 22
    return im


def s_build_vert(video, sc, lang, t, ctx):
    """Build en vertical : colonnes empilées l'une sous l'autre (x de 40 à 930), police réduite pour rester au-dessus de y = 1380."""
    im, d = base(video, sc, lang, t)
    d.text((60, 495), L(sc["subtitle"], lang), font=tf(L(sc["subtitle"], lang), 26, "SemiBold"), fill=OK)
    y = 545
    n = max(1, len(sc["columns"]))
    taille = 24 if n > 1 else 28
    for c, col in enumerate(sc["columns"]):
        a = ease((t - 0.4 - 0.8 * c) / 0.6)
        if a <= 0:
            continue
        items = []
        f = font(taille, "Regular")
        for it in col["items"]:
            txt = L(it, lang)
            items.append((wrap(d, txt, tf(txt, taille), 850), ("non lu" in txt) or ("not read" in txt)))
        h = 64 + sum(len(ls) * (taille + 8) + 10 for ls, _ in items)
        d.rounded_rectangle((40, y, 930, y + h), 16, fill=PANEL)
        d.text((62, y + 12), L(col["head"], lang), font=tf(L(col["head"], lang), 32, "Bold"), fill=SJW if c == 0 else HUN)
        yy = y + 64
        for ls, grey in items:
            for ln in ls:
                d.text((62, yy), ln, font=tf(ln, taille), fill=MUTED if grey else TXT)
                yy += taille + 8
            yy += 10
        y += h + 20
    return im


def s_build(video, sc, lang, t, ctx):
    if VERT:
        return s_build_vert(video, sc, lang, t, ctx)
    im, d = base(video, sc, lang, t)
    d.text((60, 185), L(sc["subtitle"], lang), font=font(30, "SemiBold"), fill=OK)
    cw = (W - 160) / len(sc["columns"])
    for c, col in enumerate(sc["columns"]):
        x = 60 + cw * c
        a = ease((t - 0.4 - 0.8 * c) / 0.6)
        if a <= 0:
            continue
        d.rounded_rectangle((x, 260, x + cw - 40, 800), 16, fill=PANEL)
        d.text((x + 30, 285), L(col["head"], lang), font=font(38, "Bold"), fill=SJW if c == 0 else HUN)
        y = 360
        for it in col["items"]:
            txt = L(it, lang)
            grey = ("non lu" in txt) or ("not read" in txt)
            f = font(30, "Regular")
            for ln in wrap(d, txt, f, cw - 110):
                d.text((x + 30, y), ln, font=f, fill=MUTED if grey else TXT)
                y += 40
            y += 20
    return im


# ---------- types génériques v2 : tableau, barres (GABARIT.md §4.1) ----------
COULEURS_SEG = {"sjw": SJW, "hun": HUN, "tag": TAG, "ok": OK, "muted": (84, 86, 118), "warn": WARN}
MILLIER = {"fr": "\u202f", "en": ","}


def _entier(v, lang):
    return f"{int(round(v)):,}".replace(",", MILLIER[lang])


def _dec(v, nd, lang):
    s = f"{v:.{nd}f}"
    return s.replace(".", ",") if lang == "fr" else s


def _abrege(v, lang):
    """Dégâts abrégés : 13,27 T (10^12), 4,5 B (10^9), 1,2 M ; en dessous, entier."""
    for seuil, lettre in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(v) >= seuil:
            return f"{_dec(v / seuil, 2, lang)} {lettre}"
    return _entier(v, lang)


def formater(v, fmt, lang, exact=True):
    """Valeur d'une cellule de `tableau` ou d'un segment de `barres` ; None -> « — »."""
    if v is None:
        return "—"
    if isinstance(v, dict):                       # cellule bilingue {"fr", "en"}
        return str(L(v, lang))
    if fmt == "sec" and not isinstance(v, str):
        return (_entier(v, lang) if float(v).is_integer() else _dec(v, 1, lang)) + " s"
    if fmt in ("texte", None) or isinstance(v, str):
        return str(v)
    if fmt in ("entier", "rank_score"):
        return _entier(v, lang)
    if fmt == "pct":
        return _dec(v, 2, lang) + (" %" if lang == "fr" else "%")
    if fmt == "chrono":
        return _dec(v, 3, lang) + " s"
    if fmt == "rc":
        return f"{_entier(v, lang)} RC"
    if fmt == "degats":
        return ("≈ " if exact is False else "") + _abrege(v, lang)
    return str(v)


def _etat_badge(d, x, y, lang, taille=26):
    s = "à vérifier" if lang == "fr" else "to check"
    f = font(taille, "SemiBold")
    w = d.textlength(s, font=f)
    d.rounded_rectangle((x, y, x + w + 36, y + taille + 18), 8, outline=WARN, width=2)
    d.text((x + 18, y + 8), s, font=f, fill=WARN)
    return w + 36


def s_tableau(video, sc, lang, t, ctx):
    """Tableau générique : colonnes `columns`, lignes `rows` (rang identique = ex aequo), badge « à vérifier » par ligne, colonne `accent` en avant."""
    im, d = base(video, sc, lang, t)
    cols, rows = sc["columns"], sc["rows"]
    x0, x1 = (60, W - 150) if VERT else (130, W - 130)
    y0, rh = (520, 135) if VERT else (230, 100)
    taille = 30 if VERT else 40
    reserve = 0 if VERT else 210               # place du badge (horizontal) ; vertical : sous la valeur du joueur
    xr = x0 + 70                                # colonne du rang
    poids = [(1.5 if VERT else 2.4) if c.get("fmt", "texte") == "texte" else 1.4 for c in cols]
    largeur = (x1 - reserve - xr) / sum(poids)
    xs, x = [], xr
    for p in poids:
        xs.append(x)
        x += p * largeur
    d.text((x0, y0), "#", font=font(26, "SemiBold"), fill=MUTED)
    for x, c in zip(xs, cols):
        d.text((x, y0), L(c["head"], lang), font=tf(L(c["head"], lang), 19 if VERT else 26, "SemiBold"), fill=MUTED)
    for i, r in enumerate(rows):
        a = ease((t - 0.4 - 0.35 * i) / 0.5)
        if a <= 0:
            continue
        y = y0 + 50 + rh * i + 20 * (1 - a)
        d.rounded_rectangle((x0 - 30, y - 10, x1 + (10 if VERT else 20), y + rh - 22), 12, fill=PANEL)
        d.text((x0, y + 4), str(r.get("rang", i + 1)), font=font(taille, "Bold"), fill=TXT)
        for x, c, p in zip(xs, cols, poids):
            txt = formater(r.get(c["key"]), c.get("fmt", "texte"), lang, r.get("exact", True))
            acc = bool(c.get("accent"))
            f = tf(txt, taille + (4 if acc else 0), "Bold" if acc or c.get("fmt", "texte") == "texte" else "SemiBold")
            while d.textlength(txt, font=f) > p * largeur - 20 and f.size > 20:       # jamais de débordement sur la colonne suivante
                f = tf(txt, f.size - 2, "Bold" if acc else "SemiBold")
            d.text((x, y + 4), txt, font=f, fill=SJW if acc else (MUTED if r.get(c["key"]) is None else TXT))
        note = L(r["note"], lang) if r.get("note") else ""
        if note:
            d.text((xs[0], y + taille + 18), note, font=tf(note, 22), fill=MUTED)
        if r.get("etat") == "a_verifier":
            if VERT:
                _etat_badge(d, xs[0], y + taille + (48 if note else 12), lang, 20)       # vertical : sur sa propre ligne, jamais sur la colonne suivante
            else:
                _etat_badge(d, x1 - reserve + 40, y + 8, lang)
    if rows and t > 3 and sc.get("footnote"):
        yf = y0 + 50 + rh * len(rows) + 6
        for k, ln in enumerate(wrap(d, L(sc["footnote"], lang), tf(L(sc["footnote"], lang), 28, "SemiBold"), x1 - x0)[:2]):
            d.text((x0, yf + 36 * k), ln, font=tf(ln, 28, "SemiBold"), fill=OK)
    return im


def _hachures(im, box, couleur):
    """Segment estimé : fond creux + hachures diagonales."""
    x0, y0, x1, y1 = (int(v) for v in box)
    if x1 <= x0:
        return
    zone = Image.new("RGB", (x1 - x0, y1 - y0), (30, 28, 24))
    dz = ImageDraw.Draw(zone)
    for k in range(-(y1 - y0), x1 - x0, 14):
        dz.line((k, y1 - y0, k + (y1 - y0), 0), fill=couleur, width=3)
    im.paste(zone, (x0, y0))


def s_barres(video, sc, lang, t, ctx):
    """Barres empilées : segments de gauche à droite sur 0..`axis_max`, valeur écrite dans le segment si la place suffit, `est` = hachuré +
    ESTIMATION ; croissance de gauche à droite, une ligne après l'autre. `unit` : `%`, `rc`, `degats` (abrégé T / B)."""
    im, d = base(video, sc, lang, t)
    rows, unit = sc["rows"], sc.get("unit")
    vmax = float(sc["axis_max"])
    fmt = {"%": "pct", "rc": "rc", "degats": "degats", "s": "sec"}.get(unit, "entier")
    n = max(1, len(rows))
    avec_est = any(sg.get("est") for r in rows for sg in r["segments"])
    if VERT:     # bande de contenu commune : sous les sources, au-dessus du mot-clé (BAS_CONTENU_VERT), légende comprise
        x0, x1, top = 60, W - 170, 520
        rh = min(230, (BAS_CONTENU_VERT - 50 - top) // n)
        hb = max(36, min(96, rh - 68 - (38 if avec_est else 0)))
    else:        # horizontal : tout au-dessus des sources (y = H - 205), légende comprise
        x0, x1, top = 430, 1590, 250
        rh = min(170, (H - 205 - 20 - 40 - top) // n)
        hb = max(40, min(100, rh - 16 - (38 if avec_est else 0)))
    X = lambda v: x0 + (x1 - x0) * v / vmax
    dy_barre = (56 if rh >= 170 else 50) if VERT else 0       # écart libellé -> barre
    for k in range(5):                                     # graduations
        xv = X(vmax * k / 4)
        d.line((xv, top - 10, xv, top + rh * (n - 1) + dy_barre + hb), fill=LINE, width=1)
    vus = {}
    for i, r in enumerate(rows):
        y = top + rh * i
        lab = L(r["label"], lang)
        if VERT:
            d.text((x0, y), lab, font=tf(lab, 34, "Bold"), fill=TXT)
            if r.get("sub"):
                d.text((x0 + d.textlength(lab, font=tf(lab, 34, "Bold")) + 20, y + 10), L(r["sub"], lang), font=font(22), fill=MUTED)
            yb = y + dy_barre
        else:
            fl = tf(lab, 36, "Bold")
            while d.textlength(lab, font=fl) > x0 - 70 - 24 and fl.size > 22:      # libellé long : jamais coupé par la barre
                fl = tf(lab, fl.size - 2, "Bold")
            d.text((70, y + 10), lab, font=fl, fill=TXT)
            if r.get("sub") and rh >= 110:
                d.text((70, y + 62), L(r["sub"], lang), font=tf(L(r["sub"], lang), 22), fill=MUTED)
            yb = y
        p = ease((t - 0.5 - 0.9 * i) / 1.2)
        if p <= 0:
            continue
        cum, limite = 0.0, X(0) + (X(sum(sg["value"] for sg in r["segments"])) - X(0)) * p
        est_vu = False
        for sg in r["segments"]:
            xa, xb = X(cum), min(X(cum + sg["value"]), limite)
            cum += sg["value"]
            if xb <= xa:
                continue
            col = COULEURS_SEG.get(sg.get("color", "muted"), COULEURS_SEG["muted"])
            if sg.get("est"):
                _hachures(im, (xa, yb, xb, yb + hb), col)
                d.rectangle((xa, yb, xb, yb + hb), outline=col, width=3)
                est_vu = True
            else:
                d.rectangle((xa, yb, xb, yb + hb), fill=col)
            d.line((xa, yb, xa, yb + hb), fill=BG, width=3)            # séparateur entre segments de même couleur
            vus.setdefault(L(sg["label"], lang), col)
            txt = formater(sg["value"], fmt, lang)
            f = font(26, "SemiBold")
            if xb == X(cum) and d.textlength(txt, font=f) + 16 < xb - xa:
                d.text(((xa + xb) / 2 - d.textlength(txt, font=f) / 2, yb + hb / 2 - 16), txt, font=f, fill=TXT if sg.get("est") or col in (SJW, COULEURS_SEG["muted"], WARN) else BG)
        if r.get("total") and p >= 1:
            tt = L(r["total"], lang)
            ft = tf(tt, 34, "Bold")
            if VERT:
                d.text((x1 - d.textlength(tt, font=ft), y + 4), tt, font=ft, fill=TXT)
            else:
                d.text((x1 + 24, yb + hb / 2 - 22), tt, font=ft, fill=TXT)
        if est_vu and p >= 1:
            tag_estime(d, x0, yb + hb + 8, lang)
    lx, ly = 60, top + rh * len(rows) + (0 if VERT else -10)           # légende des couleurs
    for nom, col in vus.items():
        w = d.textlength(nom, font=tf(nom, 24))
        if lx + w + 50 > (W - 150 if VERT else W - 60):
            lx, ly = 60, ly + 38
        d.rectangle((lx, ly + 4, lx + 22, ly + 26), fill=col)
        d.text((lx + 32, ly), nom, font=tf(nom, 24), fill=TXT)
        lx += 70 + w
    return im


# ---------- type `team` (gabarit v3, GABARIT.md §4.2) : meilleure équipe théorique ----------
CATEGORIES_NOMS = {"hunter": "hunters", "weapon": "weapons", "set": "artifact_sets", "core": "cores", "shadow": "shadows", "successor": "successors",
                   "remnant_power": "remnant_powers"}
ROLES_TEAM = {"sjw": {"fr": "SJW", "en": "SJW"}, "hunter": {"fr": "CHASSEUR", "en": "HUNTER"}, "shadow": {"fr": "OMBRE", "en": "SHADOW"},
              "successor": {"fr": "SUCCESSEUR", "en": "SUCCESSOR"}}
ROLE_CATEGORIE = {"hunter": "hunter", "shadow": "shadow", "successor": "successor"}


def charger_noms(root):
    """{fichier: {id: objet}} des catégories de `data/db/` utilisées par `team` (noms FR / EN) ; fichier absent -> {}."""
    noms = {}
    for f in CATEGORIES_NOMS.values():
        try:
            data = json.load(open(os.path.join(root, "data", "db", f + ".json"), encoding="utf-8"))
            noms[f] = {o["id"]: o for o in data if isinstance(o, dict) and "id" in o}
        except (OSError, ValueError):
            noms[f] = {}
    return noms


def nom_db(noms, categorie, ident, lang):
    """Nom affiché d'un id de la base ; id inconnu ou nom vide = l'id tel quel (GABARIT §4.2)."""
    if not ident:
        return ""
    cats = [categorie] + (["remnant_power"] if categorie == "successor" else [])   # case successeur du BOT = puissance rémanente
    for c in cats:
        n = ((noms or {}).get(CATEGORIES_NOMS[c]) or {}).get(ident, {}).get("name") or {}
        if n.get(lang) or n.get("en") or n.get("fr"):
            return n.get(lang) or n.get("en") or n.get("fr")       # nom propre : FR si EN manque (ex. Rockpasa)
    return str(ident)


def _cadre_pointille(d, box, couleur, largeur=3, tiret=14):
    x0, y0, x1, y1 = box
    for x in range(int(x0), int(x1), tiret * 2):
        d.line((x, y0, min(x + tiret, x1), y0), fill=couleur, width=largeur)
        d.line((x, y1, min(x + tiret, x1), y1), fill=couleur, width=largeur)
    for y in range(int(y0), int(y1), tiret * 2):
        d.line((x0, y, x0, min(y + tiret, y1)), fill=couleur, width=largeur)
        d.line((x1, y, x1, min(y + tiret, y1)), fill=couleur, width=largeur)


def _valeur_gain(v, unite, lang):
    if unite == "seconds":
        return _dec(v, 1, lang) + " s"
    if unite == "pct":
        return _dec(v, 1, lang) + (" %" if lang == "fr" else "%")
    if unite == "rc":
        return f"{_entier(v, lang)} RC"
    return str(v)


def s_team(video, sc, lang, t, ctx):
    """Colonnes de cases (rôle, chasseur, arme, set, noyau ; noms de `data/db/`), `observe` = bordure verte, `choix` = violet pointillé + THÉORIQUE,
    `why` sous le nom (2 lignes), ligne `rotation`, barres de `gain` (base observée / estimée hachurée, ESTIMATION ; rien si `gain` est null).
    Animation : une case par seconde, puis les barres."""
    im, d = base(video, sc, lang, t)
    noms = ctx.get("db") or {}
    cols = sc["columns"]
    n_cases = sum(len(c["slots"]) for c in cols)
    if VERT:
        x_a, x_b, y_a = 40, 930, 480
        y_fin = BAS_CONTENU_VERT - (170 if sc.get("gain") else 0)       # tout au-dessus du mot-clé (bande de contenu commune)
        par_ligne, larg_col = 1, x_b - x_a
    else:
        x_a, x_b, y_a, y_fin = 60, W - 60, 190, 680 if sc.get("gain") else 860
        larg_col = (x_b - x_a - 40 * (len(cols) - 1)) / len(cols)
        par_ligne = max(1, int(larg_col // 420))
    # hauteur d'une case : tout doit tenir entre y_a et y_fin
    lignes_tot = sum(-(-len(c["slots"]) // par_ligne) for c in cols) if VERT else max(-(-len(c["slots"]) // par_ligne) for c in cols)
    dispo = y_fin - y_a - 44 * (len(cols) if VERT else 1) - ((80 if VERT else 50) if sc.get("rotation") else 0)   # vertical : rotation sur 2 lignes
    h_case = max(70 if VERT else 84, min(150, int(dispo / max(1, lignes_tot)) - 10))
    avec_why = h_case >= 112
    k = 0
    y_col = y_a
    for c, col in enumerate(cols):
        x0c = x_a if VERT else x_a + c * (larg_col + 40)
        yc = y_col if VERT else y_a
        d.text((x0c, yc), L(col["head"], lang) + (f" · {col['element']}" if col.get("element") else ""), font=tf(L(col["head"], lang), 30, "Bold"), fill=SJW if c == 0 else HUN)
        yc += 44
        cw = (larg_col - 16 * (par_ligne - 1)) / par_ligne
        for i, sl in enumerate(col["slots"]):
            a = ease((t - 0.5 - 1.0 * k) / 0.5)
            k += 1
            if a <= 0:
                continue
            x = x0c + (i % par_ligne) * (cw + 16) + 30 * (1 - a)
            y = yc + (i // par_ligne) * (h_case + 10)
            choix = sl.get("etat") == "choix"
            coul = SJW if choix else OK
            d.rounded_rectangle((x, y, x + cw, y + h_case), 12, fill=PANEL)
            (_cadre_pointille(d, (x, y, x + cw, y + h_case), coul) if choix else d.rounded_rectangle((x, y, x + cw, y + h_case), 12, outline=coul, width=3))
            role = ROLES_TEAM.get(sl["role"], {"fr": sl["role"].upper(), "en": sl["role"].upper()})[lang if lang in ("fr", "en") else "fr"]
            d.text((x + 16, y + 10), role, font=font(16, "Bold"), fill=coul)
            if choix:
                lab = "THÉORIQUE" if lang == "fr" else "THEORETICAL"
                d.text((x + cw - 16 - d.textlength(lab, font=font(16, "Bold")), y + 10), lab, font=font(16, "Bold"), fill=SJW)
            nom = "SJW" if sl["role"] == "sjw" else nom_db(noms, ROLE_CATEGORIE.get(sl["role"], "hunter"), sl.get("id"), lang)
            fn = tf(nom, 28, "Bold")
            d.text((x + 16, y + 32), nom, font=fn, fill=TXT)
            items = " · ".join(x_ for x_ in (nom_db(noms, "weapon", sl.get("weapon"), lang), nom_db(noms, "set", sl.get("set"), lang), nom_db(noms, "core", sl.get("core"), lang)) if x_)
            if items and h_case >= 86:
                li = wrap(d, items, tf(items, 17), cw - 32)
                d.text((x + 16, y + 66), li[0] + ("…" if len(li) > 1 else ""), font=tf(items, 17), fill=MUTED)
            if avec_why and sl.get("why"):
                why = L(sl["why"], lang)
                fw = tf(why, 19)
                for j, ln in enumerate(wrap(d, why, fw, (830 if VERT else cw - 32))[:2]):
                    d.text((x + 16, y + 92 + 24 * j), ln, font=fw, fill=TXT)
        yc += (-(-len(col["slots"]) // par_ligne)) * (h_case + 10)
        y_col = yc + 10
    yb = (y_col if VERT else y_a + 44 + lignes_tot * (h_case + 10)) + 4
    if sc.get("rotation") and t >= 0.5 + 1.0 * n_cases * 0.5:
        rot = ("Rotation : " if lang == "fr" else "Rotation: ") + L(sc["rotation"], lang)
        fr_ = tf(rot, 24, "SemiBold")
        for j, ln in enumerate(wrap(d, rot, fr_, x_b - x_a)[:2]):
            d.text((x_a, yb + 30 * j), ln, font=fr_, fill=TXT)
        yb += 36 * min(2, len(wrap(d, rot, fr_, x_b - x_a)))
    g = sc.get("gain")
    if g and g.get("base") is not None:
        deb = 0.5 + 1.0 * n_cases
        top = yb + (8 if VERT else 24)
        vmax = max(g["base"], g.get("estime") or 0) * 1.12 or 1
        xl, xr = x_a + 190, x_b - (170 if not VERT else 40)
        for j, (cle, lab, est) in enumerate((("base", "base observée" if lang == "fr" else "observed base", False), ("estime", "estimée" if lang == "fr" else "estimated", True))):
            v = g.get(cle)
            if v is None:
                continue
            p = ease((t - deb - 0.8 * j) / 1.0)
            if p <= 0:
                continue
            y = top + 56 * j
            d.text((x_a, y + 8), lab, font=tf(lab, 22, "SemiBold"), fill=MUTED)
            xe = xl + (xr - xl) * (v / vmax) * p
            if est:
                _hachures(im, (xl, y, xe, y + 44), TAG)
                d.rectangle((xl, y, xe, y + 44), outline=TAG, width=3)
            else:
                d.rectangle((xl, y, xe, y + 44), fill=HUN)
            if p >= 1:
                d.text((xe + 14, y + 6), _valeur_gain(v, g.get("unit"), lang), font=font(26, "Bold"), fill=TAG if est else TXT)
        if g.get("estime") is not None and t >= deb + 1.8:
            tag_estime(d, x_a, top + 112, lang)
            if g.get("calcul"):
                calc = L(g["calcul"], lang)
                d.text((x_a + 160, top + 114), calc, font=tf(calc, 22), fill=MUTED)
    return im


SCENES = {"intro": s_intro, "titre": s_titre, "outro": s_outro, "classement": s_classement, "phases": s_phases,
          "timeline": s_timeline, "points": s_points, "build": s_build, "tableau": s_tableau, "barres": s_barres, "team": s_team, "liste": s_liste}
ANIM = {"intro": 2.1, "titre": 0.0, "classement": 3.5, "phases": 5.5, "points": None, "build": 2.0, "outro": 0.0, "timeline": None, "tableau": 3.5, "barres": 6.0, "team": None, "liste": 2.6}


PLAN_MAX, PLAN_MIN = 4.0, 2.0   # gabarit v4 : plans verticaux de 2 à 4 s
ZOOM = 0.94                       # plans impairs : léger dézoom (le contenu des cartes touche déjà x = 940, un agrandissement sortirait de la zone sûre)
BANDE_HAUT = 480                  # le zoom ne touche ni le titre ni les sous-titres / mot-clé


def decouper_plans(duree, candidats=()):
    """Instants de coupe d'une scène verticale : liste [0, c1, …, durée], plans de 2 à 4 s. Une scène ≤ 4 s reste d'un seul plan.
    Les candidats (marqueurs, fins de phase) sont préférés : on coupe au plus loin possible dans [début + 2, début + 4] ; à défaut, plans égaux."""
    coupes = [0.0]
    debut = 0.0
    while duree - debut > PLAN_MAX + 1e-9:
        lo, hi = debut + PLAN_MIN, min(debut + PLAN_MAX, duree - PLAN_MIN)
        ok = [c for c in candidats if lo - 1e-9 <= c <= hi + 1e-9]
        if ok:
            suivant = max(ok)
        else:
            n = -(-(duree - debut) // PLAN_MAX)       # plans restants (plafond)
            suivant = debut + (duree - debut) / n
        coupes.append(round(suivant, 3))
        debut = suivant
    coupes.append(float(duree))
    return coupes


def _candidats_coupes(sc, ctx):
    """Instants (s, dans la scène) d'un marqueur ou d'une fin de phase pour `timeline` ; vide pour les autres types."""
    if sc["type"] != "timeline":
        return []
    vmax = float(sc["axis_max"])
    k = (sc["duration"] - 1.5) / vmax
    tg = [e["tg"] for evs in ctx.get("events", []) for e in evs] + list(sc.get("phase_marks", []))
    return sorted({round(0.5 + v * k, 3) for v in tg if 0 <= v <= vmax})


def _y_focus(sc, t):
    """y du centre du zoom : ligne `focus` de la narration en cours (index dans la liste de la scène), sinon centre de la bande."""
    cur = None
    for seg in sc.get("narration", []):
        if t >= seg["t"]:
            cur = seg
    liste = next((sc[k] for k in ("rows", "points", "items", "columns") if isinstance(sc.get(k), list) and sc[k]), None)
    haut, bas = BANDE_HAUT + 40, min(1380, _HAUT_BAS - 40)
    if cur is not None and cur.get("focus") is not None and liste:
        i = max(0, min(len(liste) - 1, int(cur["focus"])))
        return haut + (bas - haut) * (i + 0.5) / len(liste)
    return (haut + bas) / 2


def zoom_plan(im, cy=None, z=ZOOM):
    """Coupe franche : réduit la bande de contenu (de BANDE_HAUT au bloc mot-clé / sous-titres, exclus) à z, centrée sur x = 490, ancrée en haut.
    Un dézoom reste dans la zone sûre (x ≤ 940) et libère le bas de la bande (jamais de chevauchement avec le mot-clé). `cy` est ignoré (compatibilité)."""
    bas = max(BANDE_HAUT + 200, int(_HAUT_BAS) - 8)
    bande = im.crop((0, BANDE_HAUT, W, bas))
    bw, bh = bande.size
    petit = bande.resize((int(bw * z), int(bh * z)), Image.LANCZOS)
    fond = Image.new("RGB", (bw, bh), BG)
    fond.paste(petit, (int(490 - bw * z / 2), 0))
    out = im.copy()
    out.paste(fond, (0, BANDE_HAUT))
    return out


def render(video_path, root, lang, out, images=None, vertical=False):
    global W, H, VERT
    video = json.load(open(video_path, encoding="utf-8"))
    if vertical:  # clip vertical : scènes choisies dans video.json["vertical"], outro raccourcie
        W, H, VERT = 1080, 1920, True
        v = video["vertical"]
        scenes = [dict(s) for s in video["scenes"] if s["id"] in v["scenes"]]
        for s in scenes:
            if s["type"] == "outro":
                s["duration"] = v.get("outro_duration", 3)
        video["scenes"] = scenes
    else:         # les scènes `vertical_only` (liste, gabarit v4) n'existent qu'en vertical
        video["scenes"] = [s for s in video["scenes"] if not s.get("vertical_only")]
    for base_dir in (root, os.getcwd()):
        cand = os.path.join(base_dir, video.get("logo", ""))
        if video.get("logo") and os.path.exists(cand):
            video["logo"] = cand
            break
    tmp = tempfile.mkdtemp()
    parts = []
    for n, sc in enumerate(video["scenes"]):
        ctx = {}
        if sc["type"] == "timeline":
            ctx["events"] = [charger_events(root, r) for r in sc["rows"]]
        if sc["type"] == "team":
            ctx["db"] = charger_noms(root)
        fn = SCENES[sc["type"]]
        dur = sc["duration"]
        nfr = int(round(dur * FPS))
        coupes = decouper_plans(dur, _candidats_coupes(sc, ctx)) if VERT else [0.0, float(dur)]
        if images:  # images de contrôle : moment le plus chargé ; vertical : une image par plan (plan k = fin du plan, zoom aux plans impairs)
            fr = fn(video, sc, lang, dur - 0.6, ctx)
            if len(coupes) > 2 and (len(coupes) - 2) % 2 == 1:
                fr = zoom_plan(fr, _y_focus(sc, dur - 0.6))
            fr.save(os.path.join(images, f"{n:02d}-{sc['id']}-{lang}.jpg"), quality=90)
            for k in range(len(coupes) - 2):
                tk = max(0.0, coupes[k + 1] - 0.1)
                fk = fn(video, sc, lang, tk, ctx)
                if k % 2 == 1:
                    fk = zoom_plan(fk, _y_focus(sc, tk))
                fk.save(os.path.join(images, f"{n:02d}-{sc['id']}-{lang}-plan{k + 1}.jpg"), quality=90)
            continue
        part = os.path.join(tmp, f"{n:02d}.mp4"); tpart = part + ".tmp.mp4"
        fade = f"fade=t=in:st=0:d=0.3,fade=t=out:st={dur - 0.3}:d=0.3"
        cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
               "-r", str(FPS), "-i", "-", "-vf", fade, "-c:v", "libx264", "-crf", "20", "-preset", "veryfast",
               "-pix_fmt", "yuv420p", "-r", str(FPS), tpart]
        p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
        last, last_key = None, None
        for k in range(nfr):
            t = k / FPS
            # le texte change à chaque segment de narration : clé = (image animée ?, segment)
            seg = sum(1 for s in sc.get("narration", []) if t >= s["t"])
            plan = sum(1 for c in coupes[1:-1] if t >= c)      # vertical : numéro du plan (coupe franche à chaque changement)
            limit = ANIM.get(sc["type"])
            key = None if (limit is None or t < limit) else ("fixe", seg, plan)
            if key is not None and key == last_key:
                buf = last
            else:
                fr = fn(video, sc, lang, t, ctx)
                if plan % 2 == 1:
                    fr = zoom_plan(fr, _y_focus(sc, t))
                buf = fr.tobytes()
            last, last_key = buf, key
            p.stdin.write(buf)
        p.stdin.close()
        if p.wait() != 0:
            raise SystemExit(f"échec ffmpeg scène {sc['id']}")
        os.replace(tpart, part)
        parts.append(part)
    if images:
        return
    lst = os.path.join(tmp, "liste.txt")
    open(lst, "w").write("".join(f"file '{x}'\n" for x in parts))
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    tout = out + ".tmp.mp4"
    # piste audio muette (YouTube accepte mieux une vidéo avec audio)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst,
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-shortest",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", tout], check=True)
    os.replace(tout, out)


if __name__ == "__main__":
    a = sys.argv[1:]
    img = a[a.index("--images") + 1] if "--images" in a else None
    if img:
        os.makedirs(img, exist_ok=True)
    render(a[0], a[1], a[2], a[3], img, vertical="--vertical" in a)
