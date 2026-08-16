# Agenda Robota Planificator Hybridus

**Versión actual:** 0.9.10  
**Estado:** desplegada públicamente en Render  
**Paquete Python:** `planificator_hybridus`  
**Interfaz local:** `http://127.0.0.1:8000/`  
**API interactiva:** `http://127.0.0.1:8000/docs`  
**Repositorio oficial:** https://github.com/edtech-mx-ve/agenda.robota.planificator.hybridus  
**Aplicación pública:** https://agenda-robota-planificator-hybridus.onrender.com/  
**Secretos requeridos:** ninguno para la configuración académica actual

## Planificación híbrida, probabilística, basada en casos y explicable para un robot autónomo

**INSTITUTO INTERNACIONAL DE AGUASCALIENTES**  
**Maestría en Inteligencia Artificial para la Transformación Digital**  
**Asignatura:** Razonamiento Inteligente  

| Campo | Información |
|---|---|
| **Alumno** | Antonio Nicolás Toro González |
| **Tutora** | Dra. Claudia Andrea Vidales Basurto |

---

## Descripción

**Agenda Robota Planificator Hybridus** es una aplicación académica desarrollada en
Python que amplía la planificación simbólica STRIPS con búsqueda heurística,
razonamiento probabilístico, razonamiento basado en casos (CBR), reglas de decisión,
evaluación de riesgo, supervisión ética y explicabilidad.

El robot opera sobre un almacén representado por una cuadrícula **6×6**, cuyas
celdas se identifican mediante coordenadas alfanuméricas como `A1`, `D4` o `F6`.
El escenario puede contener posición inicial, paquete, destino, obstáculos y
estaciones de recarga.

El objetivo no es únicamente encontrar una ruta. El sistema debe decidir un plan
ejecutable considerando el estado simbólico, batería disponible, riesgo,
experiencia previa y reglas operativas. La interfaz permite observar la ejecución
paso a paso y comprender por qué el planificador tomó una determinada decisión.

## Propósito

La aplicación integra en un único demostrador:

- representación y acciones STRIPS;
- planificación mediante A*;
- heurísticas de búsqueda;
- estimación probabilística de riesgo;
- planificación A* ajustada por riesgo;
- memoria y recuperación de experiencias mediante CBR;
- sistema basado en reglas;
- planificación híbrida;
- batería y estaciones de recarga;
- supervisión y evaluación ética;
- explicaciones de las decisiones;
- evaluación comparativa de planificadores;
- simulación visual paso a paso;
- API REST e interfaz web responsive.

## Evolución por sprints

| Sprint | Versión | Incremento principal |
|---|---:|---|
| 1 | 0.1.0 | Dominio, escenario y STRIPS |
| 2 | 0.2.0 | A* y heurísticas |
| 3 | 0.3.0 | Componente bayesiano y riesgo |
| 4 | 0.4.0 | CBR: Retrieve, Reuse, Revise, Retain |
| 5 | 0.5.0 | Sistema basado en reglas |
| 6 | 0.6.0 | Integración del planificador híbrido |
| 7 | 0.7.0 | Ética, supervisión, auditoría y explicación |
| 8 | 0.8.0 | Evaluación comparativa y benchmark |
| 9 | 0.9.x | API, interfaz web, simulación y experiencia de usuario |

## Escenario 6×6

La interfaz conserva coordenadas alfanuméricas para facilitar la lectura humana:

```text
     1    2    3    4    5    6
A   A1   A2   A3   A4   A5   A6
B   B1   B2   B3   B4   B5   B6
C   C1   C2   C3   C4   C5   C6
D   D1   D2   D3   D4   D5   D6
E   E1   E2   E3   E4   E5   E6
F   F1   F2   F3   F4   F5   F6
```

La visualización distingue conceptualmente:

```text
S = punto de inicio
R = robot
P = paquete
D = destino
X = obstáculo
B = estación de recarga
✓ = objetivo/entrega completada
```

El marcador de inicio permanece visible durante la simulación para conservar la
referencia espacial aun cuando el robot abandona la celda inicial.

## Arquitectura híbrida

```text
Usuario
  ↓
Interfaz HTML/CSS/JavaScript
  ↓
FastAPI
  ↓
Planificador híbrido
  ├── Dominio STRIPS
  ├── A* + heurísticas
  ├── Modelo probabilístico de riesgo
  ├── CBR
  ├── Sistema basado en reglas
  ├── Política de batería/recarga
  └── Supervisión ética y explicabilidad
  ↓
Plan seleccionado
  ↓
Ejecución paso a paso
  ↓
Resultado + explicación + aprendizaje CBR
```

