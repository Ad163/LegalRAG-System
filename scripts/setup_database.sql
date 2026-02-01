-- Setup script for LegalRAG database
-- Run this with: psql -U postgres -f scripts/setup_database.sql

-- Create database
CREATE DATABASE legalrag;

-- Connect to the database
\c legalrag

-- Enable pgvector extension
CREATE EXTENSION IF NOT EXISTS vector;

-- Verify extension is installed
SELECT * FROM pg_extension WHERE extname = 'vector';
