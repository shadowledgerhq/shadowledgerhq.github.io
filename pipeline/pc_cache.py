"""v53 (03/12/2026) : cache local du PC — une vidéo n'est jamais téléchargée ni lue deux fois.

- Vidéos : le fichier téléchargé par yt-dlp est rangé dans `<dossier>/videos/<format>/` au lieu d'être effacé avec le dossier
  temporaire. Une relecture (règles plus récentes, relecture demandée, rotation, builds) le reprend sans contacter YouTube
  (moins de requêtes = moins d'anti-bot). Purge : plus vieux que `jours` ou au-delà de `videos_max_go` (les plus anciens d'abord).
- OCR : le texte rendu par tesseract est gardé dans `<dossier>/ocr.sqlite`, clé = empreinte SHA-1 des octets de l'image + langues
  + psm + options. Une image identique (même vidéo, même extraction ffmpeg, même recadrage) n'est jamais relue : une relecture
  après un changement de règles ne refait que l'interprétation du texte.

Réglages : `config.pc.cache` (`actif`, `dossier` relatif à la racine du dépôt ou absolu, `jours`, `videos_max_go`, `ocr_jours`).
Le dossier par défaut `.cache_pc/` est ignoré par git. Le cache n'est jamais utilisé par les tests (outils simulés)."""
import hashlib
import os
import shutil
import sqlite3
import time
from pathlib import Path

DEFAUT = {"actif": True, "dossier": ".cache_pc", "jours": 10, "videos_max_go": 15, "ocr_jours": 30}
EXCLUS = (".part", ".ytdl", ".vtt", ".txt", ".mp3")


class Cache:
    def __init__(self, reglages, racine):
        self.r = {**DEFAUT, **(reglages or {})}
        d = Path(self.r["dossier"])
        self.dossier = d if d.is_absolute() else Path(racine) / d
        self.dossier.mkdir(parents=True, exist_ok=True)
        self._db = None
        self.stats = {"videos_reprises": 0, "ocr_repris": 0, "ocr_lus": 0}

    # --- vidéos -------------------------------------------------------------------------
    def _dossier_videos(self, format_video):
        cle = hashlib.sha1((format_video or "").encode("utf-8")).hexdigest()[:8]
        d = self.dossier / "videos" / cle
        d.mkdir(parents=True, exist_ok=True)
        return d

    def video(self, video_id, format_video):
        """Chemin de la vidéo déjà téléchargée (même format demandé), ou None. Rafraîchit sa date (purge par ancienneté d'usage)."""
        for f in sorted(self._dossier_videos(format_video).glob(f"{video_id}.*")):
            if f.suffix not in EXCLUS and f.stat().st_size > 0:
                os.utime(f)
                self.stats["videos_reprises"] += 1
                return f
        return None

    def ranger_video(self, chemin, video_id, format_video):
        """Déplace le fichier téléchargé dans le cache ; retourne son nouveau chemin (l'original si le déplacement échoue)."""
        cible = self._dossier_videos(format_video) / f"{video_id}{Path(chemin).suffix}"
        try:
            shutil.move(str(chemin), str(cible))
            for f in cible.parent.glob(f"{video_id}.*"):      # 22/12 : ancien .mp4 608x1080 gardé à côté du .webm 1080p, et repris au passage suivant
                if f != cible and f.suffix not in EXCLUS:
                    f.unlink(missing_ok=True)
            return cible
        except OSError:
            return Path(chemin)

    def purger(self, maintenant=None):
        """Supprime les vidéos plus vieilles que `jours`, puis les plus anciennes au-delà de `videos_max_go`. Retourne le nombre supprimé."""
        maintenant = maintenant or time.time()
        fichiers = sorted((f for f in (self.dossier / "videos").rglob("*") if f.is_file()), key=lambda f: f.stat().st_mtime)
        n, total = 0, sum(f.stat().st_size for f in fichiers)
        for f in fichiers:
            vieux = maintenant - f.stat().st_mtime > self.r["jours"] * 86400
            if vieux or total > self.r["videos_max_go"] * 1e9:
                total -= f.stat().st_size
                f.unlink(missing_ok=True)
                n += 1
        if self._base() is not None:
            self._base().execute("DELETE FROM ocr WHERE vu < ?", (maintenant - self.r["ocr_jours"] * 86400,))
            self._base().commit()
        return n

    # --- OCR ----------------------------------------------------------------------------
    def _base(self):
        if self._db is None:
            try:
                self._db = sqlite3.connect(str(self.dossier / "ocr.sqlite"))
                self._db.execute("CREATE TABLE IF NOT EXISTS ocr (cle TEXT PRIMARY KEY, texte TEXT NOT NULL, vu REAL NOT NULL)")
            except sqlite3.Error:
                self._db = False
        return self._db or None

    @staticmethod
    def cle_ocr(png, *params):
        h = hashlib.sha1(Path(png).read_bytes())
        h.update(repr(params).encode("utf-8"))
        return h.hexdigest()

    def texte(self, cle):
        db = self._base()
        if db is None:
            return None
        ligne = db.execute("SELECT texte FROM ocr WHERE cle = ?", (cle,)).fetchone()
        if ligne is None:
            return None
        db.execute("UPDATE ocr SET vu = ? WHERE cle = ?", (time.time(), cle))
        self.stats["ocr_repris"] += 1
        return ligne[0]

    def ranger_texte(self, cle, texte):
        db = self._base()
        if db is None:
            return
        db.execute("INSERT OR REPLACE INTO ocr (cle, texte, vu) VALUES (?, ?, ?)", (cle, texte, time.time()))
        self.stats["ocr_lus"] += 1
        if self.stats["ocr_lus"] % 50 == 0:
            db.commit()

    def fermer(self):
        if self._db:
            self._db.commit()

    def resume(self):
        s = self.stats
        return (f"cache : {s['videos_reprises']} vidéo(s) reprise(s) sans téléchargement, "
                f"{s['ocr_repris']} lecture(s) OCR reprise(s), {s['ocr_lus']} nouvelle(s)")


def ouvrir(cfg_pc, racine):
    """Cache selon `cfg_pc.cache`, ou None (désactivé ou dossier inutilisable)."""
    reglages = {**DEFAUT, **((cfg_pc or {}).get("cache") or {})}
    if not reglages.get("actif"):
        return None
    try:
        c = Cache(reglages, racine)
        c.purger()
        return c
    except (OSError, sqlite3.Error):
        return None
