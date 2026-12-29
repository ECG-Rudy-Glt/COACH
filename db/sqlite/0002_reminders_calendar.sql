-- Équivalent SQLite de la migration Postgres 0019 : rappels de séance et lien d'agenda privé.
ALTER TABLE notify_prefs ADD COLUMN reminders_enabled INTEGER NOT NULL DEFAULT 0;
ALTER TABLE notify_prefs ADD COLUMN reminder_lead_min INTEGER NOT NULL DEFAULT 45;
ALTER TABLE notify_prefs ADD COLUMN session_times TEXT NOT NULL DEFAULT '{}';
ALTER TABLE notify_prefs ADD COLUMN calendar_token_hash TEXT;
CREATE UNIQUE INDEX notify_prefs_calendar_idx ON notify_prefs (calendar_token_hash) WHERE calendar_token_hash IS NOT NULL;
