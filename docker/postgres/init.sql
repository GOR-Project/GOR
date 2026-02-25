-- =========================
-- Extensions (기본 postgres DB)
-- =========================
CREATE EXTENSION IF NOT EXISTS vector;

-- =========================
-- Databases
-- =========================
CREATE DATABASE citydata;
CREATE DATABASE airflow;

GRANT ALL PRIVILEGES ON DATABASE citydata TO myuser;
GRANT ALL PRIVILEGES ON DATABASE airflow TO myuser;

-- =========================
-- citydata 스키마
-- =========================
\c citydata;
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS prediction_error_event (
  place_name TEXT NOT NULL,
  base_time TIMESTAMP NOT NULL,
  target_time TIMESTAMP NOT NULL,
  horizon INT NOT NULL,
  predicted_population DOUBLE PRECISION,
  actual_population DOUBLE PRECISION,
  error_rate DOUBLE PRECISION,
  weekday INT,
  base_hour INT,
  created_at TIMESTAMP DEFAULT now(),
  UNIQUE (place_name, base_time, horizon)
);

CREATE TABLE IF NOT EXISTS prediction_error_stats_hourly (
  place_name TEXT NOT NULL,
  weekday INT NOT NULL,
  base_hour INT NOT NULL,
  horizon INT NOT NULL,
  avg_error_rate DOUBLE PRECISION,
  sample_count INT,
  updated_at TIMESTAMP DEFAULT now()
);