La programación estructurada organiza el flujo; la orientación a objetos encapsula
componentes con responsabilidad de dominio; las funciones puras se emplean para
transformaciones, métricas y validaciones; y las capas de robustez protegen la
ejecución y los datos de runtime.

## Pipeline de razonamiento

```text
Problema
→ validación del escenario
→ estado inicial
→ acciones STRIPS
→ búsqueda A*
→ estimación probabilística
→ consulta de memoria CBR
→ evaluación de reglas
→ decisión híbrida
→ comprobación de batería/recarga
→ evaluación ética
→ selección del plan
→ simulación por fases
→ explicación
→ evaluación
→ retención de experiencia
```

## STRIPS

Las acciones mantienen la estructura:

```text
PRE  = precondiciones
ADD  = hechos incorporados
DEL  = hechos eliminados
```

y la transición:

```text
S' = (S - DEL) ∪ ADD
```

Además de `move`, el dominio contempla acciones asociadas al transporte del paquete,
como recogida y entrega, y la planificación puede incorporar recarga cuando el
estado energético lo exige.

## A* y heurísticas

A* reduce el número de estados que deben expandirse frente a una búsqueda no
informada. El costo acumulado y la heurística se combinan para priorizar estados
prometedores, manteniendo trazabilidad sobre acciones, costo y estados explorados.

El componente probabilístico puede modificar el costo efectivo para penalizar
trayectorias con mayor riesgo. Por ello, el plan de menor distancia geométrica no
tiene por qué ser el plan híbrido seleccionado.

## Razonamiento probabilístico

El planificador estima factores como probabilidad de bloqueo y probabilidad de
fallo. Estas estimaciones se convierten en riesgo y pueden alterar la ruta elegida.

En una evaluación del proyecto, A* clásico encontró un plan de 12 acciones y costo
12.000, mientras que A* con riesgo seleccionó una alternativa de 14 acciones,
costo ajustado 17.546 y riesgo acumulado 0.709. El ejemplo ilustra el compromiso
entre longitud de ruta y exposición al riesgo.

## CBR — Case-Based Reasoning

El módulo CBR implementa el ciclo:

```text
RETRIEVE → REUSE → REVISE → RETAIN
```

Un caso almacena experiencia de planificación para que ejecuciones posteriores
puedan recuperar situaciones similares. La experiencia recuperada **orienta** al
planificador; no sustituye la validación STRIPS/A* ni las reglas de seguridad.

Los identificadores de casos tienen una forma similar a:

```text
CASE-825AC8D4
```

La interfaz puede mostrar los casos aprendidos y la sección de ayuda explica su
función y el criterio de similitud utilizado por el proyecto.

### Persistencia CBR

Los casos generados durante la ejecución se almacenan en:

```text
data/runtime/cases.json
```

Este archivo se excluye deliberadamente del repositorio Git porque representa
estado de ejecución. En un despliegue público que deba conservar aprendizaje entre
reinicios se necesita almacenamiento persistente o una base de datos.

## Sistema basado en reglas

Las reglas actúan como una capa explícita de control sobre la recomendación CBR y
el planificador. Por ejemplo, una condición de batería crítica puede activar una
regla como:

```text
R02_CRITICAL_BATTERY
```

La salida puede clasificar la recomendación con niveles como aceptación,
adaptación o necesidad de supervisión.

## Batería y recarga

La batería es una restricción operativa real del dominio, no un elemento meramente
visual. Cada desplazamiento consume energía y el planificador debe comprobar que
el robot pueda completar de forma segura las acciones previstas.

Las estaciones `B` representan puntos de recarga. Cuando la política energética
determina que continuar comprometería la ejecución, el plan debe considerar la
recarga o una alternativa segura. La interfaz presenta la batería como porcentaje
operativo y explica su efecto en la decisión.

## Ética, supervisión y explicabilidad

El sistema genera información comprensible sobre:

- caso CBR recuperado;
- similitud;
- reglas activadas;
- cantidad de acciones;
- costo;
- riesgo acumulado;
- nivel de riesgo;
- necesidad de supervisión humana;
- razones principales de la decisión.

Un escenario de riesgo crítico puede producir:

```text
Nivel de riesgo: CRITICAL
Supervisión: HUMAN_REVIEW_REQUIRED
```

