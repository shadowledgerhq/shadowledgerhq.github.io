"""Résolution automatique d'un conflit git sur data/ entre le PC (tris 3-4) et le passage GitHub (demande de la discussion 1).

Règle : version DISTANTE pour les fichiers du passage GitHub (classements, `_videos.json`, `_meta.json`, `_rapport.md`,
sous-titres…), version du PC pour les fichiers des tris 3-4 (`PROPRES_PC`). Deux fichiers sont écrits par les deux côtés ;
ils sont fusionnés vidéo par vidéo : `processed.json` (distant + champs `pc` et statut final du PC) et `runs/<semaine>/_lectures.json`
(lectures distantes + lectures d'écran du PC, via `pc.fusionner_ecrans`). `rejected/<semaine>.json` : union des deux listes."""
import copy
import re

PROPRES_PC = (
    r"^data/runs/[^/]+/_rapport_pc\.md$",          # blocs du PC : jamais effacés
    r"^data/builds/",                               # builds (étape 2, PC)
    r"^data/icons/hunters_cartes/",                 # bibliothèque de cartes apprise (PC)
    r"^docs/essais/composition/auto/",              # images de composition extraites (PC)
    r"^data/rotations/",                            # rotations relevées (PC)
)


def est_propre_pc(chemin):
    return any(re.search(p, chemin) for p in PROPRES_PC)


def fusion_json(chemin):
    return chemin == "data/processed.json" or bool(re.match(r"^data/runs/[^/]+/_lectures\.json$", chemin)) \
        or bool(re.match(r"^data/rejected/[^/]+\.json$", chemin))


def fusionner_processed(distant, local):
    """Distant + ce que seul le PC écrit : `pc` (avancement des tris 3-4) et un statut final (termine/rejete) posé par le PC.
    Sauf si la vidéo distante porte un jeton `relecture` que la version du PC n'a pas : remise à zéro demandée (nh2D7xZ7dOQ, 17/11), le
    PC ne l'écrase pas avec son ancien `termine` / `tri4: inutile`. Le jeton est ensuite recopié par le PC avec le reste de l'entrée."""
    res = {k: dict(v) if isinstance(v, dict) else v for k, v in (distant or {}).items()}
    for vid, l in (local or {}).items():
        d = res.get(vid)
        if not isinstance(l, dict):
            continue
        if d is None:
            res[vid] = l
            continue
        if d.get("relecture") and d["relecture"] != l.get("relecture"):
            continue        # v31 : relecture demandée côté GitHub (jeton `relecture`) que le PC n'a pas encore vue : l'état distant l'emporte en entier
        if l.get("pc"):
            d["pc"] = l["pc"]
        if l.get("pc_needed") is not None and "pc_needed" not in d:
            d["pc_needed"] = l["pc_needed"]
        if d.get("status") == "en_cours" and l.get("status") in ("termine", "rejete"):
            d["status"] = l["status"]
            for k in ("week", "reason", "date", "rejected_on"):
                if k in l and k not in d:
                    d[k] = l[k]
    return res


_ABSENT = object()


def reprendre_disque(processed, disque, base=None):
    """06/12 (ZORO perdues par pc-boulot) : un passage garde `processed` en mémoire pendant des heures, et le `git pull --rebase` de
    ses poussées intermédiaires met à jour le fichier sur disque. Réécrire la copie en mémoire effaçait alors les ajouts faits
    entre-temps (vidéos ajoutées à la main, relectures demandées). Avant chaque écriture : on reprend du disque (1) toute vidéo
    absente de la mémoire, (2) toute entrée dont `relecture_manuelle` ou le jeton `relecture` est plus récent (relecture demandée pendant le passage :
    l'état distant l'emporte en entier, comme `fusionner_processed`). Modifie `processed` en place ; retourne le nombre d'entrées reprises.

    26/12 (5qE-4n51Gf0 et ~15 vidéos lues par pc-boulot remises `en_cours` par pc-perso) : deux PC tournent en même temps et chacun
    réécrivait tout le fichier avec sa copie. `base` = copie de `processed` au dernier échange avec le disque : champ par champ, ce que ce
    passage n'a pas changé depuis `base` prend la valeur du disque (lecture d'un autre PC). `base` est mis à jour."""
    n = 0
    for vid, e in (disque or {}).items():
        if not isinstance(e, dict):
            continue
        m = processed.get(vid)
        if m is None or (isinstance(m, dict) and ((e.get("relecture_manuelle") or 0) > (m.get("relecture_manuelle") or 0)
                                                  # 24/12 (NM4usogdiw4) : relecture par jeton posée sur GitHub, écrasée par la copie du pc boulot
                                                  or str(e.get("relecture") or "") > str(m.get("relecture") or ""))):
            processed[vid] = e
            n += 1
        elif base is not None and isinstance(m, dict) and isinstance(base.get(vid), dict):
            b, repris = base[vid], False
            for k in {*m, *e, *b}:
                if m.get(k, _ABSENT) == b.get(k, _ABSENT) and e.get(k, _ABSENT) != b.get(k, _ABSENT):
                    if k in e:
                        m[k] = copy.deepcopy(e[k])
                    else:
                        m.pop(k, None)
                    repris = True
            n += repris
    return n


def cle_lecture(l):
    return (l.get("video_id"), l.get("mode"), l.get("t"), l.get("score"))


