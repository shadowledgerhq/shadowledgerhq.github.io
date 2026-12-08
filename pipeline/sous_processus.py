"""Décodage sûr des sorties d'outils externes (08/12, pc boulot : UnicodeDecodeError 'charmap' 0x8f dans subprocess._readerthread).

Sous Windows, un `subprocess` en mode texte sans `encoding` décode en cp1252 (strict) : un octet non défini (0x8f, 0x81, 0x8d,
0x90, 0x9d) fait planter le fil de lecture et le passage. `installer()` change le défaut de `subprocess.Popen` (donc de run,
check_output, et du code tiers : yt-dlp, pytesseract, whisper…) : mode texte sans encoding -> utf-8, sans errors -> replace.
Les appels qui fixent déjà encoding/errors ne changent pas. Idempotent. Importé par donnees.py et par les scripts autonomes."""
import subprocess

_MARQUE = "_sla_utf8_replace"


def installer():
    if getattr(subprocess.Popen, _MARQUE, False):
        return
    origine = subprocess.Popen.__init__

    def init(self, *args, **kw):
        if kw.get("text") or kw.get("universal_newlines") or kw.get("encoding") or kw.get("errors"):
            if not kw.get("encoding"):
                kw["encoding"] = "utf-8"
            if not kw.get("errors"):
                kw["errors"] = "replace"
        origine(self, *args, **kw)

    subprocess.Popen.__init__ = init
    setattr(subprocess.Popen, _MARQUE, True)


def executer(cmd, **kw):
    """subprocess.run texte, jamais d'exception de décodage (utf-8, errors=replace)."""
    installer()
    kw.setdefault("capture_output", True)
    kw.setdefault("text", True)
    kw.setdefault("encoding", "utf-8")
    kw.setdefault("errors", "replace")
    return subprocess.run(cmd, **kw)


installer()
