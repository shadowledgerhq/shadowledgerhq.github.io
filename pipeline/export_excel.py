"""Export Excel des classements d'une semaine (SPEC_ETAPE1 §5.6, v21), habillage « Shadow Ledger » (Solo Leveling: Arise :
nuit, violet de l'armée des ombres, bleu du mana, or du rang S). Mise en forme validée par Alexis le 14/11.
Lit `data/runs/<semaine>/<mode>.json`, `hotm-gate-<n>.json` (jamais `hotm-gate-inconnue`), `_meta.json` et
`data/rejected/<semaine>.json` ; écrit `exports/<semaine>/classements.xlsx` : page de garde, POC, BOT, GB, HOTM (un onglet
par porte avec données, sinon un onglet vide), Rejetées. Gratuit : `py -3 -m pip install openpyxl` (hors étape 1).

    python3 pipeline/export_excel.py [AAAA-MM-JJ] [--sortie DOSSIER]
"""
import argparse
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RACINE = Path(__file__).resolve().parents[1]
MODES = ("poc", "bot", "gb", "boi-sjw", "boi-hunter", "boi-inconnu", "hotm")
NOMS = {"boi-sjw": "BOI SJW · Battlefield Of Infinity", "boi-hunter": "BOI Hunter · Battlefield Of Infinity",
        "boi-inconnu": "BOI inconnu · mode non dit dans le titre",
        "poc": "POC · Power Of Calamity", "bot": "BOT · Battlefield Of Time", "gb": "GB · Guild Boss",
        "hotm": "HOTM · Hall Of The Monarchs"}
EQUIPE = {"poc": "Équipe ", "gb": "Groupe "}
ELEMENT_FR = {"light": "Lumière", "fire": "Feu", "water": "Eau", "wind": "Vent", "dark": "Ténèbres"}
SEMAINES_ESSAI = {"2026-11-12"}          # semaine d'essai : jamais gelée ni publiée (SPEC §6)
CREDIT = "Scores lus sur les vidéos YouTube des joueurs cités."
# Largeurs de colonnes (caractères)
L = {"Run 1": 16, "Run 2": 16, "Run 1 RC": 12, "Run 2 RC": 12, "Run 1 dégâts": 23, "Run 2 dégâts": 23, "Total RC": 12,
     "Total dégâts": 24, "Rang": 9, "Joueur": 20, "Score": 18, "Détail des runs": 46, "Dégâts": 20, "Statut": 15, "Publiée (Paris)": 19,
     "Détail dégâts": 22, "Run 1 score": 14, "Run 2 score": 14, "Vidéo": 14, "Notes": 70}
CIBLE = 250          # largeur visée (caractères) : Rang → Notes remplissent un écran 1920 px à 100 %
HAUTEUR = 26         # hauteur d'une ligne de données (points) ; plus haute seulement si « Détail des runs » passe à la ligne
# Palette (hex sans #)
NUIT, PANNEAU, PANNEAU2, ENTETE, TOP10 = "0B0E1A", "121830", "1D2548", "1E1B4B", "261C5C"
VIOLET, BLEU, OR, ARGENT, BRONZE, TEXTE, SOURD = "7C3AED", "38BDF8", "F5C542", "C0C8D8", "CD7F32", "E5E9F5", "7F88A8"
VERT, AMBRE, ROUGE = "34D399", "FBBF24", "F87171"
PODIUM = {1: ("🥇", OR), 2: ("🥈", ARGENT), 3: ("🥉", BRONZE)}


# --- mise en forme des valeurs ---------------------------------------------------------------------------------------

def entier(v):
    return f"{int(round(v)):,}".replace(",", " ")


def arrondi(v):
    for seuil, suffixe in ((1e12, "T"), (1e9, "B"), (1e6, "M")):
        if abs(v) >= seuil:
            return f"{v / seuil:.2f} {suffixe}".replace(".", ",")
    return entier(v)


def temps(s):
    """Secondes -> `mm:ss.mmm` comme l'écran BOT (19.926 -> 00:19.926)."""
    ms = int(round(s * 1000))
    return f"{ms // 60000:02d}:{ms % 60000 // 1000:02d}.{ms % 1000:03d}"


def valeur_run(v, unite):
    if unite == "seconds":
        return temps(v)
    if unite == "rage_count":
        return f"{v:.0f}"
    return entier(v)


def etiquette_run(d, mode):
    """v30 : élément de la run en français (`Lumière`, `Feu (titre)` si l'élément vient du titre seul) ; sinon `Groupe 1/2` (GB) ou
    `Équipe 1/2` (POC) ; sinon `?`."""
    el = ELEMENT_FR.get(d.get("element"))
    if el:
        return el + (" (titre)" if d.get("element_source") == "titre" else "")
    return f"{EQUIPE[mode]}{d['team']}" if d.get("team") in (1, 2) else "?"


