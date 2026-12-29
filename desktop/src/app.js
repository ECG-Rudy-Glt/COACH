// Pages locales de la coque : parcours de premier lancement (4 étapes), écran Réglages (mêmes champs, sur une page) et écran de démarrage.
// La validation de référence, le stockage et la vérification de la clé sont côté Rust ; ici, seulement l'affichage.
// La clé saisie n'est ni mémorisée ici, ni affichée, ni journalisée : elle part dans l'appel Rust puis le champ est vidé.
(function () {
  "use strict";
  var T = {
    fr: {
      splash: "Démarrage de COACH…", splash_lead: "Le serveur local se lance, quelques secondes au premier démarrage.",
      err_title: "COACH n'a pas pu démarrer", retry: "Réessayer", open_settings: "Ouvrir les réglages",
      count: "Étape {n} sur 4", other: "English",
      t1: "Bienvenue dans COACH", l1: "Trois étapes, moins de cinq minutes, et votre coach est prêt.",
      t2: "Votre assistant IA", l2: "Facultatif : COACH construit votre plan et vos objectifs nutritionnels sans IA. Vous pourrez changer d'avis dans les réglages.",
      t3: "Rappels par e-mail", l3: "Facultatif : recevez chaque dimanche les objectifs de la semaine à venir. COACH doit être ouvert à l'heure de l'envoi.",
      t4: "Tout est prêt", l4: "Vérifiez, puis démarrez.",
      settings: "Réglages", settings_lead: "COACH redémarre son serveur local ; vos données sont conservées.",
      w1: "Tout reste sur cet ordinateur : vos données, votre plan, vos mesures.",
      w2: "Aucun compte en ligne à créer pour utiliser COACH.",
      w3: "Avec un assistant IA, vous pouvez en plus discuter avec le coach et estimer un repas en photo.",
      p_none: "Sans IA", d_none: "Plan, nutrition et suivi fonctionnent. Pas de discussion avec le coach.",
      d_gemini: "Niveau gratuit, avec des limites strictes. Il suffit d'un compte Google.", d_anthropic: "Payant à l'usage : environ 0,60 € par mois en usage léger.",
      d_mistral: "Payant à l'usage : environ 0,30 € par mois en usage léger.", d_openai: "Payant à l'usage : environ 1,65 € par mois en usage léger.",
      d_openrouter: "Une seule clé pour des centaines de modèles.", d_ollama: "Gratuit et local, sans clé. Il faut un ordinateur puissant.",
      guide_title: "Obtenir votre clé {p}", guide_ollama: "Installer Ollama",
      get_key: "Ouvrir la page des clés {p}", get_ollama: "Télécharger Ollama",
      key: "Collez votre clé d'API ici", key_help: "Rangée dans le trousseau de votre système, jamais dans un fichier. Elle ne s'affiche plus ensuite.",
      key_stored: "Une clé est déjà enregistrée. Laissez vide pour la garder, ou saisissez-en une nouvelle.", clear_key: "Supprimer la clé enregistrée",
      check: "Vérifier la connexion", checking: "Vérification…",
      c_ok: "Connexion réussie : la clé fonctionne.", c_ok_ollama: "Ollama répond.",
      c_refused: "Clé refusée par {p}. Recopiez-la en entier, sans espace, et vérifiez qu'elle vient bien de ce fournisseur.",
      c_offline: "{p} ne répond pas. Vérifiez votre connexion internet ; vous pouvez aussi continuer.", c_offline_ollama: "Ollama ne répond pas. Lancez-le, puis réessayez ; vous pouvez aussi continuer.",
      c_unknown: "{p} répond, mais n'a pas confirmé la clé (droits limités ou quota atteint). Vous pouvez continuer.",
      url: "Adresse du serveur Ollama", url_help: "Laissez vide si Ollama tourne sur cet ordinateur.",
      advanced: "Modèle et budget", model: "Modèle (facultatif)", model_help: "Vide = modèle conseillé par COACH pour ce fournisseur.",
      budget: "Budget mensuel d'IA (€)", budget_help: "COACH arrête d'appeler l'IA quand ce budget est atteint dans le mois. Fixez aussi un plafond chez le fournisseur.",
      need_key: "Collez la clé de ce fournisseur, ou choisissez « Sans IA ».",
      mail_preset: "Votre messagerie", m_none: "Pas d'e-mail", m_other: "Autre (serveur SMTP)",
      h_gmail: "Gmail demande un « mot de passe d'application », différent de votre mot de passe habituel. Activez la validation en deux étapes, créez-le, puis collez-le ci-dessous.",
      h_icloud: "iCloud demande un « mot de passe pour application » : compte Apple, Connexion et sécurité, Mots de passe pour applications.",
      h_ovh: "Utilisez l'adresse et le mot de passe de votre boîte mail OVHcloud.", h_other: "Votre fournisseur indique ces valeurs dans son aide, rubrique SMTP. Le port 587 (STARTTLS) est nécessaire.",
      mail_link: "Créer ce mot de passe", smtp_host: "Serveur SMTP (nom seul)", smtp_port: "Port SMTP", smtp_user: "Adresse e-mail", smtp_password: "Mot de passe",
      smtp_from: "Adresse d'expédition (vide = la même)", secret_stored: "Déjà enregistré. Laissez vide pour le garder.",
      ntfy: "Avancé : notifications par ntfy", ntfy_url: "Adresse du serveur ntfy", ntfy_public: "Adresse ntfy saisie dans l'application du téléphone (si différente)",
      ntfy_token: "Jeton d'accès ntfy (nécessaire : COACH n'envoie sur ntfy qu'avec un jeton)",
      notify_auto: "Envoyer automatiquement les rappels et le mail du dimanche", notify_hour: "Heure d'envoi (0 à 23)",
      notify_after: "Dernier réglage dans COACH : onglet Coach, « Notifications et conseils par mail », pour indiquer l'adresse qui reçoit et envoyer un test.",
      clear_secrets: "Supprimer le jeton ntfy et le mot de passe enregistrés", secrets_cleared: "Jeton et mot de passe supprimés à l'enregistrement.",
      need_mail: "Indiquez votre adresse e-mail et le mot de passe, ou choisissez « Pas d'e-mail ».", need_host: "Indiquez le serveur SMTP.",
      r_ai: "Assistant IA", r_budget: "Budget", r_mail: "E-mail", r_data: "Vos données", r_checked: "clé vérifiée", r_unchecked: "clé non vérifiée", r_month: "{n} € par mois au plus", r_off: "Désactivé",
      next_title: "Ensuite, dans COACH", n1: "Créez votre compte : il reste sur cet ordinateur. Notez le mot de passe, aucun mail ne permet de le retrouver.",
      n2: "Répondez aux questions sur vos sports, vos objectifs et votre santé.", n3: "Générez votre premier plan depuis l'accueil.",
      next: "Continuer", begin: "Commencer", back: "Retour", start: "Démarrer COACH", save: "Enregistrer et redémarrer", cancel: "Annuler",
      saving: "Enregistrement…", starting: "Démarrage du serveur local…", key_cleared: "Clé supprimée. Choisissez « Sans IA » ou saisissez une nouvelle clé.",
      guides: {
        gemini: ["Ouvrez Google AI Studio et connectez-vous avec votre compte Google.", "Acceptez les conditions, puis créez une clé (« Create API key »).", "Copiez la clé et collez-la ci-dessous."],
        anthropic: ["Connectez-vous à la console Claude (un abonnement Claude ne suffit pas, il faut un compte API avec du crédit).", "Cliquez sur « Create key » et donnez-lui un nom, par exemple COACH.", "Copiez la clé tout de suite : elle commence par sk-ant- et ne s'affiche qu'une fois."],
        openai: ["Connectez-vous à la plateforme OpenAI (un abonnement ChatGPT ne suffit pas, il faut un compte API avec du crédit).", "Créez une clé secrète.", "Copiez-la et collez-la ci-dessous."],
        mistral: ["Connectez-vous à la console Mistral et activez la facturation.", "Dans « API Keys », cliquez sur « New key ».", "Copiez la clé : elle ne s'affiche qu'une fois."],
        openrouter: ["Connectez-vous à OpenRouter.", "Créez une clé en fixant une limite de crédit.", "Copiez-la et collez-la ci-dessous."],
        ollama: ["Installez Ollama et laissez-le ouvert.", "Dans un terminal, lancez : ollama pull qwen2.5:7b", "Revenez ici et vérifiez la connexion."]
      }
    },
    en: {
      splash: "Starting COACH…", splash_lead: "The local server is starting, a few seconds on first launch.",
      err_title: "COACH could not start", retry: "Retry", open_settings: "Open settings",
      count: "Step {n} of 4", other: "Français",
      t1: "Welcome to COACH", l1: "Three steps, under five minutes, and your coach is ready.",
      t2: "Your AI assistant", l2: "Optional: COACH builds your plan and nutrition targets without AI. You can change your mind in the settings.",
      t3: "E-mail reminders", l3: "Optional: get the goals for the coming week every Sunday. COACH must be open at sending time.",
      t4: "All set", l4: "Check, then start.",
      settings: "Settings", settings_lead: "COACH restarts its local server; your data is kept.",
      w1: "Everything stays on this computer: your data, your plan, your measurements.",
      w2: "No online account needed to use COACH.",
      w3: "With an AI assistant, you can also chat with the coach and estimate a meal from a photo.",
      p_none: "No AI", d_none: "Plan, nutrition and tracking work. No chat with the coach.",
      d_gemini: "Free tier, with strict limits. All you need is a Google account.", d_anthropic: "Pay per use: about €0.60 a month with light use.",
      d_mistral: "Pay per use: about €0.30 a month with light use.", d_openai: "Pay per use: about €1.65 a month with light use.",
      d_openrouter: "One key for hundreds of models.", d_ollama: "Free and local, no key. Needs a powerful computer.",
      guide_title: "Get your {p} key", guide_ollama: "Install Ollama",
      get_key: "Open the {p} keys page", get_ollama: "Download Ollama",
      key: "Paste your API key here", key_help: "Stored in your system keychain, never in a file. It is not shown again.",
      key_stored: "A key is already stored. Leave empty to keep it, or enter a new one.", clear_key: "Delete the stored key",
      check: "Check the connection", checking: "Checking…",
      c_ok: "Connected: the key works.", c_ok_ollama: "Ollama is responding.",
      c_refused: "{p} refused the key. Copy it again in full, without spaces, and check it comes from this provider.",
      c_offline: "{p} is not responding. Check your internet connection; you can also continue.", c_offline_ollama: "Ollama is not responding. Start it and retry; you can also continue.",
      c_unknown: "{p} responded but did not confirm the key (restricted rights or quota reached). You can continue.",
      url: "Ollama server address", url_help: "Leave empty if Ollama runs on this computer.",
      advanced: "Model and budget", model: "Model (optional)", model_help: "Empty = the model COACH recommends for this provider.",
      budget: "Monthly AI budget (€)", budget_help: "COACH stops calling the AI once this budget is reached in the month. Also set a cap with your provider.",
      need_key: "Paste this provider's key, or choose “No AI”.",
      mail_preset: "Your e-mail service", m_none: "No e-mail", m_other: "Other (SMTP server)",
      h_gmail: "Gmail requires an “app password”, different from your usual password. Turn on 2-Step Verification, create it, then paste it below.",
      h_icloud: "iCloud requires an “app-specific password”: Apple Account, Sign-In and Security, App-Specific Passwords.",
      h_ovh: "Use the address and password of your OVHcloud mailbox.", h_other: "Your provider lists these values in its help pages, under SMTP. Port 587 (STARTTLS) is required.",
      mail_link: "Create this password", smtp_host: "SMTP server (name only)", smtp_port: "SMTP port", smtp_user: "E-mail address", smtp_password: "Password",
      smtp_from: "Sender address (empty = the same)", secret_stored: "Already stored. Leave empty to keep it.",
      ntfy: "Advanced: ntfy notifications", ntfy_url: "ntfy server address", ntfy_public: "ntfy address typed in the phone app (if different)",
      ntfy_token: "ntfy access token (required: COACH only sends to ntfy with a token)",
      notify_auto: "Send reminders and the Sunday e-mail automatically", notify_hour: "Send hour (0 to 23)",
      notify_after: "One last setting in COACH: Coach tab, “Notifications and e-mail advice”, to enter the receiving address and send a test.",
      clear_secrets: "Delete the stored ntfy token and password", secrets_cleared: "Token and password deleted when you save.",
      need_mail: "Enter your e-mail address and password, or choose “No e-mail”.", need_host: "Enter the SMTP server.",
      r_ai: "AI assistant", r_budget: "Budget", r_mail: "E-mail", r_data: "Your data", r_checked: "key checked", r_unchecked: "key not checked", r_month: "€{n} a month at most", r_off: "Off",
      next_title: "Next, in COACH", n1: "Create your account: it stays on this computer. Write the password down, no e-mail can recover it.",
      n2: "Answer the questions about your sports, goals and health.", n3: "Generate your first plan from the home screen.",
      next: "Continue", begin: "Get started", back: "Back", start: "Start COACH", save: "Save and restart", cancel: "Cancel",
      saving: "Saving…", starting: "Starting the local server…", key_cleared: "Key deleted. Choose “No AI” or enter a new key.",
      guides: {
        gemini: ["Open Google AI Studio and sign in with your Google account.", "Accept the terms, then create a key (“Create API key”).", "Copy the key and paste it below."],
        anthropic: ["Sign in to the Claude console (a Claude subscription is not enough, you need an API account with credit).", "Click “Create key” and name it, for example COACH.", "Copy the key right away: it starts with sk-ant- and is shown only once."],
        openai: ["Sign in to the OpenAI platform (a ChatGPT subscription is not enough, you need an API account with credit).", "Create a secret key.", "Copy it and paste it below."],
        mistral: ["Sign in to the Mistral console and turn billing on.", "Under “API Keys”, click “New key”.", "Copy the key: it is shown only once."],
        openrouter: ["Sign in to OpenRouter.", "Create a key with a credit limit.", "Copy it and paste it below."],
        ollama: ["Install Ollama and leave it open.", "In a terminal, run: ollama pull qwen2.5:7b", "Come back here and check the connection."]
      }
    }
  };
  // Pages de création de clé (liste blanche côté Rust) et modèles conseillés (data/llm_providers.yaml).
  var KEY_PAGES = {
    anthropic: "https://platform.claude.com/settings/keys", openai: "https://platform.openai.com/api-keys",
    gemini: "https://aistudio.google.com/apikey", mistral: "https://console.mistral.ai/api-keys",
    openrouter: "https://openrouter.ai/keys", ollama: "https://ollama.com/download"
  };
  var NAMES = { anthropic: "Claude", openai: "OpenAI", gemini: "Gemini", mistral: "Mistral", openrouter: "OpenRouter", ollama: "Ollama" };
  var MODELS = { anthropic: "claude-sonnet-5-5", openai: "gpt-4o", gemini: "gemini-3.8-flash", mistral: "mistral-large-latest", openrouter: "openrouter/auto", ollama: "qwen2.5:7b" };
  // Messageries préréglées : COACH envoie en STARTTLS sur le port 587.
  var MAILS = {
    gmail: { host: "smtp.gmail.com", link: "https://myaccount.google.com/apppasswords" },
    icloud: { host: "smtp.mail.me.com", link: "https://account.apple.com/" },
    ovh: { host: "ssl0.ovh.net" }
  };

  var lang = "fr";
  try { lang = localStorage.getItem("lang") || (navigator.language || "fr").slice(0, 2); } catch (e) { lang = (navigator.language || "fr").slice(0, 2); }
  if (!T[lang]) lang = "en";

  var $ = function (id) { return document.getElementById(id); };
  var state = null, editing = false, step = 1, keyCleared = false, hadKey = false, secretsCleared = false, checked = null, busy = false, ask = 0;

  function tr(k, v) { return T[lang][k].replace(/\{(\w)\}/g, function (_, n) { return v && v[n] !== undefined ? v[n] : ""; }); }
  function provider() { var r = document.querySelector("input[name=provider]:checked"); return r ? r.value : "none"; }
  function show(id) { ["view-splash", "view-error", "view-form"].forEach(function (v) { $(v).hidden = v !== id; }); }
  function tell(id, text, cls) { var m = $(id); m.textContent = text || ""; m.className = "msg" + (cls ? " " + cls : ""); }
  function say(text, cls) { tell("msg", text, cls); }
  function invoke(cmd, args) {
    var t = window.__TAURI__ && window.__TAURI__.core;
    return t ? t.invoke(cmd, args) : Promise.reject("Tauri indisponible");
  }
  function open(url) { invoke("open_external", { url: url }).catch(function (e) { say(String(e), "err"); }); }

  function apply() {
    document.documentElement.lang = lang;
    document.querySelectorAll("[data-i18n]").forEach(function (el) { el.textContent = tr(el.getAttribute("data-i18n")); });
    $("lang").textContent = tr("other");
    $("form-title").textContent = editing ? tr("settings") : tr("t" + step);
    $("form-lead").textContent = editing ? tr("settings_lead") : tr("l" + step);
    $("count").textContent = tr("count", { n: step });
    $("go").textContent = tr(editing ? "save" : step === 1 ? "begin" : step === 4 ? "start" : "next");
    refreshAi(); refreshMail(); recap();
  }

  function layout() {
    document.body.classList.toggle("settings", editing);
    document.querySelectorAll("[data-step]").forEach(function (el) {
      var n = Number(el.getAttribute("data-step"));
      el.hidden = editing ? n !== 2 && n !== 3 : n !== step;
    });
    $("steps").hidden = $("count").hidden = editing;
    [].forEach.call($("steps").children, function (li, i) { li.className = i < step ? "on" : ""; });
    $("back").hidden = editing || step === 1;
    $("cancel").hidden = !(editing && state.running);
    apply();
  }
  function goTo(n) { step = n; say(""); layout(); window.scrollTo(0, 0); $("form-title").focus(); }

  function refreshAi() {
    var p = provider(), ai = p !== "none", local = p === "ollama";
    $("ai-fields").hidden = !ai;
    if (!ai) return;
    $("key-block").hidden = local; $("url-block").hidden = !local;
    $("model").placeholder = MODELS[p];
    $("guide-title").textContent = local ? tr("guide_ollama") : tr("guide_title", { p: NAMES[p] });
    $("get-key").textContent = local ? tr("get_ollama") : tr("get_key", { p: NAMES[p] });
    $("guide").replaceChildren.apply($("guide"), T[lang].guides[p].map(function (t) { var li = document.createElement("li"); li.textContent = t; return li; }));
    showCheck();
    if (local) return;
    invoke("has_key", { provider: p }).then(function (has) {
      if (p !== provider()) return;
      hadKey = has && !keyCleared;
      $("key-stored").hidden = $("clear-key").hidden = !hadKey;
    }).catch(function () { hadKey = false; });
  }
  function showCheck() {
    if (!checked) { tell("check-msg", ""); return; }
    var p = provider(), local = p === "ollama" && T[lang]["c_" + checked + "_ollama"];
    tell("check-msg", tr("c_" + checked + (local ? "_ollama" : ""), { p: NAMES[p] }), checked === "ok" ? "ok" : checked === "refused" ? "err" : "");
  }
  function forget() { checked = null; ask++; showCheck(); say(""); }

  // Vérifie la clé auprès du fournisseur (liste des modèles : gratuit). Renvoie ok, refused, offline ou unknown.
  function check() {
    var p = provider(), mine = ++ask;
    checked = null; tell("check-msg", tr("checking")); $("check-key").disabled = true;
    return invoke("test_key", { provider: p, apiKey: $("api-key").value, baseUrl: p === "ollama" ? $("base-url").value : "" })
      .catch(function (e) { if (mine === ask) say(String(e), "err"); return "unknown"; })
      .then(function (r) {
        $("check-key").disabled = false;
        if (mine !== ask) return "changed";
        checked = r; showCheck(); return r;
      });
  }

  function refreshMail() {
    var m = $("mail-preset").value, preset = MAILS[m];
    $("mail-fields").hidden = !m;
    $("smtp-server").hidden = $("smtp-sender").hidden = m !== "other";
    $("mail-link").hidden = !(preset && preset.link);
    if (m) $("mail-help").textContent = tr("h_" + m);
    $("auto-fields").hidden = !m && !$("ntfy-url").value.trim();
  }
  function mailHost() { var m = $("mail-preset").value; return !m ? "" : MAILS[m] ? MAILS[m].host : $("smtp-host").value.trim(); }

  function recap() {
    if (step !== 4 || !state) return;
    var p = provider(), rows = [[tr("r_ai"), p === "none" ? tr("p_none") : NAMES[p] + (p === "ollama" ? "" : ", " + tr(checked === "ok" ? "r_checked" : "r_unchecked"))]];
    if (p !== "none" && p !== "ollama") rows.push([tr("r_budget"), tr("r_month", { n: budget() })]);
    rows.push([tr("r_mail"), $("mail-preset").value ? $("smtp-user").value.trim() : tr("r_off")], [tr("r_data"), state.data_dir]);
    $("recap").replaceChildren.apply($("recap"), rows.map(function (r) {
      var d = document.createElement("div"), a = document.createElement("dt"), b = document.createElement("dd");
      a.textContent = r[0]; b.textContent = r[1]; d.append(a, b); return d;
    }));
  }
  function budget() { return parseFloat($("budget").value.replace(",", ".")) || 0; }

  function showForm() {
    show("view-form");
    var s = state.settings || {}, n = s.notify || {};
    var radio = document.querySelector('input[name=provider][value="' + (s.provider || "none") + '"]');
    if (radio) radio.checked = true;
    $("model").value = s.model || ""; $("base-url").value = s.base_url || ""; $("budget").value = String(s.budget === undefined ? 5 : s.budget);
    $("ntfy-url").value = n.ntfy_url || ""; $("ntfy-public-url").value = n.ntfy_public_url || "";
    $("smtp-host").value = n.smtp_host || ""; $("smtp-port").value = n.smtp_port || ""; $("smtp-user").value = n.smtp_user || ""; $("smtp-from").value = n.smtp_from || "";
    $("mail-preset").value = !n.smtp_host ? "" : Object.keys(MAILS).filter(function (k) {
      return MAILS[k].host === n.smtp_host && (!n.smtp_port || n.smtp_port === "587") && !n.smtp_from;
    })[0] || "other";
    $("notify-auto").checked = !!n.auto; $("notify-hour").value = n.hour || "";
    $("ntfy-stored").hidden = !state.has_ntfy_token; $("smtp-stored").hidden = !state.has_smtp_password;
    $("clear-secrets").hidden = !(state.has_ntfy_token || state.has_smtp_password);
    $("ntfy-block").open = !!n.ntfy_url;
    layout();
  }

  function launch(restart) {
    show("view-splash");
    invoke("start_app", { restart: !!restart }).catch(function (e) {
      $("error-text").textContent = String(e);
      show("view-error");
    });
  }

  function aiProblem() {
    var p = provider();
    return p !== "none" && p !== "ollama" && !$("api-key").value.trim() && !hadKey ? tr("need_key") : "";
  }
  function mailProblem() {
    if (!$("mail-preset").value) return "";
    if (!mailHost()) return tr("need_host");
    var stored = state.has_smtp_password && !secretsCleared;
    return $("smtp-user").value.trim() && ($("smtp-password").value.trim() || stored) ? "" : tr("need_mail");
  }

  function save() {
    var p = provider(), key = $("api-key").value, m = $("mail-preset").value, other = m === "other";
    say(tr("saving"));
    return invoke("save_settings", {
      input: {
        provider: p, api_key: key, clear_key: keyCleared && !key.trim(), model: p === "none" ? "" : $("model").value, base_url: p === "ollama" ? $("base-url").value : "",
        budget: budget(),
        notify: {
          ntfy_url: $("ntfy-url").value, ntfy_public_url: $("ntfy-public-url").value, smtp_host: mailHost(), smtp_port: other ? $("smtp-port").value : m ? "587" : "",
          smtp_user: m ? $("smtp-user").value : "", smtp_from: other ? $("smtp-from").value : "", auto: $("notify-auto").checked, hour: $("notify-hour").value
        },
        ntfy_token: $("ntfy-token").value, clear_ntfy_token: secretsCleared && !$("ntfy-token").value.trim(),
        // Les mots de passe d'application sont affichés par groupes de quatre lettres : les espaces n'en font pas partie.
        smtp_password: !m ? "" : m === "gmail" ? $("smtp-password").value.replace(/\s+/g, "") : $("smtp-password").value,
        clear_smtp_password: secretsCleared && !(m && $("smtp-password").value.trim())
      }
    }).then(function () {
      $("api-key").value = $("ntfy-token").value = $("smtp-password").value = ""; // les secrets sont dans le trousseau : on ne les garde pas dans la page
      secretsCleared = false;
      launch(true);
    });
  }

  $("lang").addEventListener("click", function () {
    lang = lang === "fr" ? "en" : "fr";
    try { localStorage.setItem("lang", lang); } catch (e) { /* sans stockage : tant pis */ }
    say(""); apply();
  });
  $("providers").addEventListener("change", function () { keyCleared = false; hadKey = false; $("api-key").value = ""; $("model").value = ""; forget(); refreshAi(); });
  $("api-key").addEventListener("input", forget);
  $("base-url").addEventListener("input", forget);
  $("check-key").addEventListener("click", function () { var e = aiProblem(); if (e) { say(e, "err"); } else { say(""); check(); } });
  $("get-key").addEventListener("click", function () { open(KEY_PAGES[provider()]); });
  $("mail-link").addEventListener("click", function () { open(MAILS[$("mail-preset").value].link); });
  $("mail-preset").addEventListener("change", function () { if (this.value) $("notify-auto").checked = true; $("smtp-password").value = ""; say(""); refreshMail(); });
  $("ntfy-url").addEventListener("input", refreshMail);
  $("clear-key").addEventListener("click", function () {
    keyCleared = true; hadKey = false; $("key-stored").hidden = $("clear-key").hidden = true; forget(); say(tr("key_cleared"), "ok");
  });
  $("clear-secrets").addEventListener("click", function () {
    secretsCleared = true; $("ntfy-stored").hidden = $("smtp-stored").hidden = $("clear-secrets").hidden = true; say(tr("secrets_cleared"), "ok");
  });
  $("back").addEventListener("click", function () { if (!busy) goTo(step - 1); });
  $("cancel").addEventListener("click", function () { launch(false); });
  $("retry").addEventListener("click", function () { launch(true); });
  $("to-settings").addEventListener("click", function () { invoke("get_state").then(function (s) { state = s; }).catch(function () {}).then(function () { editing = true; showForm(); }); });

  $("form").addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (busy) return;
    var problem = editing ? aiProblem() || mailProblem() : step === 2 ? aiProblem() : step === 3 ? mailProblem() : "";
    if (problem) { say(problem, "err"); return; }
    say("");
    busy = true; $("go").disabled = true;
    var work;
    if (!editing && step === 2 && provider() !== "none" && checked !== "ok") {
      // Une clé refusée bloque ; un fournisseur injoignable ou indécis laisse passer au second essai, une fois le message lu.
      var seen = checked && checked !== "refused";
      work = seen ? Promise.resolve(goTo(3)) : check().then(function (r) { if (r === "ok") goTo(3); });
    } else if (!editing && step < 4) {
      work = Promise.resolve(goTo(step + 1));
    } else {
      work = save();
    }
    work.catch(function (e) { say(String(e), "err"); }).then(function () { busy = false; $("go").disabled = false; });
  });

  invoke("get_state").then(function (s) {
    state = s;
    editing = !!s.configured && new URLSearchParams(window.location.search).get("settings") === "1";
    apply();
    if (!s.configured || editing) { showForm(); } else { launch(false); }
  }).catch(function (e) { apply(); $("error-text").textContent = String(e); show("view-error"); });
})();
