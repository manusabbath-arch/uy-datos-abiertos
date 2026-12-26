# Tests y monitoreo semanal

Cómo correr los tests con y sin red, y cómo avisar cuando una fuente cambia de forma antes de que una respuesta salga mal.


```sh
pip install -e ".[test]"
pytest              # sin red: todo con archivos de prueba
pytest -m red       # contra las fuentes reales
pytest -m red_a_mano   # BPS, que prohíbe la consulta automática: nunca en el CI
pytest tests/test_trampas.py   # las trampas declaradas, reproducidas sobre archivos armados
```

Y una vez por semana, el lunes:

```sh
python -m uydatos.fuentes estado   # qué fuente del catálogo se movió desde la última medición
python -m uydatos.verificar        # qué fuente dejó de leerse, o cambió de columnas
python -m uydatos.verificar --salida hoy.json --baseline docs/fuentes.json   # qué cambió desde la línea de base
python -m uydatos.verificar --esquema docs/fuentes.json                     # el diccionario, sin red
python -m uydatos.revisiones desde-json datos/   # qué cambió entre el informe anterior y este
```

`estado` pregunta la fecha del recurso que cada lector usa, no la de una URL recordada: `movido`
significa «volver a medir», no «el dato cambió».

[← Volver al README](../README.md)
