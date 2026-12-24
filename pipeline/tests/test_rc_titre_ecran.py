import pc_fin
from donnees import charger_config


def test_rc_du_titre_garde_sans_lecture_de_texte():
    """Kalem ZgvjmzmerXE : 213 à l'écran et au titre, un peu au-dessus de la courbe, lecture du titre déjà remplacée."""
    config = charger_config()
    lec = {"video_id": "v", "mode": "gb", "score": 213, "damage": 162_866_400_990_092, "score_source": "video-complete",
           "notes": [], "detail": {"ecran": "results_partiel", "rc_titre": 213}}
    autres = [{"video_id": f"a{i}", "mode": "gb", "score": rc, "damage": deg, "confidence": "sur", "score_source": "video-complete",
               "notes": [], "detail": {"ecran": "results"}} for i, (rc, deg) in enumerate([(197, 74_657_604_797_099)] * 4)]
    assert pc_fin.rejeter_incoherents([lec], autres, "v", config)[0]["score"] == 213
