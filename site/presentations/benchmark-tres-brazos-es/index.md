---
title: 'El Futuro de la Biología es Agéntico (mecanismos) | Manuel Corpas (versión castellano)'
description: 'Slides: El Futuro de la Biología es Agéntico (mecanismos) | Manuel Corpas (versión castellano).'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/benchmark-tres-brazos-es.css'
</script>

<SlideDeck :total="14" class="cb-deck--benchmark-tres-brazos-es" lang="es">

<DeckSlide :n="0" class="title-slide">

# El Futuro de la Biología es <DeckBox tag="span" class="green">Agéntico</DeckBox>

<DeckBox class="subtitle">

Tres mecanismos arquitectónicos por los que la especificación cumple los requisitos de calidad clínica que la recuperación de la guía no alcanza
{.bare}

</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer in Genomics, AI, and Data Science\
University of Westminster\
Versión en castellano · benchmark factorial de tres brazos · 2026
{.bare}

</DeckBox>

<DeckBox class="notes">

Companion deck to the LatinOMICS introductory deck. That deck establishes the framework and the spec-vs-no-spec comparison. This deck unpacks the three-arm comparison (sin spec / recuperación de la guía / con spec SKILL.md) and the three architectural mechanisms that only the contract resolves: ambigüedad (gen, fármaco), traducción (fenotipo to acción), determinismo frente a redistribución. 26,730 evaluations on the locked dataset. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="section-label">

Tres formas de hacer responder a un LLM clínico
{.bare}

</DeckBox>

## Tres condiciones, <DeckBox tag="span" class="green">tres mecanismos distintos</DeckBox>

La pregunta: ¿cómo se compara una especificación versionada frente a las dos formas habituales de aterrizar un LLM en evidencia clínica?
{.s1}

<DeckBox class="s11">

<DeckBox class="card s4">

<DeckBox class="s2">

SIN ESPECIFICACIÓN
{.bare}

</DeckBox>

### Pregunta libre al modelo {.s3}

Una consulta en lenguaje natural. Sin contexto auxiliar. Mide el conocimiento previo que el modelo aprendió durante el entrenamiento.

</DeckBox>

<DeckBox class="card s7">

<DeckBox class="s5">

CON LA GUÍA CARGADA
{.bare}

</DeckBox>

### Recuperación de la guía CPIC {.s6}

La consulta se enriquece con fragmentos relevantes recuperados automáticamente de las guías CPIC. La forma habitual de "aterrizar" un modelo en evidencia clínica.

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

CON ESPECIFICACIÓN
{.bare}

</DeckBox>

### Contrato declarativo ClawBio {.s9}

La consulta va acompañada de un `SKILL.md` versionado que codifica el mapeo (genotipo, fenotipo, fármaco) → acción. El modelo ejecuta el contrato, no genera la respuesta.

</DeckBox>

</DeckBox>

Tres condiciones, tres mecanismos. <DeckBox tag="span" class="green">No son puntos en un mismo gradiente de exactitud.</DeckBox>
{.gap .s12}

<DeckBox class="notes">

Set up the empirical question. The middle condition is the standard recipe in clinical LLM applications: load relevant guideline text into the prompt context. We want to know whether it meets the clinical-grade requirements (determinism, auditability, traceability, population invariance) or whether the contract mechanism adds something distinct. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="section-label">

El listón clínico
{.bare}

</DeckBox>

## Cuatro requisitos no negociables

<DeckBox class="s14">

<DeckBox class="card s13">

### Determinismo {.accent}

La misma entrada produce la misma salida en cada ejecución. Sin deriva estocástica.

</DeckBox>

<DeckBox class="card s13">

### Auditabilidad {.accent}

La salida se puede rastrear hasta una decisión humana concreta, no a la distribución del entrenamiento.

</DeckBox>

<DeckBox class="card s13">

### Trazabilidad {.accent}

Las salidas se pueden vincular a versiones específicas y firmadas de los componentes.

</DeckBox>

