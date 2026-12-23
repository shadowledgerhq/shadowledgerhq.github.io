# Anti-bot « persistant » du 18/12 : analyse (19/12/2026)
[V] vérifié dans le dépôt/GitHub ; [H] supposé.

- [V] Un seul vrai anti-bot : `verrou/youtube` ab_n=1, ab_t = 18/12 08:02:08 UTC (lycée, passage 08:00Z, 0 traitée). Pause jusqu'au 19/12 07:09Z, régime prudent 24 h donc fini vers 19/12 08:02Z.
- [V] Les « 14 passages bloqués » du tableau de bord sont un faux positif : `tableau_bord.py` cherchait « anti-bot » dans les alertes, or l'alerte « régime prudent (anti-bot récent…) » est posée à chaque passage pendant 24 h. Corrigé : cette alerte (et « sonde anti-bot réussie ») ne compte plus ; les lignes déjà stockées sont recalculées. Test : test_tableau_bord_antibot.py. Reste ~5 passages lycée du 18/12 (08-16Z) = vrai blocage + pause qui en découle.
- [V] Le régime prudent fonctionne : 1-2 vidéos par passage, aucune récidive de blocage après 08:02Z le 18/12 (boulot, perso, lycée ont tous lu).
- [V] Midi du 18/12 « absent » : crons GitHub exécutés à 15:58Z, 16:31Z, 16:53Z (4-5 h de retard) = hors créneau Paris 12:00-15:59 → « hors créneau, rien à faire » ; la découverte n'a pas manqué (daily 13:51Z, derniere_decouverte 19/12 07:10Z). Pas de bug du code ; retard de planification GitHub [H : cause du retard]. Le contrôle devrait juger la découverte sur `derniere_decouverte`, pas sur `passages.midi`.
- Barre « sûr » inchangée.

## 23/12 : même faux positif dans activite_pc.py et controle_reseau.py
[V] Vrai anti-bot unique : 22/12 08:01Z (verrou/youtube ab_n=1, pause jusqu'au 23/12 07:33Z). Les « 23 échecs/24 h » du contrôle = alerte « régime prudent (anti-bot récent…) » comptée comme erreur par les regex de ces deux scripts. Corrigé (même exclusion que tableau_bord.py). Débit réel : boulot 11 lues le 22/12 00:58Z, 5 à 07:00Z : le régime prudent ne bride pas (file 86 vs 63 = comptes différents, tableau vs controle_reseau [H]).
