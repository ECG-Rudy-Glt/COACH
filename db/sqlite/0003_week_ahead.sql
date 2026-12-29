-- Équivalent SQLite de la migration Postgres 0020 : rappel la veille et préparation automatique de la semaine suivante.
ALTER TABLE notify_prefs ADD COLUMN evening_enabled INTEGER NOT NULL DEFAULT 0;
ALTER TABLE notify_prefs ADD COLUMN evening_time TEXT NOT NULL DEFAULT '20:00';
ALTER TABLE notify_prefs ADD COLUMN auto_week INTEGER NOT NULL DEFAULT 0;
