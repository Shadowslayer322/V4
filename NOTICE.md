# Origen y alcance

Integracion opcional BallonsTranslator: https://github.com/dmMaze/BallonsTranslator,
revision `8799852225022f066b6bf0a4b8ec5a4ce49ef7c9` (rama dev).
El checkout conserva su licencia GPL-3.0 y atribuciones en
`integraciones/BallonsTranslator`. Esta licencia es distinta de las fuentes
Capikoma; debe conservarse al distribuir la integracion.

El flujo activo usa Koharu Layout HighRes ONNX con el mismo adaptador local
`koharu.py` del proyecto Detector_Globos_BT, copiado como `koharu_layout.py`.
Modelo: https://huggingface.co/mayocream/koharu-layout-highres
Conversion: https://huggingface.co/erdeneetemp/koharu-layout-highres-onnx
SHA-256: b2f8807dfd00adc82233f4456e79a32fdc32d658ddb2a7a0182c523c638e52ea.
Los pesos conservan los terminos de sus autores. No se usa el antiguo
extractor por recorte para producir los globos del flujo activo.

Extraído de https://github.com/ChoqueCastroLD/capikoma-desktop,
commit `86de529c24911f37efafae587e90be552332a770` (2026-12-01).
Detector de https://github.com/ChoqueCastroLD/capishot,
commit `cb804d1e570427f62082e2458e19622fc6418d42`, fijado por el proyecto original.

Los archivos Rust de `vendor/capikoma-ocr` y `vendor/capishot-textmask`
proceden de esos proyectos, bajo MIT OR Apache-2.0. Se conservan las licencias.
El Cargo.toml de capikoma-ocr declara edición y licencia directamente para
compilarlo fuera del workspace original. No se ha alterado su algoritmo.
Se excluyen el módulo y el ejemplo de traducción de capikoma-ocr.

`motor.py`, `app.py`, los lanzadores y las pruebas son una adaptación local nueva
para ejecutar los mismos modelos sin compilar Rust. No son la interfaz original.
Se reutilizan las normalizaciones, la lectura CTC, reglas de componentes y
agrupación por distancia; no se garantiza equivalencia de resultados con Rust.

La adaptación Python no implementa `fill_hollow`, `fill_bodies`, la asignación a
globos, las heurísticas completas de `layout.rs`, las letras inclinadas ni el
lector especializado de SFX. La pasada opcional de letras grandes combina
probabilidades por máximo y puede sumar falsos positivos. El OCR usa el detector
de líneas en cada bloque, en lugar de todas las heurísticas del original.
Los bloques no se clasifican automáticamente como diálogo o SFX; debes revisar
los exteriores antes de usarlos para limpieza. Una región dudosa conserva `[?]`.

Los pesos no están cubiertos automáticamente por la licencia del código.
Se copiaron de la instalación local de Capikoma; `modelos.json` registra nombres,
tamaños, SHA-256 y origen del catálogo. Conservan sus respectivas licencias.
Consulte también `vendor/CAPISHOT-NOTICE` para las atribuciones originales.
No se incluyen marcas, iconos ni gráficos del producto original.
