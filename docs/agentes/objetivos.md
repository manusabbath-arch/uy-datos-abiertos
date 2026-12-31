# Cuándo está hecho

Un cambio está hecho cuando se puede medir, no cuando el diff cierra. Los números de una
medición viven en su archivo con fecha ([índice](../README.md)); acá no se re-tipean.

| Parte | Hecho cuando | Cómo se mide |
|---|---|---|
| Un lector | Rechaza la trampa que declara, con fixture sin red, y la medición con fecha está en `docs/` | [`plantilla-lector.md`](../plantilla-lector.md) y `pytest -q` |
| La cita | Cada cifra sale de un archivo, con fecha y sha256 | `uydatos.procedencia` y `python -m uydatos origen <lector>` |
| La línea de base | Cada lector tiene fila en `docs/fuentes.json` o un motivo escrito | `python -m uydatos.verificar` |
| La suite de un cambio | Pasa sin red y sin borrar, saltear o debilitar tests | `pytest -q` (deselecciona el marcador `red`) |
| La publicación | La versión está en PyPI | El GitHub Release, no el commit |

## Esta entrega no incluye

- Lo que [`principios.md`](../principios.md) ya se niega a hacer.
- Correr `pytest -m red` como check de un cambio común: sale a internet.
- Declarar que está en producción porque el commit está en `main`.

[← Para agentes](../../AGENTS.md)
