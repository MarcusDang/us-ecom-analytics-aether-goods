[DefaultOutputDestinationSettings = [DestinationDefinition = [Kind = "Reference", QueryName = "DefaultDestination", IsNewTarget = true], UpdateMethod = [Kind = "Append"], DestinationTypeSettings = [Kind = "Table"]], StagingDefinition = [Kind = "FastCopy"]]
section Section1;
shared DefaultDestination = let
  Source = Fabric.Warehouse([HierarchicalNavigation = true, CreateNavigationProperties = false]),
  #"Navigation 1" = Source{[workspaceId = "."]}[Data],
  #"Navigation 2" = #"Navigation 1"{[displayName = "wh_ecommerce"]}[Data],
  #"Navigation 3" = #"Navigation 2"{[Schema = "raw"]}[Data]
in
  #"Navigation 3";
[BindToDefaultDestination = true]
shared #"raw_shopify_order_lines parquet" = let
  Source = Lakehouse.Contents(null),
  Navigation = Source{[workspaceId = "99e7e2b0-6616-49b0-b258-2c0ed80bf4b3"]}[Data],
  #"Navigation 1" = Navigation{[lakehouseId = "1a91345d-9875-4e40-a47f-bbadc78a9ab6"]}[Data],
  #"Navigation 2" = #"Navigation 1"{[Id = "Files", ItemKind = "Folder"]}[Data],
  #"Navigation 3" = #"Navigation 2"{[Name = "raw_shopify_order_lines.parquet"]}[Content],
  #"Imported Parquet" = Parquet.Document(#"Navigation 3")
in
  #"Imported Parquet";