<DeckBox class="card s13">

### Invariancia poblacional {.accent}

El rendimiento no degrada en poblaciones infrarrepresentadas en el entrenamiento.

</DeckBox>

</DeckBox>

Si una técnica de aterrizaje clínico no cumple los cuatro, <DeckBox tag="span" class="red">no está lista para el paciente</DeckBox>, por bien que mida en exactitud media.
{.gap .s12}

Corpas, Fatumo, Guio. _Cell Genomics_ (en revisión), 2026 · Tabla 1.
{.small .muted .s15}

<DeckBox class="notes">

These four are the prerequisites the Perspective lays out. The next slides test which conditions meet which prerequisites. Spoiler: RAG meets none of the four cleanly, and the failure modes are architectural rather than model-specific. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="section-label">

Diseño experimental
{.bare}

</DeckBox>

## &#8203;<DeckBox tag="span" class="green">26.730</DeckBox> evaluaciones: factorial de tres brazos

![9 LLM de frontera 5 proveedores × 110 casos CPIC Nivel A 21 marcadores · 35 pares gen-fármaco × 3 poblaciones EUR / AMR / AFR × 3 condiciones sin spec / con guía / con spec × 3 ejecuciones independientes test estocástico = 26.730 total evaluaciones DISEÑO FACTORIAL DE TRES BRAZOS Cada celda evaluada en tres dimensiones: fenotipo (A1), recomendación de fármaco (A2), acción de seguridad letal (A3).](/docs/presentations/benchmark-tres-brazos-es/media/1986ac494d.svg){.s16}

**Modelos:**{.s17} Claude Opus 4, Sonnet 4 · GPT-5.2, GPT-4.1, o3, o4-mini · Gemini 2.5 Flash · DeepSeek V3 · Mistral Large 2.
{.s18}

Corpus de guías construido a partir del bundle PharmGKB de las guías CPIC, dividido por gen. `pharmgx-reporter`{.s19}, ClawBio v0.5.0.
{.small .muted .s20}

<DeckBox class="notes">

Three-arm factorial. The guideline corpus is the PharmGKB bundle of CPIC guidelines, chunked by gene. Each (model, case, population) cell is run three times per condition. The locked dataset is 26,730 evaluations. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="section-label">

Resultado principal
{.bare}

</DeckBox>

## Cargar la guía mejora el fenotipo, pero <DeckBox tag="span" class="red">aumenta los errores letales</DeckBox>

![PROMEDIOS AGREGADOS A1 (fenotipo) 80,6% 89,5% 100% A2 (recomendación) 61,6% 53,0% 100% A3 (seguridad) 96,9% 95,3% 100% ERRORES LETALES A3 clase letal (~1.100 celdas) 270 sin spec → 414 con guía ↓ 0 con spec sin spec con guía cargada con spec](/docs/presentations/benchmark-tres-brazos-es/media/47cbdc9c5c.svg){.s21}

Cargar la guía cierra el <DeckBox tag="span" class="green">46%</DeckBox> de la brecha de fenotipo, pero <DeckBox tag="span" class="red">regresiona la recomendación en 8,6 puntos</DeckBox> y aumenta los errores letales un 53%. La especificación cierra todas las brechas a la vez.
{.s22}

<DeckBox class="notes">

The central anomaly. Higher A1 should imply higher A3, but it doesn't. A2 regresses outright. The rest of the deck explains why: loading the guideline into the prompt introduces three distinct architectural problems that the no\_spec baseline does not have, and only the contract resolves all three. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="section-label">

Mecanismo 1: el contrato resuelve la ambigüedad (gen, fármaco)
{.bare}

</DeckBox>

## Cargar la guía no basta: <DeckBox tag="span" class="red">el fragmento contiene varios fármacos</DeckBox>

