# BestFlow ICU — RKI/DIVI

[Download BestFlow-ICU.zip](BestFlow-ICU.zip) (889,829 bytes). SHA-256: `b2863f89bd000787c02c59d4d5ac755e5a4ccc50c818443ec12ce6ee7470141a`

Source: Robert Koch-Institut / DIVI, Germany, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). See the included LICENSE, citation.cff and GUIDE.txt.

- [2026-12-21 dataset](https://doi.org/10.5281/zenodo.25490692): original national and state CSVs. The newer schema lacks the COVID column required by the existing trainer.
- [2023-04-04 snapshot](https://github.com/robert-koch-institut/Intensivkapazitaeten_und_COVID-19-Intensivbettenbelegung_in_Deutschland/tree/9b8348b2a748dbabc25b9672eee1edccff49c8f4): original national CSV and a derived BestFlow model for the [historical ICU experiment](../../../docs/RKI_ICU_CAPACITY_EXPERIMENT.md).

Run `python -m bestflow.prepare_icu` after installing the repository in editable mode. See the [data directory guide](../../README.md) for snapshot paths and model configuration.

These aggregate records do not contain ward-level stays and cannot validate ward_replay.
