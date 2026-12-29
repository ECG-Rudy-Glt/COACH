-- Rappels de séance (heure par jour de la semaine, délai) et lien d'agenda privé (seule l'empreinte du jeton est conservée).
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS reminders_enabled BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS reminder_lead_min INT NOT NULL DEFAULT 45;
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS session_times JSONB NOT NULL DEFAULT '{}';
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS calendar_token_hash TEXT;
CREATE UNIQUE INDEX IF NOT EXISTS notify_prefs_calendar_idx ON notify_prefs (calendar_token_hash) WHERE calendar_token_hash IS NOT NULL;
