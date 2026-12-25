-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Tables: region, nation

CREATE TABLE tpch.region (
    r_regionkey INTEGER NOT NULL,
    r_name      CHAR(25) NOT NULL,
    r_comment   VARCHAR(152)
);

ALTER TABLE tpch.region
    ADD CONSTRAINT pk_region
    PRIMARY KEY (r_regionkey);


CREATE TABLE tpch.nation (
    n_nationkey INTEGER NOT NULL,
    n_name      CHAR(25) NOT NULL,
    n_regionkey INTEGER NOT NULL,
    n_comment   CHAR(152)
);

ALTER TABLE tpch.nation 
    ADD CONSTRAINT pk_nation
    PRIMARY KEY (n_nationkey);

ALTER TABLE tpch.nation 
    ADD CONSTRAINT fk_nation_region
    FOREIGN KEY (n_regionkey)
    REFERENCES tpch.region (r_regionkey);