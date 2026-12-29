
-- Project: Retail Data Platform Modernization
-- Purpose: Initialize source database schemas.

CREATE SCHEMA IF NOT EXISTS tpch
    AUTHORIZATION postgres;

CREATE SCHEMA IF NOT EXISTS retail_ops
    AUTHORIZATION postgres;

CREATE SCHEMA IF NOT EXISTS dashboard
    AUTHORIZATION postgres;
