-- Se ejecuta una sola vez, al crear el volumen. El modelo en estrella llega en la Fase 4.
CREATE EXTENSION IF NOT EXISTS postgis;
CREATE SCHEMA IF NOT EXISTS staging;  -- carga cruda tipada, sin reglas de negocio
CREATE SCHEMA IF NOT EXISTS core;     -- modelo dimensional (dimensiones + hechos)
CREATE SCHEMA IF NOT EXISTS mart;     -- vistas para el Mirador Climático y SIG