La aplicación no interpreta una ruta matemáticamente válida como autorización
automática para ejecutarla cuando las reglas de riesgo requieren revisión humana.

## Evaluación comparativa

El benchmark del Sprint 8 compara:

```text
P0_STRIPS_BFS
P1_STRIPS_ASTAR
P2_ASTAR_BAYES
P3_HYBRID_FULL
```

Las métricas incluyen, según el planificador:

- acciones;
- costo;
- riesgo acumulado;
- estados expandidos;
- estados generados;
- tiempo de ejecución;
- caso CBR recuperado;
- similitud;
- reglas activadas;
- nivel de supervisión.

Los resultados se pueden exportar a:

```text
data/evaluation/benchmark_results.csv
data/evaluation/benchmark_results.json
```

No se utiliza una única métrica como evidencia suficiente: el análisis considera
eficiencia de búsqueda, costo, riesgo y comportamiento de las capas híbridas.

## Interfaz web

La interfaz está diseñada como demostrador responsive. Incluye:

- configuración del escenario;
- cuadrícula visual del almacén;
- coordenadas alfanuméricas;
- inicio persistente;
- robot, paquete, destino, obstáculos y recarga;
- ruta planificada;
- **Ejecución paso a paso — Movimiento por fases**;
- controles de reproducción, pausa, avance y reinicio;
- resultado y decisión del planificador;
- métricas;
- trazabilidad STRIPS;
- explicación del razonamiento híbrido;
- casos CBR aprendidos;
- sección de ayuda responsive.

La ejecución paso a paso se presenta debajo de **Visualización — Almacén** y antes
de **Resultado — Decisión del planificador**, de modo que el usuario pueda observar
la simulación antes de interpretar el resultado final.

## API

La aplicación utiliza FastAPI. Una vez iniciado el servidor, la documentación
OpenAPI puede consultarse en:

```text
http://127.0.0.1:8000/docs
```

El endpoint de salud previsto para la versión web actual es:

```text
GET /api/v1/health
```

La aplicación también expone operaciones de planificación y consulta de casos CBR
de acuerdo con la implementación del Sprint 9.

## Instalación local

### Crear el entorno

```powershell
py -3.12 -m venv .venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned
.\.venv\Scripts\Activate.ps1

python -m pip install --upgrade pip
python -m pip install -e ".[dev]"
```

### Comprobar la versión

```powershell
python -c "import planificator_hybridus; print(planificator_hybridus.__version__)"
```

### Ejecutar pruebas

```powershell
python -m pytest
```

### Ejecutar demostraciones de consola

```powershell
python -m planificator_hybridus.demo
python -m planificator_hybridus.planner_demo
python -m planificator_hybridus.bayesian_demo
python -m planificator_hybridus.cbr_demo
python -m planificator_hybridus.rules_demo
python -m planificator_hybridus.hybrid_demo
python -m planificator_hybridus.ethics_demo
python -m planificator_hybridus.evaluation_demo
```

### Iniciar la aplicación web

```powershell
python -m uvicorn planificator_hybridus.api:app --host 127.0.0.1 --port 8000
```

Abrir:

```text
http://127.0.0.1:8000/
```

Swagger:

```text
http://127.0.0.1:8000/docs
```

## Pruebas

Durante los sprints se han incorporado pruebas para:

- dominio y estados;
- acciones STRIPS;
- escenarios;
- A*;
- heurísticas;
- componente probabilístico;
- CBR;
- reglas;
- planificación híbrida;
- ética y supervisión;
- evaluación;
- API;
- interfaz web;
- batería y recarga;
- persistencia y visualización de casos;
- comportamiento responsive.

Antes de publicar una versión debe ejecutarse:

```powershell
python -m pytest
```

y todas las pruebas deben finalizar en estado `passed`.

## Seguridad y privacidad

El proyecto no debe almacenar credenciales ni secretos en Git.

El archivo `.gitignore` debe excluir, como mínimo:

```text
.venv/
__pycache__/
.pytest_cache/
*.pyc
.env
.env.*
data/runtime/cases.json
data/runtime/audit.jsonl
```

Antes de cada publicación se recomienda:

```powershell
git status
git status --ignored
git diff --cached --name-only
```

Nunca deben publicarse tokens, claves, cookies, credenciales ni archivos de
configuración sensibles.

## Repositorio oficial

Repositorio del proyecto:

https://github.com/edtech-mx-ve/agenda.robota.planificator.hybridus