def detail_runs(r):
    """POC et GB : toujours remplie, `Lumière : 167 · Feu (titre) : 165` ; sans élément `Groupe 1 : …` / `Équipe 1 : …` ; inconnu `? : …`.
    Vide ailleurs."""
    mode = r.get("mode")
    if mode == "boi":
        p = (r.get("score") or {}).get("points")
        return f"{entier(p)} points" if p else ""
    if mode not in EQUIPE:
        return ""
    sc = r.get("score") or {}
    valeurs, unite = sc.get("runs") or [], sc.get("unit")
    details = r.get("runs_detail") or []
    pieces = []
    for i, v in enumerate(valeurs):
        pieces.append(f"{etiquette_run(details[i] if len(details) == len(valeurs) else {}, mode)} : {valeur_run(v, unite)}")
    return " · ".join(pieces)


def degats_gb(r):
    """(valeur, exact) : somme des dégâts des runs ; entier complet si tous exacts, sinon arrondi (`≈ …`) ; None si inconnu."""
    details = r.get("runs_detail") or []
    dmg = [d.get("damage") for d in details]
    if not dmg or any(d is None for d in dmg):
        return None, False
    return sum(dmg), all(d.get("damage_exact") for d in details)


def degats_lus(r):
    """05/12 : somme entière si chaque run a ses dégâts exacts OU lus en entier à l'écran (non recoupés) ; sinon None."""
    details = r.get("runs_detail") or []
    if not details or any(d.get("damage") is None or not (d.get("damage_exact") or d.get("damage_lu")) for d in details):
        return None
    return sum(d["damage"] for d in details)


def entier_espaces(v):
    return f"{v:,}".replace(",", " ")


def notes_propres(texte):
    """Notes de la ligne sans `boss non contrôlé` (déjà sur la page de garde si besoin)."""
    return "; ".join(n for n in (texte or "").split("; ") if n.strip() and n.strip() != "boss non contrôlé")


def joueur(r):
    nom = r.get("player") or r.get("channel") or ""
    pseudo = r.get("player_ingame")
    return f"{nom} ({pseudo})" if r.get("mode") == "bot" and pseudo else nom


COLS_POC = ["Run 1", "Run 1 score", "Run 2", "Run 2 score"]      # 06/12 : POC, un seul élément par colonne de run
COUPLE_DEFAUT = ("dark", "fire")
AUTRES = ("Autre run", "Autre run 2")      # 22/12 : runs d'élément inconnu/hors couple de la semaine, visibles et signalées


def noms_gb(couple=COUPLE_DEFAUT):
    """Noms de colonnes de run GB : un par élément du couple (`Ténèbres`, `Lumière`…), puis `Autre run`, `Autre run 2`."""
    return [ELEMENT_FR.get(e, str(e)) for e in couple] + list(AUTRES)


def cols_gb(couple=COUPLE_DEFAUT, autres=0):
    noms = noms_gb(couple)[:2] + list(AUTRES[:autres])
    return [c for n in noms for c in (n, n + " RC", n + " dégâts")] + ["Total RC", "Total dégâts"]


COLS_GB = cols_gb(COUPLE_DEFAUT, 2)
TOUS_NOMS_GB = {c for e in ELEMENT_FR for c in cols_gb((e, e), 2)} | set(COLS_GB)


def couple_semaine(semaine, runs_gb=(), racine=RACINE):
    """Couple d'éléments GB de la semaine : `config.gb.faiblesses_boss[semaine].elements` ; sans config, `dark` + l'élément le plus lu dans les
    runs de la semaine (sinon `light`) ; pas d'invention d'un couple fixe pour les autres semaines."""
    cfg = _json(Path(racine) / "pipeline" / "config" / "etape1.json", {})
    el = ((((cfg.get("gb") or {}).get("faiblesses_boss") or {}).get(semaine) or {}).get("elements"))
    if isinstance(el, list) and len(el) == 2:
        return tuple(el)
    vus = {}
    for r in runs_gb:
        for d in r.get("runs_detail") or []:
            e = d.get("element")
            if e in ELEMENT_FR and e != "dark":
                vus[e] = vus.get(e, 0) + 1
    return ("dark", max(vus, key=vus.get) if vus else "light")


def placement_gb(r, couple=COUPLE_DEFAUT):
    """22/12 : une colonne par élément du couple de la semaine. {0: idx|None, 1: idx|None, 2: idx|None, 3: idx|None} : 0/1 = les deux éléments du couple,
    2/3 = `Autre run` / `Autre run 2` (élément inconnu, hors couple ou doublon : jamais cachées). Au-delà, ignorées."""
    rcs = (r.get("score") or {}).get("runs") or []
    det = r.get("runs_detail") or []
    det = det if len(det) == len(rcs) else [{}] * len(rcs)
    slots, reste = {0: None, 1: None, 2: None, 3: None}, []
    for i, x in enumerate(det):
        k = couple.index(x.get("element")) if x.get("element") in couple else None
        if k is not None and slots[k] is None:
            slots[k] = i
        else:
            reste.append(i)
    for i, k in zip(reste, (2, 3)):
        slots[k] = i
    return slots