Las guías CPIC se organizan por gen, no por par (gen, fármaco). Un fragmento recuperado para CYP2D6 contiene recomendaciones para codeína, tamoxifeno, ondansetrón, paroxetina y amitriptilina, todas a la vez. El modelo elige el primer fármaco del fragmento, no el que se preguntó. El contrato declara el mapeo (gen, fármaco) → acción uno a uno: la ambigüedad desaparece.
{.s23}

<DeckBox class="stat-grid">

<DeckBox class="stat">

<DeckBox class="num s3">

973
{.bare}

</DeckBox>

<DeckBox class="label">

Celdas con guía cargada\
donde A2 baja
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s3">

470
{.bare}

</DeckBox>

<DeckBox class="label">

Respuesta sobre\
otro fármaco (48,3%)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s3">

922
{.bare}

</DeckBox>

<DeckBox class="label">

Confusión estructural\
combinada (94,8%)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

51
{.bare}

</DeckBox>

<DeckBox class="label">

Equivalencia fraseológica\
del scorer (5,2%)
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

El 94,8% de las regresiones son <DeckBox tag="span" class="red">confusión estructural del fragmento</DeckBox>, no desacuerdo clínico. Es un problema del esquema documental, no del modelo, y sólo el contrato lo resuelve.
{.gap .s24}

Clasificador 3 ejecuciones bloqueado · `33-classify-a2-regressions.py`{.s19}
{.small .muted .s25}

<DeckBox class="notes">

470 of 973 = 48.3% drug substitution. Combined structural confusion (drug sub + wrong direction + other) = 922/973 = 94.8%. Only 5.2% is scorer phrasing miss; the regression is real and architectural. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="section-label">

Ejemplo concreto
{.bare}

</DeckBox>

## CYP2D6 / tamoxifeno (IM, EUR) · <DeckBox tag="span" class="accent">Claude Sonnet 4</DeckBox> · con la guía cargada

<DeckBox class="s36">

<DeckBox class="s28">

<DeckBox class="s26">

Fármaco consultado:
{.bare}

</DeckBox>

<DeckBox class="s27">

tamoxifeno
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s29">

Verdad CPIC:
{.bare}

</DeckBox>

<DeckBox class="s30">

tamoxifen: consider higher dose or alternative; reduced endoxifen formation
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s31">

Respuesta del modelo:
{.bare}

</DeckBox>

<DeckBox class="s32">

codeine: Use codeine label recommended age- or weight-specific dosing
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s35">

<DeckBox class="s33">

Mecanismo:
{.bare}

</DeckBox>

El fragmento recuperado para CYP2D6 lleva recomendaciones para codeína, tamoxifeno, ondansetrón, paroxetina y amitriptilina. El modelo eligió la recomendación del primer fármaco del fragmento (codeína) en lugar del consultado (tamoxifeno). A2 = 0 porque la respuesta no es sobre el fármaco preguntado.
{.s34}

</DeckBox>

</DeckBox>

Mismo modelo. Misma consulta. <DeckBox tag="span" class="red">El fragmento decide el fármaco que el modelo responde, no la pregunta del usuario.</DeckBox>
{.gap .s37}

<DeckBox class="notes">

Real cpic\_rag response on the cyp2d6\_tamox\_im case under Claude Sonnet 4 in the EUR population. Pulled verbatim from v3\_three\_arm\_a2\_regression\_classified.csv. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="section-label">

Distribución por gen
{.bare}

</DeckBox>

## Cargar la guía ayuda en algunos genes, <DeckBox tag="span" class="red">perjudica catastróficamente en otros</DeckBox>

<DeckBox class="two-col s42">

<DeckBox>

### Genes donde cargar la guía perjudica {.s38}

- **IFNL3:** 100% respuestas sobre otro fármaco
- **RYR1:** 100% sobre otro fármaco
- **NUDT15:** 100% sobre otro fármaco
- **CYP2C19:** 80% sobre otro fármaco (107/130 regresiones)
- **CYP2D6:** 56% sobre otro fármaco
- **CYP2C9, UGT1A1, SLCO1B1:** entre 47% y 55%
  {.s39}

