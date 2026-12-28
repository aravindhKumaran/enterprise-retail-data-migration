
-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: lineitem

CREATE TABLE tpch.lineitem (
    l_orderkey      INTEGER NOT NULL,
    l_partkey       INTEGER NOT NULL,
    l_suppkey       INTEGER NOT NULL,
    l_linenumber    INTEGER NOT NULL,
    l_quantity      DECIMAL(15,2) NOT NULL,
    l_extendedprice DECIMAL(15,2) NOT NULL,
    l_discount      DECIMAL(15,2) NOT NULL,
    l_tax           DECIMAL(15,2) NOT NULL,
    l_returnflag    CHAR(1) NOT NULL,
    l_linestatus    CHAR(1) NOT NULL,
    l_shipdate      DATE NOT NULL,
    l_commitdate    DATE NOT NULL,
    l_receiptdate   DATE NOT NULL,
    l_shipinstruct  CHAR(25) NOT NULL,
    l_shipmode      CHAR(10) NOT NULL,
    l_comment       VARCHAR(44) NOT NULL
);

ALTER TABLE tpch.lineitem
    ADD CONSTRAINT pk_lineitem
    PRIMARY KEY (l_orderkey, l_linenumber);

ALTER TABLE tpch.lineitem
    ADD CONSTRAINT fk_lineitem_orders
    FOREIGN KEY (l_orderkey)
    REFERENCES tpch.orders (o_orderkey);

ALTER TABLE tpch.lineitem
    ADD CONSTRAINT fk_lineitem_part
    FOREIGN KEY (l_partkey)
    REFERENCES tpch.part (p_partkey);

ALTER TABLE tpch.lineitem
    ADD CONSTRAINT fk_lineitem_partsupp
    FOREIGN KEY (l_partkey, l_suppkey)
    REFERENCES tpch.partsupp (ps_partkey, ps_suppkey);