Primera publicación limpia:

```powershell
git init
git branch -M main
git add .
git commit -m "release: Agenda Robota Planificator Hybridus 0.9.10"
git remote add origin https://github.com/edtech-mx-ve/agenda.robota.planificator.hybridus.git
git push -u origin main
```

Actualizaciones posteriores:

```powershell
git add .
git commit -m "fix: ajustar Agenda Robota Planificator Hybridus"
git push origin main
```

## Despliegue web

La aplicación está preparada para un despliegue Python ASGI. Para Render, la
configuración base es:

```text
Runtime: Python 3
Branch: main
Build Command: pip install .
Start Command: uvicorn planificator_hybridus.api:app --host 0.0.0.0 --port $PORT
```

Después del despliegue deben verificarse:

```text
/
 /docs
 /api/v1/health
```

Aplicación pública verificada:

```text
https://agenda-robota-planificator-hybridus.onrender.com/
```


### URLs públicas

```text
Aplicación:
https://agenda-robota-planificator-hybridus.onrender.com/

Swagger:
https://agenda-robota-planificator-hybridus.onrender.com/docs

Health:
https://agenda-robota-planificator-hybridus.onrender.com/api/v1/health

Memoria CBR:
https://agenda-robota-planificator-hybridus.onrender.com/api/v1/cases
```

La ruta raíz admite `GET /` y `HEAD /`. Esto evita respuestas 405 ante sondas
ligeras de disponibilidad que utilicen `HEAD`.

### Python en Render

El repositorio incluye:

```text
.python-version
```

con Python `3.12.11`, alineado con el entorno utilizado para validación local.

### Persistencia en producción

El archivo:

```text
data/runtime/cases.json
```

no debe tratarse como almacenamiento durable en una instancia efímera. Si se desea
que el sistema conserve los casos aprendidos después de reinicios o redeploys,
debe configurarse almacenamiento persistente o migrarse la memoria CBR a una base
de datos.

## Flujo de uso

1. Abrir la aplicación.
2. Configurar el escenario.
3. Revisar inicio, paquete, destino, obstáculos, recarga y batería.
4. Generar el plan.
5. Observar la ruta sobre el almacén.
6. Usar **Ejecución paso a paso** para estudiar el movimiento por fases.
7. Revisar acciones STRIPS y cambios de estado.
8. Consultar costo, riesgo y batería.
9. Revisar el caso CBR recuperado o aprendido.
10. Consultar reglas, explicación y nivel de supervisión.
11. Reiniciar o modificar el escenario para comparar decisiones.

## Limitaciones

- El entorno es una simulación discreta, no un robot físico.
- El escenario utiliza una cuadrícula finita.
- El modelo probabilístico representa incertidumbre de forma simplificada.
- Los casos CBR dependen de las características y pesos definidos por el proyecto.
- La memoria CBR basada en archivo requiere persistencia adicional en hosting.
- La batería es un modelo abstracto de energía, no una medición electroquímica.
- Las reglas son explícitas y no sustituyen una política de seguridad industrial.
- Los benchmarks dependen de los escenarios evaluados.
- El sistema no debe interpretarse como controlador autónomo para entornos físicos
  críticos sin validación adicional.

## Relación con Razonamiento Inteligente

Agenda Robota Planificator Hybridus integra varios enfoques de razonamiento:

```text
STRIPS             → representación simbólica
A*                  → búsqueda informada
Bayes/riesgo        → razonamiento bajo incertidumbre
CBR                 → reutilización de experiencia
Reglas              → conocimiento explícito
Planificador híbrido→ integración de decisiones
Ética/supervisión   → control y revisión
Explicabilidad      → trazabilidad de la decisión
```

Esto permite comparar cómo cambia una solución cuando el sistema deja de considerar
únicamente la distancia y comienza a incorporar riesgo, experiencia, reglas y
restricciones operativas.

## Uso académico

Proyecto desarrollado para la asignatura **Razonamiento Inteligente** de la
**Maestría en Inteligencia Artificial para la Transformación Digital**.

Su finalidad es demostrar de forma ejecutable, evaluable y explicable cómo pueden
integrarse técnicas simbólicas, heurísticas, probabilísticas y basadas en
experiencia dentro de un planificador híbrido para un robot simulado.

---

**Agenda Robota Planificator Hybridus**  
Planificación simbólica + búsqueda heurística + incertidumbre + experiencia +
reglas + explicabilidad.