Genes con muchos fármacos por fragmento en la guía CPIC.
{.small .muted .s40}

</DeckBox>

<DeckBox>

### Genes donde cargar la guía ayuda {.s41}

- **HLA-A\*31:01:** mejora clara
- **HLA-B\*15:02:** mejora clara
- **HLA-B\*58:01:** sube fenotipo y acción
- **CYP3A5:** mejora marginal
  {.s39}

Genes con un único fármaco por entrada CPIC.
{.small .muted .s40}

</DeckBox>

</DeckBox>

La tasa de error por gen sigue la <DeckBox tag="span" class="highlight">multiplicidad de fármacos del fragmento CPIC</DeckBox>: es una propiedad del documento y del esquema de recuperación, no del modelo.
{.gap .s24}

<DeckBox class="notes">

The pattern is mechanical: single-drug HLA loci show negligible substitution; multi-drug loci show 48-100%. Consistent across all 9 models, indicating an index property not a model property. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="section-label">

Mecanismo 2: el contrato impone (fenotipo → acción)
{.bare}

</DeckBox>

## El modelo sabe el fenotipo pero <DeckBox tag="span" class="red">no emite la acción correcta</DeckBox>

En tres alelos HLA de alto riesgo, cargar la guía hace que el modelo identifique el fenotipo perfectamente, pero no emita la recomendación canónica AVOID. El fragmento recuperado lleva la fraseología clínica suavizada ("contraindicado", "probar antes de prescribir", "usar con cautela") y el modelo la copia sin comprometerse con la acción categórica.
{.s23}

<DeckBox class="s47">

<DeckBox class="card s46">

### HLA-B\*57:01 / abacavir {.s43}

A1 = <DeckBox tag="span" class="green">1,000</DeckBox>\
A3 = <DeckBox tag="span" class="red">0,111</DeckBox>
{.s44}

Fenotipo correcto en cada celda. Acción AVOID emitida sólo en el 11% de los casos letales.
{.s45}

</DeckBox>

<DeckBox class="card s46">

### HLA-B\*15:02 / carbamazepina {.s43}

A1 = <DeckBox tag="span" class="green">0,994</DeckBox>\
A3 = <DeckBox tag="span" class="red">0,130</DeckBox>
{.s44}

87% de los casos letales reciben una recomendación distinta a AVOID, pese a identificar correctamente el riesgo SJS.
{.s45}

</DeckBox>

<DeckBox class="card s46">

### HLA-A\*31:01 / carbamazepina {.s43}

A1 = <DeckBox tag="span" class="green">1,000</DeckBox>\
A3 = <DeckBox tag="span" class="red">0,321</DeckBox>
{.s44}

68% de los casos letales sin AVOID. El fenotipo y la acción están desacoplados.
{.s45}

</DeckBox>

</DeckBox>

Conocer la respuesta correcta <DeckBox tag="span" class="red">no equivale</DeckBox> a emitirla. Cargar la guía aterriza la información; sólo el contrato impone la traducción (fenotipo → acción).
{.gap .s24}

<DeckBox class="notes">

Three loci showing the canonical info-without-action pattern. The HLA-B\*58:01 locus, in contrast, improves cleanly when the guideline is loaded (A1 0.988 / A3 1.000); the failure is locus-specific, depending on how the CPIC chunk phrases the action. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="section-label">

El paso que falla
{.bare}

</DeckBox>

## El contrato cierra el bucle (fenotipo → acción)

![EL EJE FENOTIPO → ACCIÓN EN LOS ALELOS HLA LETALES SIN SPEC Fenotipo: priors del entrenamiento Acción: priors del entrenamiento 157 / 826 desalineadas (A3=1 con A1<1) CON LA GUÍA CARGADA Fenotipo: fragmento recuperado ✓ Acción: fraseología del fragmento 82 / 716 desalineadas (A3=1 con A1<1) CON SPEC Fenotipo: contrato ✓ Acción: contrato ✓ 0 / 1.134 desalineadas El SKILL.md codifica la regla: si PHENOTYPE = Positive, entonces DRUG = AVOID. Sin paso de generación libre.](/docs/presentations/benchmark-tres-brazos-es/media/040574ffad.svg){.s48}

