-- Remove only the disposable synthetic S1/S2 conformance schema.
-- This migration is intended exclusively for AI-Group-W1-Test.
drop schema if exists w1_test cascade;
