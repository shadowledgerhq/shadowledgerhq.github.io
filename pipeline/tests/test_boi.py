"""31/12 : mode BOI, lecture des titres et classement."""
import boi
import classement


def test_titres():
    assert boi.lire_titre("New strat!! / 35R 345k Hunter Mode Battle Of Infinity / 무한의 전장 헌터모드 35라운드") == [
        {"sous_mode": "hunter", "round": 35, "points": 345000}]
    assert boi.lire_titre("Can 36R++ / 35R 343K SJW Mode Battle Of Infinity New Strat")[0]["round"] == 35
    assert [x["sous_mode"] for x in boi.lire_titre("ROUND 31 BATTLEFIELD OF INFINITY (SJW & HUNTER)")] == ["sjw", "hunter"]
    assert boi.lire_titre("PoC 19,20R Dark / BoI Sjw 34R / GB 108T Light")[0] == {"sous_mode": "sjw", "round": 34, "points": None}
    assert boi.lire_titre("[SLA] ALL CONTENTS 🔥 334.5K Monarchs | 19R 40% PoC | 32R/33R Infinity")[0]["round"] == 33
    assert boi.lire_titre("【俺アラ】無限の戦場 水篠モード2026/12/29") == [{"sous_mode": "sjw", "round": None, "points": None}]
    assert boi.lire_titre("BATTLE OF INFINITY HUNTER MODE PART 2! BEST SSR TEAM")[0] == {"sous_mode": "hunter", "round": None, "points": None}
    assert boi.lire_titre("GB 108T 204RC") == []


def test_cle():
    assert classement.cle_classement({"mode": "boi", "detail": {"sous_mode": "sjw"}}, {}) == "boi-sjw"
    assert classement.cle_classement({"mode": "boi", "detail": {}}, {}) == "boi-inconnu"


def test_ligne_sans_round():
    from tri1 import lecture_vide
    meta = {"video_id": "v", "channel_id": "c", "published_at": "2026-12-31T10:00:00Z", "title": "BATTLE OF INFINITY HUNTER MODE PART 2"}
    lec = boi.lectures_titre(meta, lecture_vide)[0]
    ligne = classement.construire_ligne([{**lec, "_cle": boi.cle(lec)}], False, [], boi.cle(lec), "2026-12-31")
    assert ligne["score"]["total"] is None and ligne["score"]["runs"] == []
    assert classement.ordonner([ligne], "boi")[0]["rank"] is None
