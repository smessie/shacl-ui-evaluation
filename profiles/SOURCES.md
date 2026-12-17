# Application-profile sources

Downloaded on 2026-11-27 (NL `aanbevolen` and base files on 2026-12-01, ERA shapes on 2026-12-11). Files are unmodified copies; `run.py` normalises ill-formed cardinalities in memory and reports what it changed.

| Directory | Profile | Files | Source | License |
|---|---|---|---|---|
| `vl/` | DCAT-AP Vlaanderen, *erkende standaard* 2026-02-12 (Digitaal Vlaanderen, OSLO) | `DCAT-AP-VL-SHACL.ttl` | https://data.vlaanderen.be/doc/applicatieprofiel/DCAT-AP-VL/erkendestandaard/2026-02-12/shacl/DCAT-AP-VL-SHACL.ttl | Modellicentie Gratis Hergebruik v1.0 |
| `eu/` | DCAT-AP 3.0.1 (SEMIC) | `dcat-ap-SHACL.ttl`, `ranges.ttl` | https://github.com/SEMICeu/DCAT-AP/tree/4470b8ea907b7eb9ec55ab22befd1ecd2210ff32/releases/3.0.1/shacl | CC-BY-4.0 |
| `nl/` | DCAT-AP-NL 3.0 (Geonovum), all files of its `shapes/` directory: the NL layers plus the DCAT-AP base it ships | `dcat-ap-nl-SHACL.ttl`, `dcat-ap-nl-SHACL-klassebereik.ttl`, `dcat-ap-nl-SHACL-klassebereik-codelijsten.ttl`, `dcat-ap-nl-SHACL-aanbevolen.ttl`, `dcat-ap-SHACL.ttl` (byte-identical to `eu/dcat-ap-SHACL.ttl`) | https://github.com/Geonovum/DCAT-AP-NL30/tree/9fa05237834a4d8dda3d3207d566f16295c6f919/shapes | CC-BY, as declared for the publication (`license: "cc-by"` in [`js/config.js`](https://github.com/Geonovum/DCAT-AP-NL30/blob/9fa05237834a4d8dda3d3207d566f16295c6f919/js/config.js)); the repository has no license file |
| `era/` | ERA vocabulary shapes (European Union Agency for Railways), as published on 2026-11-23 (HTTP `Last-Modified`); SHA-256 `8b48072b83d6a477d01b0d7798c7a5c2545748bc8e86c11b43776b3053088801` | `era-shapes.ttl` | https://rinf.data.era.europa.eu/era-vocabulary/era-shapes (requested as `text/turtle`) | EUPL 1.2 (`dct:license` <http://data.europa.eu/eli/dec_impl/2017/863/oj>) |

Known issue: the DCAT-AP-VL file uses `sh:maxCount "n"^^xsd:integer` for unbounded cardinality, which is not a valid integer (reported in https://github.com/Informatievlaanderen/OSLOthema-metadataVoorServices/issues/55). These values are dropped during normalisation.

DCAT-AP-NL ships the DCAT-AP base without `ranges.ttl`; two `sh:property` references of `dcat:DataServiceShape` in the base point to shapes defined only in `ranges.ttl` and are therefore reported as dangling in the NL run.
