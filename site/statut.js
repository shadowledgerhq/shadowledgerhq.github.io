// Statut d'une ligne GB (SPEC_SITE §4 bis). Fonctions pures, sans accès réseau : testées avec Node (pipeline/tests/test_site_gb.py).
// Règle de fiabilité : une ligne n'est « sûre » que si le JSON la dit sûre ET classée ET si l'élément de chaque run est lu.
// Les raisons « à vérifier » sont déduites des champs structurés de gb.json (jamais des notes techniques, jamais affichées).
(function (root) {
  "use strict";
  const TXT = {
    fr: {
      sure: "sûr", pending: "à vérifier",
      oneRun: "une seule run trouvée",
      elem: i => `élément non lu (run ${i})`,
      dmgNone: i => `dégâts non lus (run ${i})`,
      dmgApprox: i => `dégâts approximatifs (run ${i})`,
      titleOnly: i => `score lu dans le titre seulement (run ${i})`,
      wip: "vérification en cours"
    },
    en: {
      sure: "verified", pending: "to verify",
      oneRun: "only one run found",
      elem: i => `element not read (run ${i})`,
      dmgNone: i => `damage not read (run ${i})`,
      dmgApprox: i => `approximate damage (run ${i})`,
      titleOnly: i => `score read from the title only (run ${i})`,
      wip: "verification in progress"
    }
  };

  function gbStatus(row, lang) {
    const T = TXT[lang] || TXT.fr, rd = row.runs_detail || [], runs = (row.score && row.score.runs) || [];
    const elemOk = rd.length > 0 && rd.every(d => d.element != null);
    const sure = row.confidence === "sur" && row.rank != null && elemOk;
    const reasons = [];
    if (Math.max(runs.length, rd.length) < 2) reasons.push(T.oneRun);
    if (!sure) {
      rd.forEach((d, k) => {
        const i = k + 1;
        if (d.element == null) reasons.push(T.elem(i));
        if (d.damage == null) reasons.push(T.dmgNone(i));
        else if (d.damage_exact !== true) reasons.push(T.dmgApprox(i));
        if (d.score_source === "titre") reasons.push(T.titleOnly(i));
      });
      if (reasons.length === 0 || (reasons.length === 1 && reasons[0] === T.oneRun && row.confidence === "sur")) reasons.push(T.wip);
    }
    return { sure, label: sure ? T.sure : T.pending, reasons };
  }

  // Dégâts d'une run : { text, exact } ; exact seulement si damage_exact === true, sinon « ≈ » ; non lu → « — ».
  function gbDamage(d, fmt) {
    if (!d || d.damage == null) return { text: "—", exact: false, known: false };
    return d.damage_exact === true ? { text: fmt(d.damage, true), exact: true, known: true } : { text: "≈ " + fmt(d.damage, false), exact: false, known: true };
  }

  // Total des dégâts : seulement si toutes les runs ont des dégâts lus ; « ≈ » si l'une est approximative.
  function gbDamageTotal(rd, fmt) {
    if (!rd.length || rd.some(d => d.damage == null)) return { text: "—", exact: false, known: false };
    const all = rd.every(d => d.damage_exact === true), sum = rd.reduce((a, d) => a + d.damage, 0);
    return all ? { text: fmt(sum, true), exact: true, known: true } : { text: "≈ " + fmt(sum, false), exact: false, known: true };
  }

  // Ordre du tableau GB : lignes sûres par rang, puis lignes à vérifier (RC décroissant).
  function gbOrder(rows, lang) {
    const L = rows.map(r => Object.assign({ _st: gbStatus(r, lang) }, r));
    const ok = L.filter(r => r._st.sure).sort((a, b) => a.rank - b.rank);
    const pend = L.filter(r => !r._st.sure).sort((a, b) => ((b.score && b.score.total) || 0) - ((a.score && a.score.total) || 0));
    return ok.concat(pend);
  }

  const api = { TXT, gbStatus, gbDamage, gbDamageTotal, gbOrder };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.SLStatut = api;
})(typeof window !== "undefined" ? window : globalThis);
