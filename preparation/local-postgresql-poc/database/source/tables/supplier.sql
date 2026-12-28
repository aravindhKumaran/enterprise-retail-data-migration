
-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: supplier

CREATE TABLE tpch.supplier (
    s_suppkey   INTEGER NOT NULL,
    s_name      CHAR(25) NOT NULL,
    s_address   VARCHAR(40) NOT NULL,
    s_nationkey INTEGER NOT NULL,
    s_phone     CHAR(15) NOT NULL,
    s_acctbal   DECIMAL(15,2) NOT NULL,
    s_comment   VARCHAR(101) NOT NULL
);

ALTER TABLE tpch.supplier
    ADD CONSTRAINT pk_supplier
    PRIMARY KEY (s_suppkey);

ALTER TABLE tpch.supplier
    ADD CONSTRAINT fk_supplier_nation
    FOREIGN KEY (s_nationkey)
    REFERENCES tpch.nation (n_nationkey);
