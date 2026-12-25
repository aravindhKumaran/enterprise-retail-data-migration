
-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: customer

CREATE TABLE tpch.customer (
    c_custkey    INTEGER NOT NULL,
    c_name       VARCHAR(25) NOT NULL,
    c_address    VARCHAR(40) NOT NULL,
    c_nationkey  INTEGER NOT NULL,
    c_phone      CHAR(15) NOT NULL,
    c_acctbal    DECIMAL(15,2) NOT NULL,
    c_mktsegment CHAR(10) NOT NULL,
    c_comment    VARCHAR(117) NOT NULL
);

ALTER TABLE tpch.customer
    ADD CONSTRAINT pk_customer
    PRIMARY KEY (c_custkey);

ALTER TABLE tpch.customer
    ADD CONSTRAINT fk_customer_nation
    FOREIGN KEY (c_nationkey)
    REFERENCES tpch.nation (n_nationkey);
