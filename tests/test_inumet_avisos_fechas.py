"""`inumet_avisos`: la fecha de vencimiento se valida entera, no solo sus diez primeros caracteres."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from uydatos.inumet_avisos import AvisosInvalido, leer

FIXTURE = Path(__file__).parent / "fixtures" / "inumet_avisos.json"


def _con_fechas(tmp_path: Path, emitida: str, vence: str) -> Path:
    aviso = json.loads(FIXTURE.read_text(encoding="utf-8"))[0] | {"date": emitida, "due_date": vence}
    p = tmp_path / "avisos.json"
    p.write_text(json.dumps([aviso]), encoding="utf-8")
    return p


@pytest.mark.parametrize(
    "vence", ["2026-12-10garbage", "2026-12-10 mañana", "2026-12-1", "10/12/2026", "2026-12-10T25", ""]
)
def test_una_fecha_con_basura_despues_se_rechaza(tmp_path, vence):
    with pytest.raises(AvisosInvalido, match="no es una fecha AAAA-MM-DD"):
        leer(_con_fechas(tmp_path, "2026-12-08", vence))


@pytest.mark.parametrize(
    "vence",
    ["2026-12-10", "2026-12-10 18:00:00", "2026-12-10T18:00", "2026-12-10T18:00:00Z", "2026-12-10T18:00:00-03:00"],
)
def test_una_fecha_con_hora_completa_se_acepta(tmp_path, vence):
    assert str(leer(_con_fechas(tmp_path, "2026-12-08", vence))[0]["vence"]) == "2026-12-10"
