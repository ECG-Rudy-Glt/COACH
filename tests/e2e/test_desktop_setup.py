"""Parcours de premier lancement de l'application de bureau (desktop/src) : pages réelles, coque Tauri simulée."""
import json
import os
from pathlib import Path

import pytest
from playwright.sync_api import expect

PAGE = (Path(__file__).resolve().parents[2] / "desktop" / "src" / "index.html").as_uri()
MOCK = """(() => {
  const o = %s; window.calls = [];
  window.__TAURI__ = { core: { invoke: async (cmd, args) => {
    window.calls.push([cmd, JSON.parse(JSON.stringify(args || {}))]);
    if (cmd === 'get_state') return Object.assign({ configured: false, settings: null, has_key: false, has_ntfy_token: false, has_smtp_password: false,
      running: false, data_dir: '/home/x/coach', version: '0' }, o.state);
    if (cmd === 'has_key') return !!o.has_key;
    if (cmd === 'test_key') return args.apiKey === 'bonne' ? 'ok' : args.apiKey === 'quota' ? 'unknown' : 'refused';
  } } };
})()"""


@pytest.fixture
def desk(browser):
    pages = []

    def start(query="", locale="fr-FR", width=1180, **opts):
        ctx = browser.new_context(viewport={"width": width, "height": 820}, locale=locale)
        ctx.add_init_script(MOCK % json.dumps(opts))
        pg = ctx.new_page()
        pg.errors = []
        pg.on("pageerror", lambda e: pg.errors.append(str(e)))
        pg.goto(PAGE + query)
        pages.append((ctx, pg))
        return pg

    yield start
    for ctx, pg in pages:
        assert not pg.errors
        ctx.close()


def _calls(pg, cmd):
    return pg.evaluate("(c) => window.calls.filter((x) => x[0] === c).map((x) => x[1])", cmd)


def _shot(pg, name):
    if os.environ.get("SHOTS"):
        pg.screenshot(path=f"{os.environ['SHOTS']}/{name}.png", full_page=True)


def test_full_path_with_a_key_and_gmail(desk):
    pg = desk()
    expect(pg.get_by_role("heading", name="Bienvenue dans COACH")).to_be_visible()
    _shot(pg, "bureau-1")
    pg.get_by_role("button", name="Commencer").click()
    pg.get_by_text("Google Gemini").click()
    expect(pg.get_by_text("Obtenir votre clé Gemini")).to_be_visible()
    pg.get_by_role("button", name="Continuer").click()
    expect(pg.get_by_text("Collez la clé de ce fournisseur")).to_be_visible()
    pg.get_by_role("button", name="Ouvrir la page des clés Gemini").click()
    assert _calls(pg, "open_external") == [{"url": "https://aistudio.google.com/apikey"}]
    key = pg.get_by_label("Collez votre clé d'API ici")
    key.fill("fausse")
    pg.get_by_role("button", name="Continuer").click()
    expect(pg.get_by_text("Clé refusée par Gemini", exact=False)).to_be_visible()
    pg.get_by_role("button", name="Continuer").click()
    expect(key).to_be_visible()  # une clé refusée ne laisse pas passer
    key.fill("bonne")
    pg.get_by_role("button", name="Vérifier la connexion").click()
    expect(pg.get_by_text("la clé fonctionne", exact=False)).to_be_visible()
    _shot(pg, "bureau-2")
    pg.get_by_role("button", name="Continuer").click()
    pg.get_by_label("Votre messagerie").select_option("gmail")
    pg.get_by_role("button", name="Continuer").click()
    expect(pg.get_by_text("Indiquez votre adresse e-mail et le mot de passe", exact=False)).to_be_visible()
    pg.get_by_label("Adresse e-mail").fill("moi@example.org")
    pg.get_by_label("Mot de passe", exact=True).fill("abcd efgh ijkl mnop")
    _shot(pg, "bureau-3")
    pg.get_by_role("button", name="Continuer").click()
    expect(pg.get_by_text("Gemini, clé vérifiée")).to_be_visible()
    _shot(pg, "bureau-4")
    pg.get_by_role("button", name="Démarrer COACH").click()
    expect(pg.get_by_role("heading", name="Démarrage de COACH…")).to_be_visible()
    got = _calls(pg, "save_settings")[0]["input"]
    assert got["provider"] == "gemini" and got["api_key"] == "bonne" and got["budget"] == 5 and got["smtp_password"] == "abcdefghijklmnop"
    assert got["notify"] | {"smtp_host": "smtp.gmail.com", "smtp_port": "587", "smtp_user": "moi@example.org", "auto": True} == got["notify"]
    assert _calls(pg, "start_app") == [{"restart": True}]
    assert pg.evaluate("['api-key', 'smtp-password'].every((i) => document.getElementById(i).value === '')"), "aucun secret ne reste dans la page"


def test_four_clicks_without_ai_or_mail_in_english(desk):
    pg = desk(locale="en-US", width=390)
    for name in ("Get started", "Continue", "Continue", "Start COACH"):
        assert pg.evaluate("document.documentElement.scrollWidth <= innerWidth")
        pg.get_by_role("button", name=name).click()
    expect(pg.get_by_role("heading", name="Starting COACH…")).to_be_visible()
    got = _calls(pg, "save_settings")[0]["input"]
    assert got["provider"] == "none" and got["notify"]["smtp_host"] == "" and not _calls(pg, "test_key")


def test_undecided_check_lets_the_user_continue(desk):
    pg = desk()
    pg.get_by_role("button", name="Commencer").click()
    pg.get_by_text("Mistral AI").click()
    pg.get_by_label("Collez votre clé d'API ici").fill("quota")
    pg.get_by_role("button", name="Continuer").click()
    expect(pg.get_by_text("n'a pas confirmé la clé", exact=False)).to_be_visible()
    pg.get_by_role("button", name="Continuer").click()
    expect(pg.get_by_role("heading", name="Rappels par e-mail")).to_be_visible()
    pg.get_by_role("button", name="Retour").click()
    pg.get_by_text("Sans IA", exact=True).click()
    expect(pg.get_by_label("Collez votre clé d'API ici")).to_be_hidden()


def test_settings_keep_what_is_stored(desk):
    notify = {"smtp_host": "smtp.example.org", "smtp_port": "2525", "smtp_user": "moi@example.org", "smtp_from": "coach@example.org",
              "auto": True, "hour": "7", "ntfy_url": "", "ntfy_public_url": ""}
    pg = desk("?settings=1", has_key=True, state={"configured": True, "running": True, "has_key": True, "has_smtp_password": True,
              "settings": {"provider": "anthropic", "model": "m1", "base_url": "", "budget": 3, "notify": notify}})
    expect(pg.get_by_role("heading", name="Réglages")).to_be_visible()
    expect(pg.get_by_text("Une clé est déjà enregistrée", exact=False)).to_be_visible()
    expect(pg.get_by_label("Serveur SMTP (nom seul)")).to_have_value("smtp.example.org")
    _shot(pg, "bureau-reglages")
    pg.get_by_role("button", name="Enregistrer et redémarrer").click()
    expect(pg.get_by_role("heading", name="Démarrage de COACH…")).to_be_visible()
    got = _calls(pg, "save_settings")[0]["input"]
    assert (got["provider"], got["model"], got["budget"], got["api_key"], got["clear_key"]) == ("anthropic", "m1", 3, "", False)
    assert got["notify"] == notify and got["smtp_password"] == "" and got["clear_smtp_password"] is False