def fiabilite_degats(r, couple=COUPLE_DEFAUT):
    """Texte court de fiabilité des dégâts GB (colonne « Détail dégâts »), séparé des valeurs numériques :
    `R1 lu (1) · R2 exact` (lu (n) = lu à l'écran sur n images, non recoupé ; — = inconnu). Ne change aucune donnée."""
    rcs = (r.get("score") or {}).get("runs") or []
    det = r.get("runs_detail") or []
    if len(det) != len(rcs):
        return ""
    out = []
    pl = placement_gb(r, couple)
    noms = noms_gb(couple)
    for i in range(4):
        if pl[i] is None:
            continue
        x = det[pl[i]]
        if x.get("damage") is None:
            t = "—"
        elif x.get("damage_exact"):
            t = "exact"
        elif x.get("damage_lu"):
            n = x.get("damage_images")
            t = "lu" + (f" ({n})" if n else "")          # lu à l'écran, non recoupé
        else:
            t = "≈ arrondi"
        out.append(f"{noms[i]} {t}")
    return " · ".join(out)


def degats_num(r, couple=COUPLE_DEFAUT):
    """Valeurs numériques GB pour Excel : {colonne: (nombre|None, approx)} ; approx=True -> affiché `≈ 1 234` (arrondi titre/HUD)."""
    rcs = (r.get("score") or {}).get("runs") or []
    det = r.get("runs_detail") or []
    out = {}
    pl = placement_gb(r, couple)
    noms = noms_gb(couple)
    for i in range(4):
        x = det[pl[i]] if pl[i] is not None and len(det) == len(rcs) else {}
        dm = x.get("damage") if pl[i] is not None else None
        out[f"{noms[i]} dégâts"] = (None if dm is None else int(round(dm)), dm is not None and not (x.get("damage_exact") or x.get("damage_lu")))
    v, exact = degats_gb(r)
    lus = degats_lus(r)
    if exact:
        out["Total dégâts"] = (int(v), False)
    elif lus is not None:
        out["Total dégâts"] = (int(lus), False)
    else:
        out["Total dégâts"] = (None if v is None else int(round(v)), v is not None)
    return out


def degats_txt(v, exact, lu=False, images=None):
    """Dégâts exacts : entier complet ; lus en entier à l'écran mais non recoupés : `97 203 285 808 788 (lu, 1 image)` ; sinon
    `≈ 15,31 T (arrondi)` (titre, HUD) ; inconnu `—`."""
    if v is None:
        return "—"
    if exact:
        return v
    if lu:
        return f"{entier_espaces(v)} (lu" + (f", {images} image{'s' if images and images > 1 else ''}" if images else "") + ", non recoupé)"
    return f"≈ {arrondi(v)} (arrondi)"


def colonnes_mode(mode, nb_videos, avec_detail=True, couple=COUPLE_DEFAUT, autres=0):
    cols = ["Rang", "Joueur"] + (cols_gb(couple, autres) if mode == "gb" else ["Score"] + (COLS_POC if avec_detail and mode == "poc" else ["Détail des runs"] if avec_detail else [])) + ["Statut"] + (["Détail dégâts"] if mode == "gb" else []) + ["Publiée (Paris)"]
    cols += ["Vidéo"] + [f"Vidéo {i}" for i in range(2, nb_videos + 1)] + ["Notes"]
    return cols


def ligne(r, mode, nb_videos, gele=False, couple=COUPLE_DEFAUT):
    """Dictionnaire colonne -> valeur d'une ligne de classement."""
    sc = r.get("score") or {}
    total = sc.get("total")
    sur = r.get("confidence") == "sur"
    statut = "Sûr" if sur else ("Non vérifié" if gele else "À vérifier")
    d = {"Rang": r.get("rank"), "Joueur": joueur(r), "Score": total, "Détail des runs": detail_runs(r),
         "Statut": statut, "Publiée (Paris)": (r.get("published_at") or "")[:16].replace("T", " "),
         "Notes": notes_propres(r.get("notes")), "_unite": sc.get("unit"), "_sur": sur}
    if mode == "gb":
        v, exact = degats_gb(r)
        lus = degats_lus(r)
        d["Total dégâts"] = degats_txt(v, exact) if exact or lus is None else f"{entier_espaces(lus)} (lu, non recoupé)"
        d["_degats_exact"] = exact
        d["_num"] = degats_num(r, couple)
        d["Détail dégâts"] = fiabilite_degats(r, couple)
        d["Total RC"] = total
        rcs = sc.get("runs") or []
        det = r.get("runs_detail") or []
        pl = placement_gb(r, couple)
        noms = noms_gb(couple)
        for i in range(4):
            j = pl[i]
            n = noms[i]
            x = det[j] if j is not None and len(det) == len(rcs) else {}
            d[n] = etiquette_run(x, "gb") if j is not None else None
            d[f"{n} RC"] = rcs[j] if j is not None else None
            dm = x.get("damage")
            d[f"{n} dégâts"] = degats_txt(dm, bool(x.get("damage_exact")), bool(x.get("damage_lu")), x.get("damage_images")) if j is not None else None
    if mode == "poc":
        rcs = sc.get("runs") or []
        det = r.get("runs_detail") or []
        for i in (1, 2):
            x = det[i - 1] if len(det) >= i and len(det) == len(rcs) else {}
            d[f"Run {i}"] = etiquette_run(x, "poc") if i <= len(rcs) else None
            d[f"Run {i} score"] = valeur_run(rcs[i - 1], sc.get("unit")) if i <= len(rcs) else None
    ids = list(r.get("video_ids") or ([r["video_id"]] if r.get("video_id") else []))
    for i in range(nb_videos):
        d["Vidéo" if i == 0 else f"Vidéo {i + 1}"] = f"https://www.youtube.com/watch?v={ids[i]}" if i < len(ids) else None
    return d


