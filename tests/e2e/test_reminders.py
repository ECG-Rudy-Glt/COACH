"""Rappels, agenda et actions rapides : parcours sur écran de téléphone."""
from datetime import date

from playwright.sync_api import expect

from tests.e2e.conftest import tab


def _today_session(page):
    """Ajoute au plan une séance prévue aujourd'hui (déplacement par l'API) et renvoie son identifiant."""
    return page.evaluate("""async (today) => {
      const me = await (await fetch('/auth/me')).json();
      const j = (m, p, b) => fetch(p, { method: m, headers: { 'Content-Type': 'application/json' }, body: b && JSON.stringify(b) });
      let plan = await (await j('GET', `/users/${me.id}/plan?weeks=4`)).json();
      let s = plan.sessions.find((x) => x.status === 'planned' && x.short_available);
      if (!s) {
        await j('POST', `/users/${me.id}/plan/generate`, {});
        plan = await (await j('GET', `/users/${me.id}/plan?weeks=4`)).json();
        s = plan.sessions.find((x) => x.status === 'planned' && x.short_available);
      }
      await j('PATCH', `/users/${me.id}/plan/sessions/${s.id}/move`, { day: today, time: '07:30' });
      return s.id;
    }""", date.today().isoformat())


def test_notification_link_opens_the_session_with_quick_actions(logged):
    sid = _today_session(logged)
    logged.goto(f"/?session={sid}")
    expect(logged.get_by_role("button", name="Décaler")).to_be_visible()
    expect(logged.get_by_text("07:30")).to_be_visible()
    logged.get_by_role("button", name="Version 20 min").click()
    expect(logged.get_by_text("20 min", exact=True).first).to_be_visible()
    logged.get_by_role("button", name="Version complète").click()
    expect(logged.get_by_role("button", name="Version 20 min")).to_be_visible()
    logged.goto(f"/?session={sid}&do=move")
    expect(logged.get_by_role("dialog")).to_be_visible()
    logged.get_by_label("Heure pour cette séance").fill("18:15")
    logged.get_by_role("button", name="Garder ce jour, changer l'heure").click()
    expect(logged.get_by_text("18:15").first).to_be_visible()


def test_times_and_calendar_link(logged):
    tab(logged, "Coach")
    logged.get_by_role("button", name="Notifications et conseils par mail").click()
    logged.get_by_label("Lundi", exact=False).first.fill("07:00")
    logged.get_by_role("button", name="Enregistrer les rappels").click()
    expect(logged.get_by_text("Heures enregistrées, rappels coupés")).to_be_visible()
    logged.get_by_role("button", name="Créer mon lien d'agenda").click()
    link = logged.get_by_label("Lien d'agenda").input_value()
    assert "BEGIN:VCALENDAR" in logged.request.get(link).text()
    logged.get_by_role("button", name="Supprimer le lien").click()
    expect(logged.get_by_role("button", name="Créer mon lien d'agenda")).to_be_visible()
    assert logged.request.get(link).status == 404
    assert logged.evaluate("document.documentElement.scrollWidth <= innerWidth")
