/*
===============================================================================
RETAIL DATA PLATFORM MODERNIZATION
Azure SQL constraints
Target database: retail_modernized
Target schema: retail
===============================================================================
*/

ALTER TABLE [retail].[part]
ADD CONSTRAINT [pk_part] PRIMARY KEY ([p_partkey]);
GO

ALTER TABLE [retail].[region]
ADD CONSTRAINT [pk_region] PRIMARY KEY ([r_regionkey]);
GO

ALTER TABLE [retail].[nation]
ADD CONSTRAINT [pk_nation] PRIMARY KEY ([n_nationkey]);
GO

ALTER TABLE [retail].[customer]
ADD CONSTRAINT [pk_customer] PRIMARY KEY ([c_custkey]);
GO

ALTER TABLE [retail].[supplier]
ADD CONSTRAINT [pk_supplier] PRIMARY KEY ([s_suppkey]);
GO

ALTER TABLE [retail].[orders]
ADD CONSTRAINT [pk_orders] PRIMARY KEY ([o_orderkey]);
GO

ALTER TABLE [retail].[partsupp]
ADD CONSTRAINT [pk_partsupp] PRIMARY KEY ([ps_partkey], [ps_suppkey]);
GO

ALTER TABLE [retail].[lineitem]
ADD CONSTRAINT [pk_lineitem] PRIMARY KEY ([l_orderkey], [l_linenumber]);
GO

ALTER TABLE [retail].[part]
ADD CONSTRAINT [df_part_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[region]
ADD CONSTRAINT [df_region_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[nation]
ADD CONSTRAINT [df_nation_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[customer]
ADD CONSTRAINT [df_customer_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[supplier]
ADD CONSTRAINT [df_supplier_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[orders]
ADD CONSTRAINT [df_orders_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[partsupp]
ADD CONSTRAINT [df_partsupp_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[lineitem]
ADD CONSTRAINT [df_lineitem_is_deleted] DEFAULT 0 FOR [is_deleted];
GO

ALTER TABLE [retail].[nation]
ADD CONSTRAINT [fk_nation_region] FOREIGN KEY ([n_regionkey]) REFERENCES [retail].[region] ([r_regionkey]);
GO

ALTER TABLE [retail].[customer]
ADD CONSTRAINT [fk_customer_nation] FOREIGN KEY ([c_nationkey]) REFERENCES [retail].[nation] ([n_nationkey]);
GO

ALTER TABLE [retail].[supplier]
ADD CONSTRAINT [fk_supplier_nation] FOREIGN KEY ([s_nationkey]) REFERENCES [retail].[nation] ([n_nationkey]);
GO

ALTER TABLE [retail].[orders]
ADD CONSTRAINT [fk_orders_customer] FOREIGN KEY ([o_custkey]) REFERENCES [retail].[customer] ([c_custkey]);
GO

ALTER TABLE [retail].[partsupp]
ADD CONSTRAINT [fk_partsupp_part] FOREIGN KEY ([ps_partkey]) REFERENCES [retail].[part] ([p_partkey]);
GO

ALTER TABLE [retail].[partsupp]
ADD CONSTRAINT [fk_partsupp_supplier] FOREIGN KEY ([ps_suppkey]) REFERENCES [retail].[supplier] ([s_suppkey]);
GO

ALTER TABLE [retail].[lineitem]
ADD CONSTRAINT [fk_lineitem_orders] FOREIGN KEY ([l_orderkey]) REFERENCES [retail].[orders] ([o_orderkey]);
GO

ALTER TABLE [retail].[lineitem]
ADD CONSTRAINT [fk_lineitem_partsupp] FOREIGN KEY ([l_partkey], [l_suppkey]) REFERENCES [retail].[partsupp] ([ps_partkey], [ps_suppkey]);
GO

ALTER TABLE [retail].[lineitem]
ADD CONSTRAINT [fk_lineitem_part] FOREIGN KEY ([l_partkey]) REFERENCES [retail].[part] ([p_partkey]);
GO
