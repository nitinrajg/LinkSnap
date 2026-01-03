-- Database initialization script for URL Shortener
-- This script creates the schema for storing URLs and analytics

-- Create the urls table
CREATE TABLE IF NOT EXISTS urls (
    id SERIAL PRIMARY KEY,
    short_code VARCHAR(50) UNIQUE NOT NULL,
    original_url TEXT NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    click_count INTEGER DEFAULT 0,
    last_accessed TIMESTAMP WITH TIME ZONE
);

-- Create index on short_code for fast lookups
CREATE INDEX IF NOT EXISTS idx_short_code ON urls(short_code);

-- Create index on created_at for analytics queries
CREATE INDEX IF NOT EXISTS idx_created_at ON urls(created_at);

-- Insert a test URL for verification
INSERT INTO urls (short_code, original_url) 
VALUES ('test123', 'https://www.example.com') 
ON CONFLICT (short_code) DO NOTHING;
