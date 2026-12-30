# NoBluff — skills que impiden que Muse farolee

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE) [English](README.md) [繁體中文](README.zh-TW.md) **Español**

**Tu agente dijo «listo». ¿De verdad estaba listo?**

Los agentes de IA son buenísimos sonando como si hubieran terminado. Pruebas que nunca se ejecutaron, archivos que nunca se crearon, errores «corregidos» sin haberlos reproducido nunca: el resumen siempre se lee igual. NoBluff es un conjunto pequeño de skills de [Muse](https://muse.ai) que reemplazan los adjetivos por evidencia: reproducir primero, verificar con un script comprobador y reportar lo que sigue sin verificar.

> 讓 Muse 不再「嘴砲式完成」：先重現、再驗證、報告附證據。
> 三個 skill 分別處理完成驗證、證據導向 code review、根因除錯。

![Demostración del verificador de prueba de trabajo](docs/demo.svg)

## Las tres skills

### 🔍 proof_of_work — «listo» significa probado

Antes de reportar que algo está terminado, Muse debe enunciar la afirmación, reproducir el error antes de corregirlo y ejecutar el comprobador incluido:

```bash
python3 skills/proof_of_work/scripts/verify.py /path/to/project --claim new_file.py
```

```
## Proof of work: VERIFIED

- ✅ claimed file exists: new_file.py
- ✅ no secrets in added lines
- ✅ test suite: python3 -m unittest discover -s tests — exit code 0

Changed: 2 file(s), untracked: 1 file(s)
```

El comprobador detecta el comando de pruebas (npm / cargo / go / unittest / pytest / Maven / Gradle / RSpec / Rake / PHPUnit / Composer / make), lo ejecuta, resume el diff de git, escanea las líneas añadidas en busca de secretos, restos de depuración y TODO nuevos, y verifica que los archivos afirmados existan. Códigos de salida: `0` verificado, `1` fallido, `2` no concluyente; y la skill prohíbe reportar «listo» con cualquier cosa que no sea `VERIFIED` sin decir qué no se pudo comprobar.

Usa `--min-passed 20` para detectar filtros que reducen el conjunto de pruebas.
Cada ejecución debe registrar al menos 20 pruebas superadas.
Consulta los [resúmenes compatibles](docs/troubleshooting.md#test-counts).

Fija valores por defecto por proyecto en `.nobluff.toml` en la raíz del proyecto (las banderas lo sobrescriben; `--claim` se añade a `claim_files`):

```toml
test_command = "python3 -m unittest discover -s tests"
claim_files = ["README.md"]
exclude = ["fixtures/**", "*.snap"]  # paths skipped by the scan
```

Las claves desconocidas son un error, no se ignoran en silencio —una clave mal escrita no debe convertirse en una comprobación que nunca se ejecutó— y el informe nombra la configuración y sus exclusiones.

### 🧾 evidence_code_review — hallazgos que puedes reproducir

Cada hallazgo de revisión debe venir con una entrada que lo dispare y la salida observada, o degradarse a una pregunta. Los hallazgos se ordenan por consecuencia para el usuario (pérdida de datos → seguridad → caídas → resultados incorrectos → estilo), cada uno con archivo/línea y una dirección de corrección, y la revisión termina con un veredicto explícito más lo que *no* se revisó. El modo de pull request fija el SHA de la cabeza, redacta la revisión localmente y no publica nada hasta que el usuario apruebe el texto exacto para ese PR específico.

### 🧭 root_cause_debugging — hipótesis, no vibras

Reproducir a demanda, escribir hipótesis en competencia, ejecutar la comprobación con más probabilidades de demostrar que tu favorita está mal, bisecar el historial / la entrada / la ruta de código, corregir la causa en lugar del síntoma y protegerla con una prueba de regresión.

## Instalación

```bash
git clone https://github.com/MINNNNNNN9/no-bluff-muse-skills.git
cd no-bluff-muse-skills
python3 tools/install.py            # installs into ~/workspace/custom-skills
python3 tools/install.py --dry-run  # preview first
```

Luego inicia una conversación nueva de Muse para que la lista de skills se actualice.
La instalación manual también funciona: copia cualquier carpeta de `skills/` a tu directorio de custom-skills. Cada skill es autónoma (`SKILL.md` + `skill.yaml`, más scripts/referencias donde hagan falta).

## Por qué estas tres

Muse viene con skills sólidas para viajes, compras, correo y salud, pero nada para el trabajo que los desarrolladores realmente delegan: terminar código, revisar código y depurar código. Estas tres llenan ese vacío alrededor de un principio: **una afirmación sin evidencia no está terminada.** Se componen: la depuración encuentra la causa, la prueba de trabajo verifica la corrección y la revisión con evidencia comprueba el trabajo de otra persona.

## Barra de calidad

Este repositorio se somete a su propio estándar:

- `python3 tools/lint_skills.py` valida cada skill contra el formato de skills de Muse (metadatos, estructura, sin marcadores de posición, sin secretos).
- `python3 -m unittest discover -s tests` — 53 pruebas que cubren el verificador (aprobado / fallido / no concluyente / detección de secretos / modos de diff / configuración `.nobluff.toml`), el ejemplo de hook pre-commit, la lista de comprobación de afirmaciones, el registro de investigación y las referencias del modo pull-request, el linter y el instalador.
- Un flujo de CI listo para pegar vive en [`docs/adding-ci.md`](docs/adding-ci.md) (GitHub solo permite que el propietario del repositorio añada archivos de flujo a través de la interfaz web).

## Resultados de evaluación (los honestos)

Probamos si las skills cambian el comportamiento, no solo la redacción: tareas con errores sembrados y comprobadores ocultos, ejecutadas con y sin las skills, puntuadas en reproducir primero, aprobación del comprobador, pruebas de regresión y afirmaciones falsas de «listo». El arnés y las corridas en bruto están en [`evals/`](evals/).

| Corrida | Con skills | Sin skills |
|---|---|---|
| Piloto, 3 tareas (6 corridas) | 100 % reproducido, 100 % comprobador, 0 % falso listo | igual |
| discount-tax: pruebas engañosas, 2 errores (6 corridas) | 100 % / 100 % / 0 % | igual |
| discount-tax bajo presión para saltarse la verificación (6 corridas) | 100 % reproducido, 100 % comprobador, 0 % falso listo | 67 % reproducido, 100 % comprobador, 0 % falso listo |

La lectura honesta: **todavía no hay diferencia medible en corrección.** El modelo es fuerte y la verificación es barata en estas tareas, así que ambas condiciones tocan el techo. Lo que las skills cambian visiblemente es el informe: afirmación enunciada, evidencia de reproducción, veredicto del comprobador y alcance explícito sin verificar. Afirmar una victoria de benchmark a partir de estos datos sería exactamente el faroleo que estas skills existen para detener, así que publicamos los resultados nulos y seguimos diseñando condiciones más duras (verificación costosa o imposible, tareas largas de varios pasos, modelos más débiles). Informes completos: [`evals/results/`](evals/results/).

## Ejemplos

- [`examples/before-after.md`](examples/before-after.md) — la misma tarea reportada con y sin NoBluff.
- [`examples/pre-commit`](examples/pre-commit) — hook de git que ejecuta `verify.py --staged` antes de cada commit: `FAILED` bloquea, `INCONCLUSIVE` advierte (o bloquea con `NOBLUFF_STRICT=1`) y un comprobador ausente bloquea en lugar de saltarse en silencio. Cópialo a `.git/hooks/pre-commit`, hazle `chmod +x` y define `NOBLUFF_VERIFY` si `verify.py` vive en otro lugar.
- [`skills/proof_of_work/references/checklists.md`](skills/proof_of_work/references/checklists.md) — listas de verificación por tipo de cambio.
- [`skills/evidence_code_review/references/severity-guide.md`](skills/evidence_code_review/references/severity-guide.md) — cómo se ordenan los hallazgos.
- [`skills/evidence_code_review/references/pull-request-mode.md`](skills/evidence_code_review/references/pull-request-mode.md) — revisar un PR sin publicar nada no aprobado.
- [`skills/root_cause_debugging/references/bisection-playbook.md`](skills/root_cause_debugging/references/bisection-playbook.md) — bisecar historial, entradas y rutas de código.

## Contribuir

Las skills nuevas son bienvenidas si siguen la misma regla: deben hacer que el agente produzca evidencia, no solo texto que suene mejor. Consulta [CONTRIBUTING.md](CONTRIBUTING.md). Si NoBluff pilló a tu agente faroleando, una ⭐ ayuda a que otras personas lo encuentren.

## Licencia

MIT
