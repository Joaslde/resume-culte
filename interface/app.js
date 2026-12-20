import { createApp, ref, reactive, computed, onMounted, onUnmounted } from "./vendor/vue.esm-browser.prod.js";

const LIBELLES = {
  en_cours: "En cours",
  a_traiter: "À traiter",
  transcription: "Transcription",
  resume: "Résumé",
  pret: "Prêt",
  publie: "Publié",
  erreur: "Erreur",
};

const NB_BARRES = 32;

const ETAPES = {
  assembler: "assemblage", audio: "préparation du son", voix: "séparation des voix",
  langue: "tri des langues", transcription: "transcription", resume: "résumé", versets: "versets",
};

async function api(chemin, options = {}) {
  const r = await fetch(chemin, options);
  const texte = await r.text();
  const donnees = texte ? JSON.parse(texte) : null;
  if (!r.ok) {
    const err = new Error(donnees?.detail?.message || donnees?.detail || r.statusText);
    err.statut = r.status;
    err.detail = donnees?.detail;
    throw err;
  }
  return donnees;
}

function duree(secondes) {
  const h = Math.floor(secondes / 3600);
  const m = Math.floor((secondes % 3600) / 60);
  const s = secondes % 60;
  return `${h}:${String(m).padStart(2, "0")}:${String(s).padStart(2, "0")}`;
}

function tempsRestant(s) {
  if (s === null) return "Calcul du temps restant";
  if (s < 60) return "Moins d'une minute";
  const min = Math.round(s / 60);
  if (min < 60) return `Encore ${min} min environ`;
  return `Encore ${Math.floor(min / 60)} h ${String(min % 60).padStart(2, "0")} environ`;
}

function dateLongue(iso) {
  return new Date(iso + "T12:00:00").toLocaleDateString("fr-FR", { weekday: "long", day: "numeric", month: "long", year: "numeric" });
}

function horodatage(s) {
  return duree(Math.floor(s));
}

async function mettreDansPressePapier(texte) {
  try {
    await navigator.clipboard.writeText(texte);
  } catch (e) { // fenêtre qui refuse l'accès direct : ancienne méthode
    const zone = document.createElement("textarea");
    zone.value = texte;
    zone.style.position = "fixed";
    document.body.append(zone);
    zone.select();
    const ok = document.execCommand("copy");
    zone.remove();
    if (!ok) throw new Error("copie refusée");
  }
}

