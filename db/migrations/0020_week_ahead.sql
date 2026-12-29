-- Rappel la veille (heure choisie) et préparation automatique de la semaine suivante le dimanche.
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS evening_enabled BOOLEAN NOT NULL DEFAULT false;
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS evening_time TEXT NOT NULL DEFAULT '20:00';
ALTER TABLE notify_prefs ADD COLUMN IF NOT EXISTS auto_week BOOLEAN NOT NULL DEFAULT false;