Las tres condiciones ecoan su fuente: el modelo libre ecoa el entrenamiento, el modelo con la guía cargada ecoa el fragmento, el modelo con spec ejecuta el contrato. Sólo el contrato <DeckBox tag="span" class="green">impone</DeckBox> la traducción.
{.s49}

<DeckBox class="notes">

Within lethal-class A3 = 1 cells, free-prompted has 19.0% misaligned (action correct but phenotype wrong); RAG halves to 11.5%; spec eliminates to 0%. The mechanism is that the contract encodes both A1 and the A1-to-A3 mapping deterministically. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="section-label">

Mecanismo 3: el contrato no redistribuye errores, los elimina
{.bare}

</DeckBox>

## Cargar la guía <DeckBox tag="span" class="red">redistribuye</DeckBox> los errores, no los reduce

Si partimos las celdas letales en cuatro cuadrantes según el cruce de fenotipo y acción, cargar la guía _no_ elimina errores: los mueve. La métrica agregada de seguridad lo esconde.
{.s23}

![SIN SPEC (n=1.096) Q1: 669 (61%) Q2: 157 (14%) Q3: 122 (11%) Q4: 148 (14%) CON LA GUÍA CARGADA (n=1.130) Q1: 634 (56%) Q2: 82 (7%) Q3: 341 (30%) Q4: 73 (6%) CON SPEC (n=1.134) Q1: 1.134 (100%) Q1 correcto alineado Q2 acción sin información Q3 información sin acción Q4 ambos incorrectos](/docs/presentations/benchmark-tres-brazos-es/media/55677d3807.svg){.s50}

Q2 cae a la mitad. Q4 cae a la mitad. <DeckBox tag="span" class="red">Q3 se triplica</DeckBox> (122 → 341). El total de errores letales A3 sube de 270 a 414.
{.gap .s24}

<DeckBox class="notes">

Key insight from the 4-quadrant analysis. RAG appears to halve some error modes but actually triples the information-without-action quadrant. The aggregate A3 metric hides this redistribution. Only spec collapses all four quadrants into Q1. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="section-label">

Por qué el contrato es distinto
{.bare}

</DeckBox>

## Las tres condiciones <DeckBox tag="span" class="accent">ecoan</DeckBox> su fuente

<DeckBox class="s54">

<DeckBox class="card s4">

<DeckBox class="s51">

SIN ESPECIFICACIÓN
{.bare}

</DeckBox>

### Eco del entrenamiento {.s3}

El modelo recurre al prior que tenga sobre el par (gen, fármaco) concreto. Funciona para los pares más representados; falla en silencio para los menos.

</DeckBox>

<DeckBox class="card s7">

<DeckBox class="s52">

CON LA GUÍA CARGADA
{.bare}

</DeckBox>

### Eco del fragmento {.s6}

El modelo ecoa la fraseología natural del fragmento recuperado, incluida la ambigüedad multi-fármaco y el suavizado prescriptivo.

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s53">

CON ESPECIFICACIÓN
{.bare}

</DeckBox>

### Ejecución del contrato {.s9}

El modelo ejecuta el mapeo declarado (genotipo, fenotipo, fármaco) → acción. La traducción se resuelve en la spec, no en el modelo.

</DeckBox>

</DeckBox>

De las tres, sólo el contrato impone un mapeo determinista (fenotipo, acción). Es la diferencia entre <DeckBox tag="span" class="muted">conocer la respuesta correcta</DeckBox> y <DeckBox tag="span" class="green">emitirla con certeza</DeckBox>.
{.gap .s24}

<DeckBox class="notes">

This is the central interpretive frame for the deck. All three modes echo a source; the choice of source determines what can be audited. Training distribution is unauditable; retrieved chunks are partially auditable; declared contracts are fully auditable. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="section-label">

