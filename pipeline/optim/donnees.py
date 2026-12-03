"""Adaptateur data/db/ -> actions du simulateur, et leviers (pipeline/config/optim.json). Valeurs lues = `source` ; le reste = `hypothese`."""
import json
import re
from pathlib import Path

from .modele import Action

RACINE = Path(__file__).resolve().parents[2]
NOMBRE = r"(\d+(?:\.\d+)?)"
JAUGE_GAIN = {"basic": 5.0, "skill": 15.0, "qte": 10.0}   # gain de jauge d'ultime par action : hypothese (non publiée)
TYPE_KIND = {"basic_attack": "basic", "core_attack": "skill", "skill_1": "skill", "skill_2": "skill", "ultimate": "ult", "qte": "qte"}


def leviers(chemin=None):
    """Liste des leviers (une entrée par levier : variable / fixe / exclu + source) ; ajouter une entrée = ajouter un levier."""
    c = Path(chemin) if chemin else RACINE / "pipeline/config/optim.json"
    return json.loads(c.read_text(encoding="utf-8"))["leviers"]


def actions_chasseur(h, anim_defaut=1.0):
    """Actions d'un chasseur de hunters.json. Dégâts = borne haute de la plage « Damage: a-b % de l'Attaque » (A10 : hypothese, signalée) ; recharge et PM de la base.
    Les buffs ne sont pas extraits du texte (levier non modélisé : écrit dans le rapport)."""
    out = []
    for sk in h.get("skills", []):
        kind = TYPE_KIND.get(sk.get("type"))
        if not kind:
            continue
        txt = sk.get("effects_text_en") or ""
        m = re.search(r"Damage:\s*" + NOMBRE + r"(?:\s*-\s*" + NOMBRE + r")?\s*%", txt)
        mult = (float(m.group(2) or m.group(1)) / 100.0) if m else 0.0
        pm = sk.get("mp_cost")
        pm = float(str(pm).split("-")[-1]) if pm not in (None, "") else 0.0
        out.append(Action(id=f"{h['id']}:{sk['type']}", hunter=h["id"], kind=kind, cd=float(sk.get("cooldown") or 0.0), anim=anim_defaut, pm=pm, mult=mult,
                          jauge=JAUGE_GAIN.get(kind, 0.0)))
    return out
