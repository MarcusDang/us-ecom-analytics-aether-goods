# Fabric notebook source

# METADATA ********************

# META {
# META   "kernel_info": {
# META     "name": "synapse_pyspark"
# META   },
# META   "dependencies": {
# META     "lakehouse": {
# META       "default_lakehouse": "1a91345d-9875-4e40-a47f-bbadc78a9ab6",
# META       "default_lakehouse_name": "lh_ecommerce",
# META       "default_lakehouse_workspace_id": "99e7e2b0-6616-49b0-b258-2c0ed80bf4b3",
# META       "known_lakehouses": [
# META         {
# META           "id": "1a91345d-9875-4e40-a47f-bbadc78a9ab6"
# META         }
# META       ]
# META     },
# META     "warehouse": {
# META       "default_warehouse": "0b64c25a-7399-4bec-9799-d9c4a54176d7",
# META       "known_warehouses": [
# META         {
# META           "id": "0b64c25a-7399-4bec-9799-d9c4a54176d7",
# META           "type": "Lakewarehouse"
# META         }
# META       ]
# META     }
# META   }
# META }

# CELL ********************

!pip install deltalake

# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }

# CELL ********************

# MAGIC %%tsql -artifact Your_Warehouse_Name -type Warehouse
# MAGIC 
# MAGIC -- Drop the table if it already exists, then create it from your Lakehouse table
# MAGIC # DROP TABLE IF EXISTS dbo.final_orders;
# MAGIC 
# MAGIC CREATE TABLE dbo.final_orders AS
# MAGIC SELECT * FROM Your_Lakehouse_Name.dbo.staging_orders;


# METADATA ********************

# META {
# META   "language": "python",
# META   "language_group": "synapse_pyspark"
# META }
