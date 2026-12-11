section Safety;

shared Sites = let
    Source = PostgreSQL.Database("localhost:5432", "postgres"),
    Data = Source{[Schema="safety_demo",Item="sites"]}[Data],
    TypedColumns = Table.TransformColumnTypes(Data, {{"site_id", Int64.Type}, {"site", Text.Type}, {"latitude", Number.Type}, {"longitude", Number.Type}})
in
    TypedColumns;

shared Calendar = let
    Source = PostgreSQL.Database("localhost:5432", "postgres"),
    Data = Source{[Schema="safety_demo",Item="calendar"]}[Data],
    TypedColumns = Table.TransformColumnTypes(Data, {{"day", DateTime.Type}, {"month", Text.Type}, {"year", Int64.Type}})
in
    TypedColumns;

shared Categories = let
    Source = PostgreSQL.Database("localhost:5432", "postgres"),
    Data = Source{[Schema="safety_demo",Item="categories"]}[Data],
    TypedColumns = Table.TransformColumnTypes(Data, {{"type_id", Int64.Type}, {"category", Text.Type}})
in
    TypedColumns;

shared Severities = let
    Source = PostgreSQL.Database("localhost:5432", "postgres"),
    Data = Source{[Schema="safety_demo",Item="severities"]}[Data],
    TypedColumns = Table.TransformColumnTypes(Data, {{"severity_id", Int64.Type}, {"severity", Text.Type}})
in
    TypedColumns;

shared Incidents = let
    Source = PostgreSQL.Database("localhost:5432", "postgres"),
    Data = Source{[Schema="safety_demo",Item="incidents"]}[Data],
    TypedColumns = Table.TransformColumnTypes(Data, {{"id", Text.Type}, {"day", DateTime.Type}, {"site_id", Int64.Type}, {"type_id", Int64.Type}, {"severity_id", Int64.Type}, {"minutes", Number.Type}})
in
    TypedColumns;

shared Quality = let
    Source = PostgreSQL.Database("localhost:5432", "postgres"),
    Data = Source{[Schema="safety_demo",Item="quality"]}[Data],
    TypedColumns = Table.TransformColumnTypes(Data, {{"action", Text.Type}, {"records", Int64.Type}})
in
    TypedColumns;
