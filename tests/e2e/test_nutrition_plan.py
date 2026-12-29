"""Plan nutritionnel de la semaine, rappel la veille : parcours sur écran de téléphone."""
import os

from playwright.sync_api import expect

from tests.e2e.conftest import tab


def _shot(page, name):
    if os.environ.get("SHOTS"):
        page.screenshot(path=f"{os.environ['SHOTS']}/{name}.png", full_page=True)


def test_weekly_plan_shows_meals_shopping_and_guidelines(logged):
    tab(logged, "Nutrition")
    logged.get_by_role("button", name="Plan de la semaine : repas, courses et repères").click()
    expect(logged.get_by_role("heading", name="Plan nutritionnel")).to_be_visible()
    days = logged.get_by_role("group", name="Jour du plan").get_by_role("button")
    expect(days).to_have_count(7)
    shown = logged.locator("main")
    first = shown.inner_text()
    days.nth(6).click()
    expect(days.nth(6)).to_have_attribute("aria-pressed", "true")
    assert shown.inner_text() != first
    _shot(logged, "plan")
    for s in logged.locator("details > summary").all():
        s.click()
    expect(logged.get_by_text("Poisson deux fois par semaine", exact=False)).to_be_visible()
    assert logged.evaluate("document.documentElement.scrollWidth <= innerWidth")
    _shot(logged, "plan-ouvert")
    logged.get_by_role("button", name="Semaine suivante").click()
    expect(days).to_have_count(7)
    logged.get_by_role("button", name="Retour").click()
    expect(logged.get_by_role("button", name="Ajouter un repas")).to_be_visible()


def test_evening_reminder_needs_notifications_and_auto_week_is_saved(logged):
    tab(logged, "Coach")
    logged.get_by_role("button", name="Notifications et conseils par mail").click()
    logged.get_by_label("Me prévenir la veille, avec le type de séance").check()
    logged.get_by_label("Heure du rappel la veille").fill("21:15")
    logged.get_by_label("Préparer la semaine suivante chaque dimanche si elle est vide").check()
    _shot(logged, "rappels")
    save = logged.get_by_role("button", name="Enregistrer les rappels")
    save.click()
    expect(logged.get_by_text("Activez d'abord les notifications sur cet appareil", exact=False)).to_be_visible()
    logged.get_by_label("Me prévenir la veille, avec le type de séance").uncheck()
    save.click()
    expect(logged.get_by_text("Heures enregistrées, rappels coupés")).to_be_visible()
    tab(logged, "Accueil")
    tab(logged, "Coach")
    logged.get_by_role("button", name="Notifications et conseils par mail").click()
    expect(logged.get_by_label("Préparer la semaine suivante chaque dimanche si elle est vide")).to_be_checked()
    expect(logged.get_by_label("Heure du rappel la veille")).to_have_value("21:15")
    assert logged.evaluate("document.documentElement.scrollWidth <= innerWidth")