def _valeur(r):
    """Clé de tri d'une ligne. BOT « rang prudent » (chrono incomplet : `19.5s`) : borne haute de l'intervalle (19.599), comme `classement.ordonner`."""
    sc = r.get("score") or {}
    total = sc.get("total")
    if total is not None and sc.get("unit") == "rounds":
        return -(total * 10_000_000 + (sc.get("points") or 0))
    if total is not None and sc.get("unit") == "seconds":
        notes = r.get("notes") or ""
        if "chrono incomplet : rang prudent" in notes:
            try:
                import chrono_bot
                prin = [x for x in chrono_bot.lectures_de_la_run({"notes": notes.split("; "), "score": total, "score_source": None}) if x.get("principale")]
                if prin:
                    return prin[0]["hi"]
            except Exception:
                pass
        return total
    return float("inf") if total is None else -total


def ordre(runs, couvert=True):
    """Top 10 couvert : classés par rang ; puis les autres triés par score (BOT : temps croissant, autres : score décroissant).
    v36, Top 10 NON couvert : lignes sûres ET provisoires dans l'ordre de tri commun (la valeur), le rang officiel n'y décide pas."""
    if not couvert:
        return sorted(runs, key=lambda r: (_valeur(r), r.get("rank") is None, r.get("rank") or 0, str(r.get("player") or "")))
    return sorted(runs, key=lambda r: (r.get("rank") is None, r.get("rank") or 0, _valeur(r), str(r.get("player") or "")))


def lignes_mode(runs, mode=None, gele=False, couvert=True, couple=COUPLE_DEFAUT):
    """Liste de lignes (dictionnaires) dans l'ordre d'affichage (sans la ligne de séparation « À vérifier »). v36 : Top 10 non couvert -> ordre commun,
    et le rang officiel n'est affiché que s'aucune ligne provisoire (non sûre) ne le précède : « 1er » jamais devant un meilleur provisoire."""
    mode = mode or (runs[0].get("mode") if runs else "poc")
    nb = max([len(r.get("video_ids") or [1]) for r in runs] + [1])
    ordonnees = ordre(runs, False)       # 05/12 (Alexis) : un seul classement trié par score, « sûr » et « à vérifier » mélangés, statut en colonne
    lignes = [ligne(r, mode, nb, gele, couple) for r in ordonnees]
    for i, d in enumerate(lignes, 1):
        d["Rang"] = i
        d["_commun"] = True
    return lignes


def top10_couvert(semaine, racine=RACINE):
    """« Top 10 couvert » (ordre_pc) : plus aucune vidéo candidate au top 10 en attente du PC. Inconnu (erreur de lecture) : False (on montre
    aussi les provisoires)."""
    try:
        import ordre_pc
        from donnees import Donnees
        d = Donnees(racine)
        return ordre_pc.candidates_restantes(d, semaine, d.processed()) == 0
    except Exception:
        return False


# --- lecture des données ---------------------------------------------------------------------------------------------

def _json(f, defaut):
    return json.loads(Path(f).read_text(encoding="utf-8")) if Path(f).exists() else defaut


def _hotm_actif():
    try:
        from donnees import charger_config
        return "hotm" in (charger_config().get("modes_actifs") or ["hotm"])
    except Exception:
        return True


def charger(semaine, racine=RACINE):
    """{onglet: runs}. HOTM : un onglet par porte (`hotm-gate-<n>.json`, jamais `inconnue`) ; onglet `hotm` vide sans donnée."""
    dossier = Path(racine) / "data" / "runs" / semaine
    out = {}
    for mode in MODES:
        if mode == "hotm":
            portes = sorted(p for p in dossier.glob("hotm-gate-*.json") if "inconnue" not in p.stem and _json(p, []))
            for p in portes:
                out[p.stem.replace("-", " ")] = _json(p, [])
            if not portes and _hotm_actif():          # 28/11 : HOTM arrêté, pas d'onglet vide
                out["hotm"] = []
        else:
            runs = _json(dossier / f"{mode}.json", [])
            if runs or not mode.startswith("boi"):
                out[mode] = runs
    return out


def _nom_onglet(cle):
    if cle in NOMS:
        return NOMS[cle]
    return f"HOTM · Porte {cle.rsplit(' ', 1)[-1]}" if cle.startswith("hotm gate") else cle.upper()


