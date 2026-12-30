--
-- PostgreSQL database dump
--

\restrict 8Y4VLzLYheuAy8KI9A528aNa66ZNtukIycAoxBJxuxx2CXDnFOcjbJiyWEEn9Nd

-- Dumped from database version 19.0
-- Dumped by pg_dump version 19.0

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

--
-- Name: tpch; Type: SCHEMA; Schema: -; Owner: -
--

CREATE SCHEMA tpch;


SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: customer; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.customer (
    c_custkey integer NOT NULL,
    c_name character varying(25) NOT NULL,
    c_address character varying(40) NOT NULL,
    c_nationkey integer NOT NULL,
    c_phone character(15) NOT NULL,
    c_acctbal numeric(15,2) NOT NULL,
    c_mktsegment character(10) NOT NULL,
    c_comment character varying(117) NOT NULL
);


--
-- Name: lineitem; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.lineitem (
    l_orderkey integer NOT NULL,
    l_partkey integer NOT NULL,
    l_suppkey integer NOT NULL,
    l_linenumber integer NOT NULL,
    l_quantity numeric(15,2) NOT NULL,
    l_extendedprice numeric(15,2) NOT NULL,
    l_discount numeric(15,2) NOT NULL,
    l_tax numeric(15,2) NOT NULL,
    l_returnflag character(1) NOT NULL,
    l_linestatus character(1) NOT NULL,
    l_shipdate date NOT NULL,
    l_commitdate date NOT NULL,
    l_receiptdate date NOT NULL,
    l_shipinstruct character(25) NOT NULL,
    l_shipmode character(10) NOT NULL,
    l_comment character varying(44) NOT NULL
);


--
-- Name: nation; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.nation (
    n_nationkey integer NOT NULL,
    n_name character(25) NOT NULL,
    n_regionkey integer NOT NULL,
    n_comment character varying(152)
);


--
-- Name: orders; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.orders (
    o_orderkey integer NOT NULL,
    o_custkey integer NOT NULL,
    o_orderstatus character(1) NOT NULL,
    o_totalprice numeric(15,2) NOT NULL,
    o_orderdate date NOT NULL,
    o_orderpriority character(15) NOT NULL,
    o_clerk character(15) NOT NULL,
    o_shippriority integer NOT NULL,
    o_comment character varying(79) NOT NULL
);


--
-- Name: region; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.region (
    r_regionkey integer NOT NULL,
    r_name character(25) NOT NULL,
    r_comment character varying(152)
);


--
-- Name: part; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.part (
    p_partkey integer NOT NULL,
    p_name character varying(55) NOT NULL,
    p_mfgr character(25) NOT NULL,
    p_brand character(10) NOT NULL,
    p_type character varying(25) NOT NULL,
    p_size integer NOT NULL,
    p_container character(10) NOT NULL,
    p_retailprice numeric(15,2) NOT NULL,
    p_comment character varying(23) NOT NULL
);


--
-- Name: partsupp; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.partsupp (
    ps_partkey integer NOT NULL,
    ps_suppkey integer NOT NULL,
    ps_availqty integer NOT NULL,
    ps_supplycost numeric(15,2) NOT NULL,
    ps_comment character varying(199) NOT NULL
);


--
-- Name: supplier; Type: TABLE; Schema: tpch; Owner: -
--

CREATE TABLE tpch.supplier (
    s_suppkey integer NOT NULL,
    s_name character(25) NOT NULL,
    s_address character varying(40) NOT NULL,
    s_nationkey integer NOT NULL,
    s_phone character(15) NOT NULL,
    s_acctbal numeric(15,2) NOT NULL,
    s_comment character varying(101) NOT NULL
);


--
-- Name: customer pk_customer; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.customer
    ADD CONSTRAINT pk_customer PRIMARY KEY (c_custkey);


--
-- Name: lineitem pk_lineitem; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.lineitem
    ADD CONSTRAINT pk_lineitem PRIMARY KEY (l_orderkey, l_linenumber);


--
-- Name: nation pk_nation; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.nation
    ADD CONSTRAINT pk_nation PRIMARY KEY (n_nationkey);


--
-- Name: orders pk_orders; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.orders
    ADD CONSTRAINT pk_orders PRIMARY KEY (o_orderkey);


--
-- Name: part pk_part; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.part
    ADD CONSTRAINT pk_part PRIMARY KEY (p_partkey);


--
-- Name: partsupp pk_partsupp; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.partsupp
    ADD CONSTRAINT pk_partsupp PRIMARY KEY (ps_partkey, ps_suppkey);


--
-- Name: region pk_region; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.region
    ADD CONSTRAINT pk_region PRIMARY KEY (r_regionkey);


--
-- Name: supplier pk_supplier; Type: CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.supplier
    ADD CONSTRAINT pk_supplier PRIMARY KEY (s_suppkey);


--
-- Name: customer fk_customer_nation; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.customer
    ADD CONSTRAINT fk_customer_nation FOREIGN KEY (c_nationkey) REFERENCES tpch.nation(n_nationkey);


--
-- Name: lineitem fk_lineitem_orders; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.lineitem
    ADD CONSTRAINT fk_lineitem_orders FOREIGN KEY (l_orderkey) REFERENCES tpch.orders(o_orderkey);


--
-- Name: lineitem fk_lineitem_part; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.lineitem
    ADD CONSTRAINT fk_lineitem_part FOREIGN KEY (l_partkey) REFERENCES tpch.part(p_partkey);


--
-- Name: lineitem fk_lineitem_partsupp; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.lineitem
    ADD CONSTRAINT fk_lineitem_partsupp FOREIGN KEY (l_partkey, l_suppkey) REFERENCES tpch.partsupp(ps_partkey, ps_suppkey);


--
-- Name: nation fk_nation_region; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.nation
    ADD CONSTRAINT fk_nation_region FOREIGN KEY (n_regionkey) REFERENCES tpch.region(r_regionkey);


--
-- Name: orders fk_orders_customer; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.orders
    ADD CONSTRAINT fk_orders_customer FOREIGN KEY (o_custkey) REFERENCES tpch.customer(c_custkey);


--
-- Name: partsupp fk_partsupp_part; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.partsupp
    ADD CONSTRAINT fk_partsupp_part FOREIGN KEY (ps_partkey) REFERENCES tpch.part(p_partkey);


--
-- Name: partsupp fk_partsupp_supplier; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.partsupp
    ADD CONSTRAINT fk_partsupp_supplier FOREIGN KEY (ps_suppkey) REFERENCES tpch.supplier(s_suppkey);


--
-- Name: supplier fk_supplier_nation; Type: FK CONSTRAINT; Schema: tpch; Owner: -
--

ALTER TABLE ONLY tpch.supplier
    ADD CONSTRAINT fk_supplier_nation FOREIGN KEY (s_nationkey) REFERENCES tpch.nation(n_nationkey);


--
-- PostgreSQL database dump complete
--

\unrestrict 8Y4VLzLYheuAy8KI9A528aNa66ZNtukIycAoxBJxuxx2CXDnFOcjbJiyWEEn9Nd