createApp({
  setup() {
    const enreg = ref({ en_cours: false });
    const systeme = ref({});
    const cultes = ref([]);
    const fiche = ref(null);
    const brouillon = reactive({ orateur: "", theme: "", resume: "", points: "" });
    const message = ref("");
    const orateur = ref(""); // culte à venir ou en cours d'enregistrement
    let orateurDe = null;
    const orateurs = computed(() => [...new Set(cultes.value.map((c) => c.orateur).filter(Boolean))].sort());
    const confirmation = ref(null);
    const importer = reactive({ ouvert: false, date: new Date().toISOString().slice(0, 10), fichier: null, orateur: "", envoi: false, conflit: false });
    const filtreDoutes = ref(false);
    const micros = reactive({ liste: [], actuel: null, choisi: "", erreur: "" });
    const niveaux = ref(Array(NB_BARRES).fill(0));
    const minuteurs = [];

    const sonRecu = computed(() => niveaux.value.slice(-10).some((n) => n > 12));

    async function chargerMicros() {
      if (document.hidden) return;
      try {
        const r = await api("/api/micros");
        Object.assign(micros, { liste: r.micros, actuel: r.actuel, choisi: r.choisi });
      } catch (e) { /* signalé par rafraichir */ }
    }

    async function choisirMicro(nom) {
      try {
        await api("/api/micro", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ nom }),
        });
        niveaux.value = Array(NB_BARRES).fill(0);
      } catch (e) {
        afficher(e.message);
      }
      await chargerMicros();
    }

    // Une mesure à la fois : la suivante part quand la précédente est revenue.
    async function suivreNiveau() {
      if (!document.hidden) {
        try {
          const r = await api("/api/niveau");
          micros.erreur = r.erreur || "";
          const pct = Math.max(0, Math.min(100, ((r.niveau_db + 60) / 50) * 100));
          niveaux.value = [...niveaux.value.slice(1), pct];
        } catch (e) { /* signalé par rafraichir */ }
      }
      minuteurs[0] = setTimeout(suivreNiveau, 120);
    }

    const segmentsAffiches = computed(() => {
      const segs = fiche.value?.transcription || [];
      return filtreDoutes.value && nbDoutes.value ? segs.filter((s) => s.peu_sur) : segs;
    });

    const progression = computed(() => cultes.value.find((c) => c.id === fiche.value?.id)?.progression);
    const nbDoutes = computed(() => (fiche.value?.transcription || []).filter((s) => s.peu_sur).length);

    function afficher(texte) {
      message.value = texte;
      setTimeout(() => { if (message.value === texte) message.value = ""; }, 6000);
    }

    async function rafraichir() {
      try {
        enreg.value = await api("/api/enregistrement");
        cultes.value = await api("/api/cultes");
        const id = enreg.value.en_cours ? enreg.value.culte_id : null;
        if (id !== orateurDe) { // nouveau culte, culte repris après une coupure, ou culte terminé
          orateur.value = cultes.value.find((c) => c.id === id)?.orateur || "";
          orateurDe = id;
        }
        if (fiche.value) {
          const resume = cultes.value.find((c) => c.id === fiche.value.id);
          if (resume && resume.statut !== fiche.value.statut) await ouvrir(fiche.value.id);
        }
      } catch (e) {
        message.value = "Le service ne répond pas. Redémarrer l'ordinateur si cela dure.";
      }
    }

    async function chargerSysteme() {
      try { systeme.value = await api("/api/systeme"); } catch (e) { /* signalé par rafraichir */ }
    }

    async function ouvrir(id, remplirBrouillon = true) {
      fiche.value = await api(`/api/cultes/${id}`);
      if (remplirBrouillon) {
        brouillon.orateur = fiche.value.orateur || "";
        brouillon.theme = fiche.value.theme || "";
        brouillon.resume = fiche.value.resume || "";
        brouillon.points = (fiche.value.points_cles || []).join("\n");
      }
    }

    function demander(texte, action) {
      confirmation.value = { texte, action };
    }

    async function confirmer() {
      const c = confirmation.value;
      confirmation.value = null;
      await c.action();
    }

    async function demarrer() {
      try {
        const r = await api("/api/enregistrement/demarrer", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ orateur: orateur.value }),
        });
        orateurDe = r.culte_id;
        await rafraichir();
      } catch (e) {
        afficher("Impossible de démarrer : " + e.message);
      }
    }

    async function changerOrateur() {
      if (!enreg.value.en_cours) return;
      try {
        await api(`/api/cultes/${enreg.value.culte_id}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ orateur: orateur.value.trim() }),
        });
      } catch (e) {
        afficher("Orateur non enregistré : " + e.message);
      }
    }

    async function boutonPrincipal() {
      if (!enreg.value.en_cours) {
        if (orateur.value.trim()) await demarrer();
        else demander("Le nom de l'orateur n'est pas rempli. Enregistrer quand même ? Il pourra être ajouté plus tard.", demarrer);
      } else {
        demander("Terminer l'enregistrement de la prédication ? L'audio sera gardé, le traitement se lance plus tard.", async () => {
          const r = await api("/api/enregistrement/terminer", { method: "POST" });
          afficher("Enregistrement terminé. À traiter après le culte.");
          await rafraichir();
          if (r.culte_id) await ouvrir(r.culte_id);
        });
      }
    }

    async function enregistrerFiche() {
      const points = brouillon.points.split("\n").map((p) => p.trim()).filter(Boolean);
      fiche.value = { ...fiche.value, ...(await api(`/api/cultes/${fiche.value.id}`, {
        method: "PUT",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ orateur: brouillon.orateur.trim(), theme: brouillon.theme, resume: brouillon.resume, points_cles: points }),
      })), transcription: fiche.value.transcription };
      afficher("Modifications enregistrées.");
    }

    async function relancer(refaire) {
      await api(`/api/cultes/${fiche.value.id}/relancer`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ refaire_resume: refaire }),
      });
      afficher(refaire ? "Le résumé va être refait." : "Le traitement démarre.");
      await rafraichir();
      await ouvrir(fiche.value.id, false);
    }

    async function copier(quoi) {
      const f = fiche.value;
      try {
        let texte;
        if (quoi === "transcription") {
          texte = f.transcription.map((s) => `[${horodatage(s.debut)}] ${s.texte}${s.peu_sur ? " [à vérifier]" : ""}`).join("\n");
        } else if (quoi === "resume") {
          const points = brouillon.points.split("\n").map((p) => p.trim()).filter(Boolean);
          texte = [
            [
              brouillon.orateur.trim() ? "Orateur : " + brouillon.orateur.trim() : "",
              brouillon.theme ? "Thème : " + brouillon.theme : "",
            ].filter(Boolean).join("\n"),
            f.versets.length ? "Versets de base\n" + f.versets.map((v) => "- " + [v.reference, v.texte].filter(Boolean).join(" : ")).join("\n") : "",
            brouillon.resume ? "Résumé\n" + brouillon.resume : "",
            points.length ? "Points à retenir\n" + points.map((p) => "- " + p).join("\n") : "",
          ].filter(Boolean).join("\n\n");
        } else {
          texte = (await api(`/api/cultes/${f.id}/diagnostic`)).texte;
        }
        await mettreDansPressePapier(texte);
        afficher("Copié. Coller avec Ctrl+V.");
      } catch (e) {
        afficher("Copie impossible : " + e.message);
      }
    }

    function supprimerAudio() {
      const { id, audio_mo: mo } = fiche.value;
      demander(`Supprimer définitivement l'audio de ce culte (${Math.round(mo)} Mo) ? La transcription et le résumé sont gardés. Il ne sera plus possible de réécouter ni de refaire la transcription.`, async () => {
        fiche.value.audio = false; // ferme le lecteur, qui bloque le fichier
        try {
          await api(`/api/cultes/${id}/audio`, { method: "DELETE" });
          afficher("Audio supprimé.");
        } catch (e) {
          afficher(e.message);
        }
        await chargerSysteme();
        await ouvrir(id, false);
      });
    }

    async function publierFiche() {
      try {
        await api(`/api/cultes/${fiche.value.id}/publier`, { method: "POST" });
        afficher("Résumé publié.");
      } catch (e) {
        afficher(e.message);
      }
    }

    async function envoyerImport(mode = "") {
      if (!importer.fichier) return afficher("Choisir un fichier.");
      const donnees = new FormData();
      donnees.append("fichier", importer.fichier);
      donnees.append("date_culte", importer.date);
      donnees.append("mode", mode);
      donnees.append("orateur", importer.orateur);
      importer.envoi = true;
      try {
        const r = await api("/api/cultes/import", { method: "POST", body: donnees });
        Object.assign(importer, { ouvert: false, fichier: null, orateur: "", conflit: false });
        afficher("Fichier importé. Cliquer sur « Traiter maintenant » pour lancer le traitement.");
        await rafraichir();
        await ouvrir(r.culte_id);
      } catch (e) {
        if (e.statut === 409) importer.conflit = true;
        else afficher("Import impossible : " + e.message);
      } finally {
        importer.envoi = false;
      }
    }

    onMounted(() => {
      rafraichir();
      chargerSysteme();
      chargerMicros();
      suivreNiveau();
      minuteurs.push(setInterval(rafraichir, 1000), setInterval(chargerSysteme, 60000), setInterval(chargerMicros, 10000));
    });
    onUnmounted(() => minuteurs.forEach(clearInterval));

    return {
      enreg, systeme, cultes, fiche, brouillon, message, confirmation, importer, filtreDoutes,
      micros, niveaux, sonRecu, progression, tempsRestant, nbDoutes, choisirMicro, segmentsAffiches, LIBELLES, ETAPES,
      orateur, orateurs, changerOrateur, boutonPrincipal, ouvrir, confirmer, enregistrerFiche, relancer, copier, supprimerAudio, publierFiche, envoyerImport,
      duree, dateLongue, horodatage,
    };
  },

  template: `
  <header class="entete">
    <h1>Résumé du culte</h1>
    <div class="infos" v-if="systeme.espace_faible">
      <span class="alerte">Disque presque plein : {{ systeme.espace_libre_go }} Go libres</span>
    </div>
  </header>

  <main class="page">
    <aside class="colonne">
      <section class="carte enregistrement" :class="{ actif: enreg.en_cours }">
        <label for="orateur" class="premier">Orateur</label>
        <input id="orateur" v-model="orateur" list="orateurs" placeholder="Nom du prédicateur" autocomplete="off" @change="changerOrateur">
        <datalist id="orateurs"><option v-for="o in orateurs" :key="o" :value="o"></option></datalist>
        <button class="principal" :class="{ arreter: enreg.en_cours }" @click="boutonPrincipal">
          {{ enreg.en_cours ? "Terminer la prédication" : "Enregistrer la prédication" }}
        </button>
        <template v-if="enreg.en_cours">
          <div class="chrono"><span class="point"></span> {{ duree(enreg.duree_s) }}</div>
          <p v-if="enreg.alerte" class="alerte">{{ enreg.alerte }}</p>
        </template>
        <div class="micro">
          <label for="micro">Micro</label>
          <select id="micro" :value="micros.actuel || ''" @change="choisirMicro($event.target.value)">
            <option value="" disabled>{{ micros.choisi ? "Non branché : " + micros.choisi : "Choisir un micro" }}</option>
            <option v-for="m in micros.liste" :key="m" :value="m">{{ m }}</option>
          </select>
          <div class="ondes" :class="{ recu: sonRecu }" aria-hidden="true">
            <span v-for="(n, i) in niveaux" :key="i" :style="{ height: Math.max(6, n) + '%' }"></span>
          </div>
          <p v-if="micros.erreur" class="alerte">{{ micros.erreur }}</p>
          <p v-else class="discret etat-son">{{ sonRecu ? "Son reçu" : "Aucun son : parlez pour vérifier le micro" }}</p>
        </div>
        <button class="secondaire" @click="importer.ouvert = true" :disabled="enreg.en_cours">Importer un enregistrement</button>
      </section>

      <section class="carte liste">
        <h2>Cultes</h2>
        <p v-if="!cultes.length" class="discret">Aucun culte pour l'instant.</p>
        <button v-for="c in cultes" :key="c.id" class="ligne" :class="{ choisi: fiche && fiche.id === c.id }" @click="ouvrir(c.id)">
          <span class="date">{{ dateLongue(c.date_culte) }}</span>
          <span class="theme">{{ c.theme || "Sans thème pour l'instant" }}</span>
          <span class="theme" v-if="c.orateur">{{ c.orateur }}</span>
          <span class="statut" :class="c.statut">{{ LIBELLES[c.statut] }}<template v-if="c.etape && c.statut !== 'pret' && !c.progression"> : {{ ETAPES[c.etape] || c.etape }}</template><template v-if="c.progression"> : {{ c.progression.pourcent }} %</template></span>
        </button>
      </section>
    </aside>

    <section class="carte fiche" v-if="fiche">
      <div class="fiche-entete">
        <div>
          <h2>{{ dateLongue(fiche.date_culte) }}</h2>
          <span class="statut" :class="fiche.statut">{{ LIBELLES[fiche.statut] }}</span>
          <span class="discret"> · {{ fiche.source === "import" ? "importé" : "enregistré" }}</span>
        </div>
        <div class="actions">
          <button class="secondaire" v-if="fiche.statut === 'erreur'" @click="relancer(false)">Reprendre le traitement</button>
          <button class="secondaire" v-if="fiche.statut === 'pret' || fiche.statut === 'publie'" @click="relancer(true)">Refaire le résumé</button>
          <button class="publier" :disabled="!systeme.publication_active || fiche.statut !== 'pret'" @click="publierFiche"
            :title="systeme.publication_active ? '' : 'Le site n\\'est pas encore connecté'">Publier sur le site</button>
        </div>
      </div>

      <p v-if="fiche.erreur" class="alerte">Erreur : {{ fiche.erreur }}</p>
      <ul v-if="fiche.alertes.length" class="alertes">
        <li v-for="a in fiche.alertes" :key="a">{{ a }}</li>
      </ul>

      <audio v-if="fiche.audio" controls preload="none" :src="'/api/cultes/' + fiche.id + '/audio'"></audio>
      <button class="secondaire" v-if="fiche.audio_supprimable" @click="supprimerAudio">Supprimer l'audio ({{ Math.round(fiche.audio_mo) }} Mo)</button>

      <template v-if="fiche.statut === 'pret' || fiche.statut === 'publie' || (fiche.statut === 'erreur' && fiche.transcription.length)">
        <label>Orateur</label>
        <input v-model="brouillon.orateur" list="orateurs" placeholder="Nom du prédicateur">
        <label>Thème <span v-if="fiche.theme_deduit" class="etiquette">thème déduit</span></label>
        <input v-model="brouillon.theme">
        <label>Résumé</label>
        <textarea v-model="brouillon.resume" rows="22"></textarea>
        <label>Points à retenir (un par ligne)</label>
        <textarea v-model="brouillon.points" rows="5"></textarea>
        <button class="secondaire" @click="enregistrerFiche">Enregistrer les modifications</button>
        <button class="secondaire suite" @click="copier('resume')">Copier le résumé</button>

        <h3>Versets</h3>
        <p v-if="!fiche.versets.length" class="discret">Aucun verset retenu.</p>
        <div v-for="v in fiche.versets" :key="v.reference" class="verset">
          <strong>{{ v.reference }}</strong>
          <p v-if="v.texte">{{ v.texte }}</p>
        </div>
      </template>
      <div v-else-if="progression" class="avancement">
        <div class="avancement-tete"><strong>{{ progression.texte }}</strong><span>{{ progression.pourcent }} %</span></div>
        <div class="piste" role="progressbar" aria-label="Avancement du traitement" :aria-valuenow="progression.pourcent" aria-valuemin="0" aria-valuemax="100"><div :style="{ width: progression.pourcent + '%' }"></div></div>
        <p class="discret">{{ tempsRestant(progression.reste_s) }}. La fenêtre peut être fermée, mais le PC doit rester allumé.</p>
      </div>
      <p v-else-if="fiche.statut === 'en_cours'" class="discret">Enregistrement en cours. Le traitement se lancera plus tard, avec le bouton « Traiter maintenant ».</p>
      <div v-else-if="fiche.statut === 'a_traiter'" class="a-traiter">
        <p><strong>Audio gardé. À traiter après le culte.</strong></p>
        <p class="discret">Le traitement charge beaucoup la carte graphique : la projection et les vidéos peuvent saccader. Attendre que personne n'en ait besoin.</p>
        <button class="principal petit" @click="relancer(false)">Traiter maintenant</button>
      </div>

      <div v-if="fiche.transcription.length">
        <h3>Transcription
          <label class="case" v-if="nbDoutes"><input type="checkbox" v-model="filtreDoutes"> N'afficher que les passages à vérifier ({{ nbDoutes }})</label>
        </h3>
        <button class="secondaire" @click="copier('transcription')">Copier la transcription</button>
        <button class="secondaire suite" @click="copier('tout')">Copier le rapport de dépannage</button>
        <div class="transcription">
          <p v-for="(s, i) in segmentsAffiches" :key="i" :class="{ doute: s.peu_sur }" :title="s.raison || ''">
            <span class="temps">{{ horodatage(s.debut) }}</span> {{ s.texte }}
          </p>
        </div>
      </div>
    </section>
    <section class="carte fiche vide" v-else>
      <p class="discret">Choisir un culte dans la liste.</p>
    </section>
  </main>

  <div class="voile" v-if="importer.ouvert">
    <div class="boite">
      <h2>Importer un enregistrement</h2>
      <label>Fichier audio ou vidéo</label>
      <input type="file" accept="audio/*,video/*" @change="importer.fichier = $event.target.files[0]">
      <label>Date du culte</label>
      <input type="date" v-model="importer.date">
      <label>Orateur</label>
      <input v-model="importer.orateur" list="orateurs" placeholder="Nom du prédicateur">
      <template v-if="importer.conflit">
        <p class="alerte">Un culte existe déjà à cette date.</p>
        <div class="actions">
          <button class="secondaire" @click="envoyerImport('remplacer')" :disabled="importer.envoi">Le remplacer</button>
          <button class="secondaire" @click="envoyerImport('ajouter')" :disabled="importer.envoi">Ajouter un second culte</button>
        </div>
      </template>
      <div class="actions">
        <button class="secondaire" @click="importer.ouvert = false; importer.conflit = false">Annuler</button>
        <button class="principal petit" v-if="!importer.conflit" @click="envoyerImport()" :disabled="importer.envoi">
          {{ importer.envoi ? "Envoi..." : "Importer" }}
        </button>
      </div>
    </div>
  </div>

  <div class="voile" v-if="confirmation">
    <div class="boite">
      <p>{{ confirmation.texte }}</p>
      <div class="actions">
        <button class="secondaire" @click="confirmation = null">Annuler</button>
        <button class="principal petit arreter" @click="confirmer">Confirmer</button>
      </div>
    </div>
  </div>

  <div class="message" v-if="message">{{ message }}</div>
  `,
}).mount("#app");
