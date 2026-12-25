-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: region

CREATE TABLE tpch.region (
    r_regionkey INTEGER NOT NULL,
    r_name      CHAR(25) NOT NULL,
    r_comment   VARCHAR(152)
);

ALTER TABLE tpch.region
    ADD CONSTRAINT pk_region
    PRIMARY KEY (r_regionkey);
