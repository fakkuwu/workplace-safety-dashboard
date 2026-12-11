-- Use only the dedicated demonstration schema. Run inside one transaction.
CREATE SCHEMA IF NOT EXISTS safety_demo;
SET LOCAL search_path = safety_demo, public;
DROP TABLE IF EXISTS incidents, calendar, sites, categories, severities, quality, raw;
CREATE TABLE raw (line bigint GENERATED ALWAYS AS IDENTITY, id text NOT NULL,
 day date NOT NULL, site text, kind text, severity text, minutes numeric);
