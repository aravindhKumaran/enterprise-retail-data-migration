
-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: part

CREATE TABLE tpch.part (
    p_partkey     INTEGER NOT NULL,
    p_name        VARCHAR(55) NOT NULL,
    p_mfgr        CHAR(25) NOT NULL,
    p_brand       CHAR(10) NOT NULL,
    p_type        VARCHAR(25) NOT NULL,
    p_size        INTEGER NOT NULL,
    p_container   CHAR(10) NOT NULL,
    p_retailprice DECIMAL(15,2) NOT NULL,
    p_comment     VARCHAR(23) NOT NULL
);

ALTER TABLE tpch.part
    ADD CONSTRAINT pk_part
    PRIMARY KEY (p_partkey);
