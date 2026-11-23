PRAGMA foreign_keys = ON;
CREATE TABLE IF NOT EXISTS festivals (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
  city TEXT NOT NULL, start_date TEXT NOT NULL, end_date TEXT NOT NULL, description TEXT NOT NULL,
  CHECK(end_date >= start_date)
);
CREATE TABLE IF NOT EXISTS venues (
  id INTEGER PRIMARY KEY, name TEXT NOT NULL, slug TEXT NOT NULL UNIQUE,
  capacity INTEGER NOT NULL CHECK(capacity > 0), address TEXT NOT NULL, description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS events (
  id INTEGER PRIMARY KEY, festival_id INTEGER NOT NULL REFERENCES festivals(id) ON DELETE RESTRICT,
  title TEXT NOT NULL, kind TEXT NOT NULL, expected_guests INTEGER NOT NULL CHECK(expected_guests > 0),
  description TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS slots (
  id INTEGER PRIMARY KEY, event_id INTEGER NOT NULL REFERENCES events(id) ON DELETE RESTRICT,
  venue_id INTEGER NOT NULL REFERENCES venues(id) ON DELETE RESTRICT,
  start TEXT NOT NULL, end TEXT NOT NULL, status TEXT NOT NULL DEFAULT 'ACTIVE',
  CHECK(end > start), CHECK(status IN ('ACTIVE', 'CANCELLED', 'COMPLETED'))
);
CREATE INDEX IF NOT EXISTS slots_venue_time ON slots(venue_id, start, end);