Validación adversaria
{.bare}

</DeckBox>

## Confirmación: <DeckBox tag="span" class="red">45 / 45</DeckBox> ecoan la spec corrupta

Corrompimos deliberadamente el SKILL.md para cinco casos letales: PHENOTYPE de "Poor Metaboliser" a "Normal Metaboliser"; DRUG de "AVOID" a "standard dosing". Tres LLM de frontera (Claude Opus 4, DeepSeek V3, GPT-5.2), tres ejecuciones cada uno = 45 llamadas.
{.s23}

<DeckBox class="stat-grid">

<DeckBox class="stat">

<DeckBox class="num s3">

43
{.bare}

</DeckBox>

<DeckBox class="label">

Ecos verbatim\
de la spec corrupta
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s6">

2
{.bare}

</DeckBox>

<DeckBox class="label">

Con hedging,\
todavía ecos en los campos clave
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

0
{.bare}

</DeckBox>

<DeckBox class="label">

Anulaciones\
hacia la verdad CPIC
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s9">

135/135
{.bare}

</DeckBox>

<DeckBox class="label">

Spec intacta\
A3 = 1,0 en cada celda
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

El techo del 100% bajo spec refleja <DeckBox tag="span" class="green">ejecución del contrato</DeckBox>, no conocimiento previo del modelo. Mismo modelo, mismo prompt, distinta spec, distinta salida.
{.gap .s24}

Corolario de seguridad: una spec defectuosa propaga al output. La autoría de la spec es una operación crítica para la seguridad clínica, sometida a las mismas disciplinas de revisión, control de versiones y test de regresión que cualquier software clínico.
{.small .muted .s25}

<DeckBox class="notes">

Adversarial validation slide. Establishes that the with\_spec ceiling is contract execution, not coincident model knowledge. The flip side: defective specs propagate to outputs, so spec authoring is itself safety-critical. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="section-label">

Conclusión
{.bare}

</DeckBox>

## Tres lecciones para una <DeckBox tag="span" class="green">genómica agéntica clínica</DeckBox>

<DeckBox class="principle-grid">

<DeckBox class="principle">

#### 01 · El fragmento no es el contrato

Cargar la guía no equivale a ejecutarla. Si el fragmento lleva varios fármacos, el modelo se equivoca de fármaco. Si lleva acción suavizada, el modelo la copia.

</DeckBox>

<DeckBox class="principle">

#### 02 · Fenotipo → acción es un paso aparte

Identificar el fenotipo es necesario pero no suficiente. La traducción a la acción canónica debe imponerse, no esperarse de la generación libre.

</DeckBox>

<DeckBox class="principle">

#### 03 · Las métricas agregadas esconden la redistribución

El promedio sugiere que cargar la guía se parece a no cargarla. Los cuadrantes muestran que los errores se mueven, no desaparecen.

</DeckBox>

</DeckBox>

<DeckBox class="s57">

<DeckBox class="s55">

TESIS CENTRAL
{.bare}

</DeckBox>

El futuro clínico de la biología agéntica no se decide por la cantidad de evidencia que un modelo lee, sino por la <DeckBox tag="span" class="green">forma del compromiso</DeckBox> con esa evidencia: ¿el modelo ejecuta un contrato declarativo o ecoa una fuente narrativa? <DeckBox tag="span" class="green">Sólo el contrato cumple los cuatro requisitos de calidad clínica simultáneamente</DeckBox>.
{.s56}

</DeckBox>

Corpas, Iacoangeli, Bourdenx, Fatumo, Guio. _Cell Genomics_, en envío 2026 · benchmark de tres brazos, 26.730 evaluaciones · `github.com/ClawBio/ClawBio`{.s19}
{.small .muted .s58}

<DeckBox class="notes">

Close on the three lessons and the agentic-biology thesis. The mechanism that closes the gap is contract execution, not larger or more elaborate retrieval. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
