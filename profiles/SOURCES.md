# Application-profile sources

Downloaded on 2026-11-27. Files are unmodified copies; `run.py` normalises ill-formed cardinalities in memory and reports what it changed.

| Directory | Profile | Files | Source | License |
|---|---|---|---|---|
| `vl/` | DCAT-AP Vlaanderen, *erkende standaard* 2026-02-12 (Digitaal Vlaanderen, OSLO) | `DCAT-AP-VL-SHACL.ttl` | https://data.vlaanderen.be/doc/applicatieprofiel/DCAT-AP-VL/erkendestandaard/2026-02-12/shacl/DCAT-AP-VL-SHACL.ttl | Modellicentie Gratis Hergebruik v1.0 |
| `eu/` | DCAT-AP 3.0.1 (SEMIC) | `dcat-ap-SHACL.ttl`, `ranges.ttl` | https://github.com/SEMICeu/DCAT-AP/tree/4470b8ea907b7eb9ec55ab22befd1ecd2210ff32/releases/3.0.1/shacl | CC-BY-4.0 |
| `nl/` | DCAT-AP-NL 3.0 (Geonovum), NL layers | `dcat-ap-nl-SHACL.ttl`, `dcat-ap-nl-SHACL-klassebereik.ttl`, `dcat-ap-nl-SHACL-klassebereik-codelijsten.ttl` | https://github.com/Geonovum/DCAT-AP-NL30/tree/9fa05237834a4d8dda3d3207d566f16295c6f919/shapes | No license declared in the repository |

Known issue: the DCAT-AP-VL file uses `sh:maxCount "n"^^xsd:integer` for unbounded cardinality, which is not a valid integer (reported in https://github.com/Informatievlaanderen/OSLOthema-metadataVoorServices/issues/55). These values are dropped during normalisation.
