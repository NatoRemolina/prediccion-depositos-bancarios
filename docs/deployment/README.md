# Fase 4 · Despliegue

Punto de entrada de la cuarta entrega del proyecto **Predicción de aceptación de depósitos a término**. Reúne qué se entregó, dónde está y cómo se relaciona con la rúbrica.

| | |
|---|---|
| **Fecha de entrega** | 17 de diciembre de 2026 |
| **Autora** | Natalia Patricia Remolina Rodríguez |
| **Notebook de la fase** | [Fase_4_Despliegue.ipynb](../../notebooks/Fase_4_Despliegue.ipynb), ejecutado y con salidas |

## Resultado en cinco líneas

- **El modelo final queda servido de dos formas:** un servicio web para consultas en línea y un trabajo por lotes para la lista mensual de campaña, sobre la misma imagen.
- **Rendimiento medido, no estimado:** 5.000 clientes puntuados en 59 milisegundos, con 224 MB de memoria y sin acelerador gráfico. Las mediciones las produce un comando y quedan versionadas.
- **Costo estimado:** 66 USD al mes con el servicio siempre encendido, menos de 1 USD si solo se usa por lotes. El costo mayor son las 104 horas al año de mantenimiento.
- **Cada lote se vigila:** el despliegue compara la población recibida con la del entrenamiento y avisa cuando se aleja.
- **Hallazgo de la fase:** el umbral absoluto del modelo no se sostiene mes a mes, así que la selección se hace por capacidad de la campaña.

## Entregables frente a la rúbrica

| Criterio de la rúbrica | Dónde se cumple | Evidencia |
|---|---|---|
| **Código de despliegue** que permita la puesta en producción del modelo entrenado | [`src/depositos/deployment/`](../../src/depositos/deployment/) · [`scripts/deployment/`](../../scripts/deployment/) · [`Dockerfile`](../../Dockerfile) · [`docker-compose.yml`](../../docker-compose.yml) | Cinco módulos, cuatro comandos y una imagen probada; 39 pruebas automáticas |
| **Documentación del despliegue** que explique la implementación y la configuración en producción | [`deploymentdoc.md`](deploymentdoc.md) | Instalación, configuración, uso y mantenimiento, con ejemplos ejecutables |
| **Documentación de la infraestructura** necesaria para el despliegue y el funcionamiento | [`deploymentdoc.md`](deploymentdoc.md) y [`infraestructura.md`](infraestructura.md) | Diagrama, requisitos técnicos y de seguridad, consumo medido con sus figuras, costos y plan de mantenimiento |

**Código funcional, eficiente y escalable:** la imagen se construyó y se probó, y el servicio responde, rechaza lo que debe rechazar y predice lo mismo que el modelo del repositorio hasta la sexta cifra decimal; todo el lote se puntúa en una sola llamada al modelo, de modo que el costo por cliente cae de 15,3 a 0,012 milisegundos entre uno y cinco mil; y el servicio no guarda estado, así que crece agregando réplicas.

## Orden de lectura sugerido

| Orden | Documento | Tiempo | Qué responde |
|---:|---|---|---|
| 1 | [Documento de despliegue](deploymentdoc.md) | 10 minutos | Qué se despliega, cómo se instala, se configura y se usa |
| 2 | [Infraestructura, costos y mantenimiento](infraestructura.md) | 10 minutos | Qué consume, cuánto cuesta, cómo crece y cómo se vigila |
| 3 | [Notebook de la fase](../../notebooks/Fase_4_Despliegue.ipynb) | 15 minutos | El recorrido completo, con el servicio funcionando |
| — | [Resultados de rendimiento](resultados_rendimiento.json) | 1 minuto | Las cifras medidas, tal como las dejó el comando que las produjo |
| 4 | Código en `src/depositos/deployment/` | Libre | El detalle de la implementación |

## Cómo reproducir

Desde la raíz del repositorio, con el modelo ya entrenado:

```bash
python scripts/deployment/empaquetar.py
python scripts/deployment/main.py
```

Y para rehacer las mediciones y las figuras de esta fase:

```bash
python scripts/deployment/medir.py
```

En otra terminal:

```bash
curl -s http://localhost:8000/salud
curl -s -X POST http://localhost:8000/predicciones \
  -H "Content-Type: application/json" \
  -d @docs/deployment/ejemplo/peticion.json
```

Y la lista mensual, sin levantar el servicio:

```bash
python scripts/deployment/puntuar.py \
  --entrada docs/deployment/ejemplo/lista_de_campana.csv \
  --salida lista_priorizada.csv
```

## Mapa de archivos de la fase

```text
docs/deployment/
├── README.md                      Este índice
├── deploymentdoc.md               Documento de despliegue, según la plantilla del curso
├── infraestructura.md             Consumo medido, costos, escalamiento, monitoreo y mantenimiento
├── resultados_rendimiento.json    Todo lo medido: latencia, memoria y monitoreo del lote
├── figuras/                       Dos figuras, generadas por código
└── ejemplo/                       Lista de campaña y petición de ejemplo, listas para ejecutar

src/depositos/deployment/
├── paquete.py             Empaquetado y carga del modelo, con verificación de integridad
├── prediccion.py          De los datos del banco a probabilidad, decil y decisión
├── esquemas.py            Contrato de datos de entrada y de salida
├── servicio.py            Servicio web con sus cuatro rutas
└── monitoreo.py           Comparación de la población recibida con la del entrenamiento

scripts/deployment/
├── empaquetar.py          Prepara el paquete de despliegue
├── main.py                Levanta el servicio web
├── puntuar.py             Puntúa la lista mensual y vigila el lote
└── medir.py               Mide latencia y memoria, y genera las figuras

Dockerfile                 Imagen del servicio, con las versiones del paquete fijadas
docker-compose.yml         Despliegue local de una réplica
tests/test_despliegue.py   39 pruebas automáticas
```

## Decisiones de la fase

- **El modelo viaja en la imagen, pero manda el volumen.** Así el contenedor arranca por sí solo y, aun así, publicar una versión nueva o volver a la anterior se hace cambiando la carpeta montada, sin reconstruir nada.
- **El servicio recibe los datos crudos del banco, con `pdays` incluido,** y deriva las dos columnas que el modelo espera con el mismo código del preprocesamiento. Es la forma de que entrenamiento y producción no se separen con el tiempo.
- **La duración de la llamada no se pide.** Solo se conoce al colgar, de modo que pedirla sería reintroducir la fuga de información que el proyecto quitó en la Fase 2.
- **El decil se calcula con los cortes del entrenamiento,** no con los del lote, para que un cliente obtenga el mismo decil llegue solo o dentro de una lista de miles.
- **La selección por lotes es por capacidad de la campaña.** El umbral absoluto se conserva como señal de monitoreo, no como decisión, y por eso el servicio llama a ese campo `supera_umbral` y no `llamar`.
- **Lo que la documentación afirma se puede volver a medir.** Las cifras de rendimiento salen de un comando del repositorio y quedan en un archivo versionado, no de una ejecución que nadie puede repetir.
