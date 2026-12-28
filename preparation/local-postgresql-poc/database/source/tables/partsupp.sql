
-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: partsupp

CREATE TABLE tpch.partsupp (
    ps_partkey   INTEGER NOT NULL,
    ps_suppkey   INTEGER NOT NULL,
    ps_availqty  INTEGER NOT NULL,
    ps_supplycost DECIMAL(15,2) NOT NULL,
    ps_comment   VARCHAR(199) NOT NULL
);

ALTER TABLE tpch.partsupp
    ADD CONSTRAINT pk_partsupp
    PRIMARY KEY (ps_partkey, ps_suppkey);

ALTER TABLE tpch.partsupp
    ADD CONSTRAINT fk_partsupp_part
    FOREIGN KEY (ps_partkey)
    REFERENCES tpch.part (p_partkey);

ALTER TABLE tpch.partsupp
    ADD CONSTRAINT fk_partsupp_supplier
    FOREIGN KEY (ps_suppkey)
    REFERENCES tpch.supplier (s_suppkey);