def reprendre_lectures_disque(lectures, disque, connues, depart=None):
    """21/12 (Kiyooo en_FV2u_AyE, POC 85 % tier 19, perdue le 18/12 par pc-boulot) : même cause que `reprendre_disque` mais pour
    `_lectures.json` : un passage PC garde `lectures` en mémoire, et un passage GitHub ajoute des vidéos pendant ce temps ; réécrire la
    copie en mémoire effaçait leurs lectures de texte. Avant chaque écriture : on reprend du disque les lectures des vidéos que le PC ne
    connaissait pas (absentes de `connues`, ses `_videos.json`) et qui n'ont encore aucune lecture en mémoire. Modifie `lectures` en
    place ; retourne le nombre de lectures reprises.

    25/12 (vcY4EsrspDI, 22.029 sûre effacée par pc-boulot) : une vidéo CONNUE du PC peut recevoir une lecture d'écran d'un autre PC pendant le
    passage. `depart` = clés (`cle_lecture`) des lectures présentes au chargement : toute lecture d'écran du disque absente de `depart` et de la
    mémoire est reprise (fusion normale). Une lecture présente au départ puis retirée par ce passage reste retirée. `depart` est complété."""
    deja = {l["video_id"] for l in lectures}
    nouvelles = [l for l in (disque or []) if l.get("video_id") not in connues and l.get("video_id") not in deja]
    lectures.extend(nouvelles)
    n = len(nouvelles)
    if depart is not None:
        presentes = {cle_lecture(l) for l in lectures}
        ajouts = [l for l in (disque or []) if l.get("t") is not None and cle_lecture(l) not in depart and cle_lecture(l) not in presentes]
        if ajouts:
            lectures[:] = fusionner_lectures(lectures, ajouts)
            n += len(ajouts)
        depart.update(cle_lecture(l) for l in (disque or []))
    return n


def fusionner_lectures(distant, local, config=None):
    """Lectures distantes, plus les lectures d'écran (images) du PC : pour chaque vidéo, `pc.fusionner_ecrans` les range comme
    au passage normal (l'écran contrôlé prime sur le titre, doublons retirés)."""
    import pc
    from donnees import charger_config
    config = config or charger_config()       # 10/12 : config None faisait planter le workflow « Classement après lectures » (09/12 21:00 UTC)
    res = list(distant or [])
    par_video = {}
    for l in local or []:
        if pc._est_ecran(l):
            par_video.setdefault(l["video_id"], []).append(l)
    for vid, nouvelles in par_video.items():
        res = pc.fusionner_ecrans(res, vid, nouvelles, config)
    return res


def ajouter_nouvelles(fusion, autre, base):
    """24/12 (DgJ9oZz6L_Y + 5 vidéos GB effacées) : deux passages GitHub en parallèle ; la fusion ne reprenait de `main` que les lectures
    d'écran, donc les lectures de TEXTE ajoutées entre-temps disparaissaient. Ajoute les lectures de `autre` dont la (vidéo, mode)
    n'existe ni dans `fusion` ni dans `base` (un retrait voulu, présent dans `base`, reste retiré)."""
    connues = {(l.get("video_id"), l.get("mode")) for l in list(fusion) + list(base or [])}
    return fusion + [l for l in autre or [] if (l.get("video_id"), l.get("mode")) not in connues]


def fusionner_liste(distant, local):
    res = list(distant or [])
    return res + [x for x in (local or []) if x not in res]


def fusionner(chemin, distant, local, config=None):
    """Contenu fusionné du fichier `chemin`, ou None si on ne sait pas (le fichier reste distant)."""
    if chemin == "data/processed.json":
        return fusionner_processed(distant, local) if isinstance(local, dict) else None
    if chemin.endswith("_lectures.json"):
        return fusionner_lectures(distant, local, config) if isinstance(local, list) else None
    if chemin.startswith("data/rejected/"):
        return fusionner_liste(distant, local) if isinstance(local, list) and (distant is None or isinstance(distant, list)) else None
    return None


def garder_anciennes(lectures, anciennes):
    """23/12 (t2IhxFCiAkw, 3GYVkqple8A, xAgOOPS2cbc : 7 lectures effacées par une relecture prioritaire sans résultat) : retourne
    `lectures` + les anciennes lectures d'écran qu'aucune nouvelle ne remplace. Une ancienne avec score est remplacée par une nouvelle
    lecture d'écran de la même vidéo et du même mode, à 60 s ou moins ou de même score ; une ancienne sans score (HUD), dès que la vidéo
    a une nouvelle lecture d'écran. Rien n'est ni fusionné ni compté deux fois."""
    def ecran(l):
        return l.get("score_source") in ("debut-fin", "video-complete", "record") or (l.get("detail") or {}).get("ecran") in ("combat", "combat_sans_chrono")

    neuves = [l for l in lectures if ecran(l)]

    def remplacee(a):
        memes = [n for n in neuves if n["video_id"] == a["video_id"]]
        if a.get("score") is None:
            return bool(memes)
        return any(n.get("mode") == a.get("mode") and n.get("score") is not None
                   and (n["score"] == a["score"] or (isinstance(n.get("t"), (int, float)) and isinstance(a.get("t"), (int, float))
                                                     and abs(n["t"] - a["t"]) <= 60))
                   for n in memes)

    return lectures + [a for a in anciennes if a not in lectures and not remplacee(a)]