def _titre_feuille(cle):
    titre = _nom_onglet(cle).split(" · ")[0] + (" " + cle.rsplit(" ", 1)[-1] if cle.startswith("hotm gate") else "")
    return re.sub(r"[\\/*?:\[\]]", "", titre).strip()[:31]      # Excel : caractères interdits, 31 au plus (plantage « BOI ? », 02/01)


def _semaine_txt(semaine):
    d = date.fromisoformat(semaine)
    return f"Semaine du jeudi {d:%d/%m/%Y} 01h au jeudi {d + timedelta(days=7):%d/%m/%Y} 01h (heure de Paris)"


def _etat_semaine(meta):
    if meta.get("frozen"):
        return f"Gelée le {str(meta.get('frozen_at') or '')[:10] or '?'}"
    return "Provisoire"


def _texte_bot(semaine, racine):
    try:
        import bot_saison
        from donnees import charger_config
        pos = bot_saison.position(semaine, charger_config())
    except Exception:
        return None
    if pos is None:
        return None
    return f"Saison S{pos[1]}-{pos[2]}" if pos[0] == "jeu" else "Semaine de calcul : pas de classement"


# --- classeur --------------------------------------------------------------------------------------------------------

def exporter(semaine, sortie=None, racine=RACINE):
    try:
        from openpyxl import Workbook
        from openpyxl.comments import Comment
        from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
        from openpyxl.utils import get_column_letter as lettre
        from openpyxl.worksheet.properties import PageSetupProperties
    except ImportError:
        sys.exit("openpyxl absent : py -3 -m pip install openpyxl")
    racine = Path(racine)
    if not (racine / "data" / "runs" / semaine).exists():
        sys.exit(f"Aucun classement pour la semaine {semaine}.")
    donnees = charger(semaine, racine)
    meta = _json(racine / "data" / "runs" / semaine / "_meta.json", {})
    gele = bool(meta.get("frozen"))
    couvert = top10_couvert(semaine, racine)      # v36
    rejetees = _json(racine / "data" / "rejected" / f"{semaine}.json", [])
    chaines = {c.get("channel_id"): c.get("name") or c.get("title") for c in _json(racine / "data" / "channels.json", []) if isinstance(c, dict)}
    fond = lambda c: PatternFill("solid", fgColor=c)
    police = lambda c=TEXTE, t=11, g=False, i=False: Font(name="Segoe UI", size=t, bold=g, italic=i, color=c)
    lien = Font(name="Segoe UI", size=11, bold=True, color="7DD3FC", underline="single")
    trait = Side(style="thin", color="2A3158")
    centre = Alignment(horizontal="center", vertical="center")
    wb = Workbook()
    accueil = wb.active
    accueil.title = "Shadow Ledger"

    def peindre(ws, lignes, colonnes):
        for rangee in ws.iter_rows(min_row=1, max_row=lignes, min_col=1, max_col=colonnes):
            for c in rangee:
                c.fill, c.font = fond(NUIT), police()
        ws.sheet_view.showGridLines = False

    def banniere(ws, colonnes, titre, sous, fusion=True, milieu=False):
        for r_ in (1, 2):
            if fusion:
                ws.merge_cells(start_row=r_, start_column=1, end_row=r_, end_column=colonnes)
        ws["A1"], ws["A2"] = "⚔  SHADOW LEDGER  ·  " + titre, sous
        ws["A1"].font, ws["A2"].font = police(BLEU, 20, True), police(SOURD, 11, i=True)
        al = centre if milieu else Alignment(horizontal="left", vertical="center", indent=2)
        ws["A1"].alignment = ws["A2"].alignment = al
        for c in range(1, colonnes + 1):
            ws.cell(3, c).fill = fond(VIOLET)
        ws.row_dimensions[1].height, ws.row_dimensions[2].height, ws.row_dimensions[3].height, ws.row_dimensions[4].height = 32, 20, 4, 6

    def fusionne_centre(ws, r_, c1, c2, texte, f):
        ws.merge_cells(start_row=r_, start_column=c1, end_row=r_, end_column=c2)
        ws.cell(r_, c1, texte).font = f
        ws.cell(r_, c1).alignment = centre

    def masquer_apres(ws, n):
        """Colonnes au-delà du tableau masquées : fond uni, pas de quadrillage ni de colonnes vides à droite."""
        cd = ws.column_dimensions[lettre(n + 1)]
        cd.min, cd.max, cd.hidden = n + 1, 16384, True

    # --- page de garde ----------------------------------------------------------------------------------------------
    peindre(accueil, 60, 26)
    banniere(accueil, 6, "Solo Leveling: Arise", _semaine_txt(semaine), milieu=True)       # page de garde : un seul axe (A:F symétrique, contenu B:E)
    for i, larg in enumerate([69, 44, 14, 14, 14, 69], 1):
        accueil.column_dimensions[lettre(i)].width = larg
    r_ = 5
    fusionne_centre(accueil, r_, 2, 5, "Classements hebdomadaires", police(OR, 14, True))
    r_ += 1
    fusionne_centre(accueil, r_, 2, 5, f"{_etat_semaine(meta)}  ·  généré le {date.today():%d/%m/%Y}", police(SOURD, 10, i=True))
    if semaine in SEMAINES_ESSAI:
        r_ += 1
        fusionne_centre(accueil, r_, 2, 5, "ESSAI — non publié", police("FFFFFF", 12, True))
        for c in range(2, 6):
            accueil.cell(r_, c).fill = fond("B91C1C")
        accueil.row_dimensions[r_].height = 22
    if not couvert:
        r_ += 1
        fusionne_centre(accueil, r_, 2, 5, "Top 10 non couvert : lignes sûres et à vérifier mélangées, triées par score", police(AMBRE, 10, True))
    texte_bot = _texte_bot(semaine, racine)
    if texte_bot:
        r_ += 1
        fusionne_centre(accueil, r_, 2, 5, f"BOT : {texte_bot}", police(BLEU, 11, True))
    r_ += 2
    for j, t in enumerate(["Mode", "Sûres", "À vérifier", "Total"], 2):
        c = accueil.cell(r_, j, t)
        c.font, c.fill, c.alignment = police(TEXTE, 11, True), fond(ENTETE), centre
    for cle, runs in donnees.items():
        r_ += 1
        sur = sum(1 for r in runs if r.get("confidence") == "sur")
        for j, v in enumerate([_nom_onglet(cle), sur, len(runs) - sur, len(runs)], 2):
            c = accueil.cell(r_, j, v)
            c.font = police(TEXTE if j == 2 else (VERT if j == 3 else AMBRE if j == 4 else SOURD), 11, j == 2)
            c.fill, c.alignment = fond(PANNEAU if r_ % 2 else PANNEAU2), centre
    r_ += 2
    fusionne_centre(accueil, r_, 2, 5, "Légende", police(OR, 12, True))
    for txt, couleur in (("✔ Sûr : valeurs contrôlées", VERT),
                         ("GB : élément, RC et dégâts exacts de chaque run", VERT),
                         ("(dégâts = somme contrôlée, ou Final Score identique sur ≥ 2 images)", VERT),
                         ("⚠ À vérifier : valeur provisoire ou non contrôlée (la ligne garde son rang)", AMBRE),
                         ("Détail dégâts GB : exact · lu (n) = lu sur n images · ≈ arrondi · — inconnu", SOURD),
                         ("🥇🥈🥉 Podium · fond violet et liseré : Top 10 du classement", OR)):
        r_ += 1
        fusionne_centre(accueil, r_, 2, 5, txt, police(couleur, 10))
    r_ += 2
    fusionne_centre(accueil, r_, 2, 5, CREDIT, police(SOURD, 10, i=True))

    masquer_apres(accueil, 6)
    accueil.print_area = f"A1:F{r_ + 2}"
    accueil.page_setup.orientation, accueil.page_setup.fitToWidth, accueil.page_setup.fitToHeight = "landscape", 1, 1
    accueil.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    # --- un onglet par mode (ou par porte HOTM) ---------------------------------------------------------------------
    for cle, runs in donnees.items():
        mode = "hotm" if cle.startswith("hotm") else "boi" if cle.startswith("boi") else cle
        ws = wb.create_sheet(_titre_feuille(cle))
        ws.sheet_properties.tabColor = {"poc": "EF4444", "bot": BLEU, "gb": OR, "hotm": VIOLET}.get(mode, VIOLET)
        nb = max([len(r.get("video_ids") or [1]) for r in runs] + [1])
        couple = couple_semaine(semaine, runs, racine) if mode == "gb" else COUPLE_DEFAUT
        lignes = lignes_mode(runs, mode, gele, couvert, couple)
        autres = sum(any(d.get(n) is not None for d in lignes) for n in AUTRES) if mode == "gb" else 0
        cols = colonnes_mode(mode, nb, avec_detail=any(d.get("Détail des runs") for d in lignes), couple=couple, autres=autres)      # colonne vide supprimée
        larg = [L.get(c, L["Vidéo"] if c.startswith("Vidéo") else 12 if c.endswith(" RC") else 23 if c.endswith(" dégâts") else 16 if c in TOUS_NOMS_GB else 20) for c in cols]
        larg = [max(w, len(c) + 4) for w, c in zip(larg, cols)]
        larg = [14 if c.startswith("Vidéo") else w for w, c in zip(larg, cols)]       # liens vidéo : colonnes de même largeur             # marge à droite des titres : le bouton de filtre ne les masque pas
        if "Joueur" in cols:
            larg[cols.index("Joueur")] = max(16, min(26, max([len(str(d.get("Joueur") or "")) for d in lignes] + [0]) + 4))
        i_notes = cols.index("Notes")
        larg[i_notes] = max(40, CIBLE - sum(larg[:i_notes]))                 # Notes remplit la largeur de l'écran
        marge = 2
        n = len(cols) + 2
        peindre(ws, len(lignes) + 40, 30)
        banniere(ws, n, _nom_onglet(cle), _semaine_txt(semaine) + ("   ·   ESSAI — non publié" if semaine in SEMAINES_ESSAI else ""), milieu=True)
        ws.column_dimensions["A"].width = ws.column_dimensions[lettre(n)].width = marge
        for i, w in enumerate(larg, 2):
            ws.column_dimensions[lettre(i)].width = w
        for j, t in enumerate(cols, 2):
            c = ws.cell(5, j, t if not t.startswith("Vidéo ") else t)
            c.font, c.fill = police(BLEU, 11, True), fond(ENTETE)
            c.alignment = Alignment(horizontal="left", vertical="center", indent=1) if t in ("Joueur", "Notes", "Détail dégâts", "Détail des runs") else centre
            c.border = Border(bottom=Side(style="medium", color=VIOLET))
        ws.row_dimensions[5].height = 30
        k = 6
        if not lignes:
            fusionne_centre(ws, 7, 2, n - 1, "Aucune run lue cette semaine",
                            police(SOURD, 12, i=True))
        separe = False
        classes = 0
        for d in lignes:
            if d["Rang"] is None and not separe and not d.get("_commun") and False:
                separe = True
                fusionne_centre(ws, k, 2, n - 1, "À vérifier — non classées (valeurs provisoires ou non contrôlées)", police(AMBRE, 12, True))
                for c in range(2, n):
                    ws.cell(k, c).fill, ws.cell(k, c).border = fond(ENTETE), Border(top=Side(style="thin", color=AMBRE))
                ws.row_dimensions[k].height = 24
                k += 1
            sur, rang = d["_sur"], d["Rang"]
            top10 = rang is not None and classes < 10
            classes += rang is not None
            for j, t in enumerate(cols, 2):
                c = ws.cell(k, j, d.get(t))
                if c.value is None and (t in TOUS_NOMS_GB or t in COLS_POC or t == "Score" or t.startswith("Vidéo")):
                    c.value = "—"                                          # vide uniforme (run 2 absente, valeur inconnue)
                if mode == "gb" and t in d.get("_num", {}):          # nombre réel (tri/filtre) ; la fiabilité est dans « Détail dégâts »
                    nb_, approx = d["_num"][t]
                    c.value = nb_ if nb_ is not None else "—"
                    if nb_ is not None:
                        c.number_format = '"≈ "#,##0' if approx else "#,##0"
                c.fill = fond(TOP10 if top10 else (PANNEAU if k % 2 == 0 else PANNEAU2))
                c.border = Border(bottom=trait, left=Side(style="thick", color=VIOLET) if (top10 and j == 2) else None)
                c.font = police(TEXTE if sur else "C3CAE0", 11, t in ("Rang", "Joueur", "Score", "Total RC") and sur)
                if t in noms_gb(couple) and str(d.get(t) or "").endswith("(titre)"):
                    c.font = police("E0B25A", 11, False, True)          # élément déduit du titre seul : ambre italique (≠ élément lu à l'écran)
                if mode == "gb" and t in AUTRES and c.value not in (None, "—"):
                    c.font = police(AMBRE, 11, True)              # run d'élément inconnu/hors couple : signalée en ambre
                c.alignment = Alignment(vertical="center", horizontal="center", wrap_text=t == "Détail des runs")
                lim = int(larg[i_notes] * 0.85)
                if t == "Notes" and c.value and len(str(c.value)) > lim:       # 06/12 : notes coupées proprement, texte complet en commentaire
                    c.comment = Comment(str(c.value), "Shadow Ledger", width=520, height=260)
                    c.value = str(c.value)[:lim - 2].rsplit(" ", 1)[0] + " …"
                if t in ("Notes", "Détail dégâts"):
                    c.alignment = Alignment(vertical="center", horizontal="left", indent=1)
                elif t == "Joueur":
                    c.alignment = Alignment(vertical="center", horizontal="left", indent=1)
                elif t.endswith("dégâts") or t == "Score":
                    c.alignment = Alignment(vertical="center", horizontal="right", indent=1)
                if t.startswith("Vidéo"):
                    if d.get(t):
                        c.hyperlink, c.value, c.font = d[t], "▶ Vidéo", lien
                elif t == "Statut":
                    c.value, c.font = (("✔ Sûr", police(VERT, 11, True)) if sur
                                       else (d[t], police(AMBRE, 11, True)) if d[t] == "À vérifier" else (d[t], police(ROUGE, 11, True)))
                    if sur is False:
                        c.value = "⚠ " + d[t]
                    c.fill = fond("0F3D2E" if sur else ("4A3508" if d[t] == "À vérifier" else "4A1515"))
                elif t == "Score" and isinstance(c.value, (int, float)):
                    u = d["_unite"]
                    if u == "seconds":
                        c.value, c.number_format = c.value / 86400, "mm:ss.000"          # temps Excel affiché mm:ss.mmm
                    else:
                        c.number_format = '0" RC"' if u == "rage_count" else "#,##0"
                elif t.endswith("dégâts") or t == "Total dégâts":
                    if isinstance(c.value, (int, float)):
                        c.number_format = "#,##0"
                elif (t == "Total RC" or (mode == "gb" and t.endswith(" RC"))) and isinstance(c.value, (int, float)):
                    c.number_format = '0" RC"'
            if rang in PODIUM and sur:
                medaille, couleur = PODIUM[rang]
                ws.cell(k, 2).value = f"{medaille} {rang}"
                for j in (2, 3, 4):
                    ws.cell(k, j).font = police(couleur, 12, True)
            elif rang is None:
                ws.cell(k, 2).value = "—"
            long = len(str(d.get("Détail des runs") or "")) / 44
            ws.row_dimensions[k].height = HAUTEUR if long <= 1 else HAUTEUR + 15 * int(long)
            k += 1
        masquer_apres(ws, n)
        ws.freeze_panes = "A6"                                    # en-tête figé seulement (pas de trait vertical de volet)
        ws.auto_filter.ref = f"B5:{lettre(n - 1)}{max(k - 1, 6)}"
        ws.print_title_rows = "5:5"
        ws.print_area = f"A1:{lettre(n)}{max(k, 8)}"
        ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
        ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)

    # --- onglet Rejetées (dernier) ----------------------------------------------------------------------------------
    ws = wb.create_sheet("Rejetées")
    ws.sheet_properties.tabColor = "6B7280"
    cols = ["Vidéo", "Chaîne", "Raison", "Détail"]
    larg = [70, 32, 26, CIBLE - 128]
    larg = [max(w, len(c) + 6) for w, c in zip(larg, cols)]
    marge = 2
    peindre(ws, len(rejetees) + 40, 30)
    banniere(ws, len(cols) + 2, "Vidéos rejetées", _semaine_txt(semaine), milieu=True)
    ws.column_dimensions["A"].width = ws.column_dimensions[lettre(len(cols) + 2)].width = marge
    for i, w in enumerate(larg, 2):
        ws.column_dimensions[lettre(i)].width = w
    for j, t in enumerate(cols, 2):
        c = ws.cell(5, j, t)
        c.font, c.fill = police(BLEU, 11, True), fond(ENTETE)
        c.alignment = centre if t == "Raison" else Alignment(horizontal="left", vertical="center", indent=1)
        c.border = Border(bottom=Side(style="medium", color=VIOLET))
    ws.row_dimensions[5].height = 30
    if not rejetees:
        fusionne_centre(ws, 7, 2, 5, "Aucune vidéo rejetée.", police(SOURD, 12, i=True))
    # noms de chaîne : channels.json puis `channel` des runs de la semaine ; sinon l'ID, en gris
    for f in (racine / "data" / "runs" / semaine).glob("*.json"):
        for r in _json(f, []):
            if isinstance(r, dict) and r.get("channel_id") and r.get("channel") and r["channel_id"] not in chaines:
                chaines[r["channel_id"]] = r["channel"]
    RAISONS = {"live": ("Live", "Direct (live) : pas un run"), "sans_mode": ("Sans mode", "Mode de jeu non reconnu dans le titre"),
               "hors_sujet_titre": ("Hors sujet : titre", ""), "actualites": ("Actualité", "Annonce ou actualité, pas un run")}
    for k, x in enumerate(rejetees, 6):
        nom = chaines.get(x.get("channel_id"))
        lib, defaut = RAISONS.get(x.get("reason"), (str(x.get("reason") or "?").replace("_", " ").capitalize(), ""))
        titre = str(x.get("title") or x.get("video_id") or "")
        vals = [titre if len(titre) <= 62 else titre[:60].rstrip() + " …", nom or x.get("channel_id"), lib, (("aucun mode ni score trouvé, vidéo non téléchargée" if str(x.get("detail") or "").startswith("aucun mode dans le titre") else x.get("detail")) or defaut)]
        for j, v in enumerate(vals, 2):
            c = ws.cell(k, j, v)
            c.fill, c.border = fond(PANNEAU if k % 2 == 0 else PANNEAU2), Border(bottom=trait)
            c.font = police(TEXTE, 11)
            c.alignment = Alignment(vertical="center", horizontal="center" if j == 4 else "left", indent=1)
        if not nom:
            ws.cell(k, 3).font = police(SOURD, 11, i=True)
        if x.get("video_id"):
            v = ws.cell(k, 2)
            v.hyperlink, v.font = f"https://www.youtube.com/watch?v={x['video_id']}", Font(name="Segoe UI", size=11, color="7DD3FC", underline="single")
        ws.row_dimensions[k].height = HAUTEUR
    masquer_apres(ws, len(cols) + 2)
    ws.print_area = f"A1:{lettre(len(cols) + 2)}{max(len(rejetees) + 6, 8)}"
    ws.page_setup.orientation, ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = "landscape", 1, 0
    ws.sheet_properties.pageSetUpPr = PageSetupProperties(fitToPage=True)
    ws.freeze_panes = "A6"
    dossier = Path(sortie) if sortie else racine / "exports" / semaine
    dossier.mkdir(parents=True, exist_ok=True)
    fichier = dossier / "classements.xlsx"
    wb.save(fichier)
    return fichier


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("semaine", nargs="?")
    ap.add_argument("--sortie")
    a = ap.parse_args()
    semaine = a.semaine or sorted(p.name for p in (RACINE / "data" / "runs").iterdir() if p.is_dir())[-1]
    print(exporter(semaine, a.sortie))
