
-- Project: Retail Data Platform Modernization
-- Source model: TPC-H
-- Table: orders

CREATE TABLE tpch.orders (
    o_orderkey      INTEGER NOT NULL,
    o_custkey       INTEGER NOT NULL,
    o_orderstatus   CHAR(1) NOT NULL,
    o_totalprice    DECIMAL(15,2) NOT NULL,
    o_orderdate     DATE NOT NULL,
    o_orderpriority CHAR(15) NOT NULL,
    o_clerk         CHAR(15) NOT NULL,
    o_shippriority  INTEGER NOT NULL,
    o_comment       VARCHAR(79) NOT NULL
);

ALTER TABLE tpch.orders
    ADD CONSTRAINT pk_orders
    PRIMARY KEY (o_orderkey);

ALTER TABLE tpch.orders
    ADD CONSTRAINT fk_orders_customer
    FOREIGN KEY (o_custkey)
    REFERENCES tpch.customer (c_custkey);
