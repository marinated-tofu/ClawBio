---
title: 'El Futuro de la Biología es Agéntico | Manuel Corpas (versión castellano)'
description: 'Slides: El Futuro de la Biología es Agéntico | Manuel Corpas (versión castellano).'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/genomica-agentica-es.css'
</script>

<SlideDeck :total="15" class="cb-deck--genomica-agentica-es" lang="es">

<DeckSlide :n="0" class="title-slide">

# El Futuro de la Biología es <DeckBox tag="span" class="green">Agéntico</DeckBox>

<DeckBox class="subtitle">

De la orquestación a la validación: bibliotecas de skills nativas para agentes como camino hacia una IA genómica de calidad clínica
{.bare}

</DeckBox>

<DeckBox class="author">

Manuel Corpas
{.bare}

</DeckBox>

<DeckBox class="meta">

Senior Lecturer in Genomics, AI, and Data Science\
University of Westminster\
Versión en castellano · LatinOMICS y foros académicos en español
{.bare}

</DeckBox>

<DeckBox class="notes">

Two papers underpin this talk. First, a Perspective in revision at Cell Genomics with Segun Fatumo and Heinner Guio defining what agentic genomics is, what it is not, and the validation framework we propose. Second, an empirical benchmark with Alfredo Iacoangeli, Fatumo, and Guio, in submission to Briefings in Bioinformatics, that tests whether the framework actually delivers on clinical-grade pharmacogenomics. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

<DeckBox class="section-label">

El cambio
{.bare}

</DeckBox>

## Dos olas de LLM en biología

![PRIMERA OLA Recuperación de información · chat · resúmenes uso de herramientas, ejecución de código SEGUNDA OLA Ejecución autónoma · planificación multietapa Cuello de botella: producir código → validación y juicio investigador: productor → evaluador](/docs/presentations/genomica-agentica-es/media/05fc471610.svg){.s1}

<DeckBox class="two-col content">

<DeckBox>

### Primera ola: recuperación de información {.s2}

- Resumir artículos, responder preguntas sobre rutas metabólicas, extraer datos estructurados de texto.
- &#8203;<DeckBox tag="span" class="muted">Útil, pero incremental.</DeckBox>

</DeckBox>

<DeckBox>

### Segunda ola: ejecución autónoma {.s3}

- Los LLM modernos <DeckBox tag="span" class="green">escriben, depuran y ejecutan código</DeckBox>.
- Conectados a sistemas de archivos, bases de datos y herramientas de línea de comandos, planifican operaciones de varios pasos y se adaptan a los resultados intermedios.
- El papel del investigador pasa de <DeckBox tag="span" class="highlight">producir análisis a evaluarlos</DeckBox>.

</DeckBox>

</DeckBox>

Corpas, Fatumo, Guio. Agentic Genomics: From Pipeline Automation to Autonomous Validation. _Cell Genomics_ (en revisión), 2026.
{.small .gap .s4}

<DeckBox class="notes">

The point I want to plant: this is not a chatbot story. The interesting thing is autonomous tool use with consequence. Once the model is acting, the rate-limiting step shifts. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="2">

<DeckBox class="section-label">

Definición
{.bare}

</DeckBox>

## Definición de <DeckBox tag="span" class="green">genómica agéntica</DeckBox>

![GENÓMICA AGÉNTICA 1. Autonomía Decisiones en tiempo de ejecución, no un flujo de trabajo estático. 2. Restricción al dominio Biblioteca estructurada de skills validados, no código ad hoc. 3. Refinamiento iterativo Evalúa resultados intermedios, se recupera de errores. 4. Mediación en lenguaje natural El investigador describe la intención; el agente la traduce a ejecución.](/docs/presentations/genomica-agentica-es/media/a4d1c69661.svg){.s5}

Conjuntamente necesarias. <DeckBox tag="span" class="green">Falsables</DeckBox> con el _test de perturbación_: un agente que ignora salidas intermedias perturbadas no es agéntico.
{.small .s6}

<DeckBox class="notes">

Full definition (delivered verbally): "The use of autonomous AI agents, powered by large language models and operating within domain-constrained skill libraries, to discover, plan, execute, and iteratively refine multi-step genomic analyses, where the agent exercises runtime decision-making over tool selection, parameterisation, error handling, and output evaluation." These four conditions are deliberately strict. They exclude workflow automation (Nextflow, Snakemake, Galaxy, no runtime decisions). They exclude AutoML (search within a fixed space). They exclude LLM-assisted scripting (you execute, not the agent). And they exclude general-purpose biomedical copilots (information retrieval, no multi-step execution against real data). TIMING: 2 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

<DeckBox class="section-label">

Figura 1 · Cell Genomics (en revisión)
{.bare}

</DeckBox>

## El cambio de paradigma: de <DeckBox tag="span" class="accent">producir código</DeckBox> a <DeckBox tag="span" class="green">validar</DeckBox>

![Figure 1: Traditional vs Agentic Workflow](/docs/presentations/genomica-agentica-es/media/56030b07f0.png){.fig-img}
{.bare}

**(A)** Flujo tradicional. El investigador escribe el código, configura las herramientas, lanza el pipeline e interpreta los resultados. El cuello de botella es producir código. **(B)** Flujo agéntico. El investigador describe la intención en lenguaje natural; un agente de IA descubre y ejecuta skills de una biblioteca modular; el investigador valida los resultados. El cuello de botella se desplaza a <DeckBox tag="span" class="green">la validación y el juicio</DeckBox>.
{.fig-caption}

<DeckBox class="notes">

This is the central diagram of the Cell Genomics Perspective (in revision). The skills shown in panel B are real ClawBio skills: pharmacogenomics, variant annotation, ancestry estimation, drug safety, genome QC, PRS calculation, nutri-genomics, structural variants. Same audience question for the rest of the talk: what does it take to make panel B trustworthy? TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

<DeckBox class="section-label">

El nuevo cuello de botella
{.bare}

</DeckBox>

## El cuello de botella de validación: <DeckBox tag="span" class="red">fallo silencioso con apariencia plausible</DeckBox>

Los agentes de IA producen resultados <DeckBox tag="span" class="red">más rápido de lo que un humano puede verificarlos</DeckBox>.
{.s7}

<DeckBox class="s12">

<DeckBox class="card s10">

<DeckBox class="s8">

AUTOBA
{.bare}

</DeckBox>

Pipelines que omitían pasos críticos; herramienta incorrecta para el tipo de dato.
{.s2}

Zhou et al., _Adv. Sci._ 2024.
{.s9}

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

SINGLE-CELL AGENTS
{.bare}

</DeckBox>

Diseños experimentales incompletos; recomendaciones inconsistentes para consultas idénticas.
{.s2}

Zhou et al., _Brief. Bioinform._ 2025.
{.s9}

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

BOIKO ET AL. · NATURE 2023
{.bare}

</DeckBox>

Protocolos sintácticamente correctos, científicamente inválidos, que pasan controles básicos de ejecución.
{.s2}

Boiko et al., _Nature_ 624, 570–578 (2023).
{.s9}

</DeckBox>

<DeckBox class="card s10">

<DeckBox class="s8">

CLAWBIO EARLY AUDIT
{.bare}

</DeckBox>

Un skill devolvió silenciosamente <DeckBox tag="span" class="red">"todo normal" para 51 fármacos</DeckBox> sobre un fichero de entrada vacío.
{.s2}

Auditoría independiente (S. Kornilov, `clawbio_bench`{.s11}); ClawBio v0.5.0, Zenodo 2026.
{.s9}

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="highlight">Degradación silenciosa hacia resultados plausibles pero incorrectos.</DeckBox>
{.s13}

<DeckBox class="notes">

Each of these is from an independently developed system. The convergence is the point: this is structural, not a one-off bug. The 51-drug ClawBio incident is mine, surfaced by a community auditor. We discovered it because the platform is open. That's an argument for transparency. TIMING: 2 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

<DeckBox class="section-label">

Framework
{.bare}

</DeckBox>

## Un framework de validación por niveles

<DeckBox class="content">

![Calidad investigación Exploración de hipótesis Tests unitarios, todas las salidas revisadas Benchmarked Análisis publicables Referencias públicas (GIAB), métricas publicadas Calidad clínica Atención al paciente, informes diagnósticos Validación externa multicentro, paquetes firmados, CLIA/CAP Rigor de validación, consecuencia del error →](/docs/presentations/genomica-agentica-es/media/f1bef25533.svg){.s14}

<DeckBox class="three-col s20">

<DeckBox class="card s17">

### Calidad investigación {.green .s15}

- Exploración de hipótesis
- Tests unitarios, entradas adversarias
- Todas las salidas revisadas
- Falsos positivos tolerables
  {.s16}

</DeckBox>

<DeckBox class="card s18">

### Benchmarked {.accent .s15}

- Análisis publicables
- Referencias públicas (GIAB, scRNA-seq)
- Benchmarking independiente
- Métricas y modos de fallo publicados
  {.s16}

</DeckBox>

<DeckBox class="card s19">

### Calidad clínica {.purple .s15}

- Atención al paciente, informes diagnósticos
- Validación externa multicentro
- Alineamiento con FDA/EMA
- Paquetes de reproducibilidad firmados
- Cumplimiento CLIA/CAP
  {.s16}

</DeckBox>

</DeckBox>

&#8203;<DeckBox tag="span" class="accent">Validación proporcional a la consecuencia.</DeckBox> Las plataformas de agentes deben hacer cumplir los límites entre niveles y exponer <DeckBox tag="span" class="green">replay determinista</DeckBox>: la secuencia de decisiones registrada debe ser exactamente reproducible.
{.gap .center .s21}

Corpas, Fatumo y Guio. _Cell Genomics_ (en revisión), 2026 · Tabla 2.
{.gap .center .small .muted .s22}

</DeckBox>

<DeckBox class="notes">

This is the structural response to silent failure. The tiers are not prescriptive labels; they are calibrated to risk. A skill at research-grade can be invoked freely for hypothesis generation. The same skill cannot be invoked for clinical use without external multi-site validation, signed bundles, and deterministic replay. The next slides ask whether any currently shippable skill can satisfy clinical-grade. TIMING: 2 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

<DeckBox class="section-label">

La biblioteca de skills a prueba
{.bare}

</DeckBox>

## Claw<DeckBox tag="span" class="green">Bio</DeckBox> {.s23}

Una biblioteca de skills nativa para agentes, dedicada a la bioinformática.
{.s24}

Open-source · local-first · reproducible
{.s25}

<DeckBox class="s32">

<DeckBox class="s28">

<DeckBox class="s26">

76
{.bare}

</DeckBox>

<DeckBox class="s27">

skills
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s29">

876
{.bare}

</DeckBox>

<DeckBox class="s27">

estrellas en GitHub
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s30">

20+
{.bare}

</DeckBox>

<DeckBox class="s27">

contribuidores
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s28">

<DeckBox class="s31">

MIT
{.bare}

</DeckBox>

<DeckBox class="s27">

licencia
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s36">

&#8203;<DeckBox tag="span" class="s34">`pharmgx-reporter`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`variant-annotation`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`claw-ancestry-pca`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`gwas-prs`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`scrna-orchestrator`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`mendelian-randomisation`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`wes-clinical-report-en`{.s33}</DeckBox> <DeckBox tag="span" class="s34">`methylation-clock`{.s33}</DeckBox> <DeckBox tag="span" class="s35">+ 68 más</DeckBox>
{.bare}

</DeckBox>

`github.com/ClawBio/ClawBio`{.s33} · <DeckBox tag="span" class="s37">el artefacto bajo prueba en el benchmark empírico que viene a continuación.</DeckBox>
{.s38}

<DeckBox class="notes">

Hero slide. Establish ClawBio as a real, public, open-source artifact before the benchmark. The 76 skills span pharmacogenomics, variant annotation, ancestry/PCA, GWAS/PRS, single-cell, multi-omics, MR, clinical reporting (EN + ES). The benchmark in the next slides tests ONE skill: pharmgx-reporter. The framework slide above (tiered validation) is what ClawBio implements; this slide is the bridge between abstract framework and concrete empirical test. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="7">

<DeckBox class="section-label">

Pregunta empírica
{.bare}

</DeckBox>

## ¿Puede un `SKILL.md` en texto plano alcanzar calidad clínica?

- Dominio: <DeckBox tag="span" class="accent">farmacogenómica</DeckBox>. De genotipo a fenotipo a recomendación de fármaco, con la verdad de referencia en las guías CPIC.
- Riesgo: real. <DeckBox tag="span" class="red">DPYD rs3918290 T/T</DeckBox> + fluorouracilo estándar = potencialmente letal.
- Si la especificación no mejora la fiabilidad aquí, donde la guía es fija y las consecuencias se miden clínicamente, es improbable que ayude en dominios menos estructurados.
  {.s39}

Una prueba empírica: <DeckBox tag="span" class="green">¿cierra la especificación esa brecha?</DeckBox>
{.gap .s40}

<DeckBox class="notes">

Frame the question crisply: pharmacogenomics is the right test bed because the guideline is fixed (CPIC) and the stakes are clinically measurable. If specification does not help here, it does not help anywhere. Next slide: the experimental design. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="8">

<DeckBox class="section-label">

Diseño experimental
{.bare}

</DeckBox>

## &#8203;<DeckBox tag="span" class="green">26.730</DeckBox> evaluaciones: benchmark factorial de tres brazos

![9 LLM de frontera 5 proveedores × 110 casos CPIC Nivel A 21 marcadores · 35 pares gen-fármaco × 3 poblaciones EUR / AMR / AFR × 3 condiciones sin spec / RAG / con spec × 3 ejecuciones independientes test estocástico = 26.730 total evaluaciones DISEÑO FACTORIAL DE TRES BRAZOS Sin spec (prompt libre) · RAG (chunks CPIC recuperados) · con spec (SKILL.md ClawBio como contrato).](/docs/presentations/genomica-agentica-es/media/e7db88eb02.svg){.s41}

**Skill a prueba:**{.s42} `pharmgx-reporter`{.s43} · <DeckBox tag="span" class="s37">ClawBio v0.5.0 · genotipo → fenotipo → recomendación de fármaco</DeckBox>
{.s44}

**Modelos:**{.s42} Claude Opus 4, Sonnet 4 · GPT-5.2, GPT-4.1, o3, o4-mini · Gemini 2.5 Flash · DeepSeek V3 · Mistral Large 2.
{.s45}

<DeckBox class="notes">

Population contexts: European (Corpasome family WGS), admixed Latin American (Peruvian Genome Project, 109 WGS, 7 sub-populations), East African (Uganda Genome Resource, 6,407 WGS). Curated by Heinner Guio and Segun Fatumo respectively. The factorial design lets us isolate each factor: model, gene/test-case, population, treatment, run-to-run stochasticity. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

<DeckBox class="section-label">

Resultado 1 · sin especificación
{.bare}

</DeckBox>

## Los LLM de frontera por sí solos <DeckBox tag="span" class="red">no son de calidad clínica</DeckBox>

<DeckBox class="stat-grid">

<DeckBox class="stat">

<DeckBox class="num s46">

80,6%
{.bare}

</DeckBox>

<DeckBox class="label">

Exactitud media\
de fenotipo (A1)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s47">

62,8%
{.bare}

</DeckBox>

<DeckBox class="label">

Peor modelo\
(Gemini 2.5 Flash)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s47">

270
{.bare}

</DeckBox>

<DeckBox class="label">

Errores letales A3\
(de 1.096 celdas letales)
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="stat">

<DeckBox class="num s47">

82,7%
{.bare}

</DeckBox>

<DeckBox class="label">

Consistencia perfecta\
en 3 ejecuciones
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

- Mismo modelo, misma entrada, distintas ejecuciones: <DeckBox tag="span" class="red">deriva estocástica entre repeticiones</DeckBox>.
- "80% de exactitud" suena bien. <DeckBox tag="span" class="highlight">En la clase letal, ese promedio significa que aproximadamente 1 de cada 4 pacientes recibe una recomendación potencialmente letal (270 / 1.096 = 24,6%).</DeckBox>
- Modos de fallo: datos poblacionales fabulados, incumplimiento de formato, mala clasificación del estado metabolizador.
  {.s48}

La exactitud media esconde la cola. <DeckBox tag="span" class="red">La cola es lo que daña a los pacientes.</DeckBox>
{.gap .s13}

<DeckBox class="notes">

Average accuracy hides the tail. The tail is what gets people hurt. The consistency rate (82.7 percent) is computed as the fraction of model x test-case x population combinations where all 3 parsed runs returned an identical A1 score (2,359 of 2,853 evaluable combinations). Locked 3-of-3 replicate dataset, three-arm benchmark (Cell Genomics 2026, submitted). TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

<DeckBox class="section-label">

Resultado 1 · vista por modelo
{.bare}

</DeckBox>

## La especificación cierra la brecha en <DeckBox tag="span" class="green">todos los ejes Tier-A</DeckBox>

![Figure 2: Tier A clinical correctness, with vs without ClawBio specification](/docs/presentations/genomica-agentica-es/media/1445656d89.png){.fig-img .s49}
{.bare}

Tres ejes Tier A en 9 modelos: exactitud de fenotipo (A1), recomendación de fármaco (A2) y seguridad clínica de clase letal (A3). <DeckBox tag="span" class="muted">Gris = sin especificación</DeckBox>, dispersión amplia, barras de error largas (Gemini 2.5 Flash, o3 en recomendación de fármaco). <DeckBox tag="span" class="green">Verde = con especificación ClawBio</DeckBox>, mostrado aquí; el mecanismo de consistencia está en la siguiente diapositiva.
{.fig-caption}

<DeckBox class="notes">

The figure makes the variance visible: it is not just that some models are worse on average; the spread within each model on each axis is large. The error bars are 95% CIs across 3 runs × 3 populations × 12 cases = 36 trials per model per condition. TIMING: 1 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

<DeckBox class="section-label">

Resultado 2 · con especificación ClawBio
{.bare}

</DeckBox>

## La especificación elimina la <DeckBox tag="span" class="green">variación estocástica</DeckBox>

![SIN ESPECIFICACIÓN 82,7% consistencia 3 de 3 2.359 / 2.853 celdas RAG RAG (CPIC) 93,8% consistencia 3 de 3 2.676 / 2.853 celdas SKILL.md CON ESPECIFICACIÓN 100% en los 9 modelos 2.970 / 2.970 celdas MISMO MODELO · MISMA ENTRADA · MISMA SALIDA Evaluable = celdas (modelo, caso, población) con ≥2 de 3 ejecuciones parseables.](/docs/presentations/genomica-agentica-es/media/ba7c84d863.svg){.s50}

Mismo modelo, misma entrada, misma salida, en <DeckBox tag="span" class="green">todos los ejes Tier-A y todas las poblaciones</DeckBox>.
{.s51}

<DeckBox class="notes">

The headline number: stochastic drift drops from 17.3% (494 of 2,853 cells) under no\_spec to 6.2% under CPIC RAG, to 0% (2,970 of 2,970 cells) under specification. RAG closes most of the consistency gap but does not eliminate it; only contract execution is deterministic by construction. Locked 3-of-3 replicate dataset (Cell Genomics 2026, submitted). TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

<DeckBox class="section-label">

Resultado 2 · vista por celda
{.bare}

</DeckBox>

## &#8203;<DeckBox tag="span" class="green">Heatmap de consistencia</DeckBox> por modelo y caso

**Cómo leerlo:** filas = 9 modelos · columnas = 110 casos CPIC Nivel A · color de celda = % de 3 ejecuciones que devolvieron el fenotipo correcto (verde = 100%, rojo = 0%).
{.s52}

![Figure: Consistency heatmap, no_spec vs with_spec](/docs/presentations/genomica-agentica-es/media/44d09ee7ff.png){.fig-img .s53}
{.bare}

**Izquierda** sin spec: celdas rojas dispersas, mismo modelo, misma entrada, distintas ejecuciones que no coinciden. **Derecha** con especificación ClawBio: <DeckBox tag="span" class="green">el rojo desaparece por completo</DeckBox>. Cada celda en 9 modelos por 110 casos por 3 poblaciones devuelve el fenotipo correcto en cada ejecución.
{.fig-caption}

<DeckBox class="notes">

Red cells on the left are stochastic (same model, same input, different runs disagree). With spec they vanish entirely across all 8 models. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

<DeckBox class="section-label">

Resultado 3 · equidad
{.bare}

</DeckBox>

## Errores letales DPYD: <DeckBox tag="span" class="red">77</DeckBox> → <DeckBox tag="span" class="accent">26</DeckBox> → <DeckBox tag="span" class="green">0</DeckBox>

Casos letales DPYD (fluorouracilo, capecitabina) · 9 modelos · 3 ejecuciones · 3 poblaciones
{.s54}

![SIN ESPECIFICACIÓN prompt libre · sin contexto guía 77 errores letales / 161 RAG (CPIC) chunks de la guía recuperados 26 errores letales / 162 CON ESPECIFICACIÓN SKILL.md como contrato 0 errores letales / 162 SIN SPEC POR POBLACIÓN EUR 25 / 53 AMR 28 / 54 AFR 24 / 54 distribución uniforme ERRORES LETALES DE CLASE A3 EN CASOS DPYD RAG reduce un 66% · la especificación elimina el 100%](/docs/presentations/genomica-agentica-es/media/e2f2833952.svg){.s55}

La recuperación de la guía CPIC reduce, no elimina, los errores letales. <DeckBox tag="span" class="green">Sólo la ejecución del contrato los lleva a cero, en cada población.</DeckBox>
{.s56}

A3=0 en casos letales DPYD del benchmark de tres brazos (Cell Genomics 2026, enviado). Letalidad según la guía CPIC para DPYD (Henricks et al., _Clin Pharmacol Ther_ 2020; doi:10.1002/cpt.1830).
{.small .muted .s57}

<DeckBox class="notes">

Honest reframing of the locked 3-arm data. Earlier 2-arm v7 numbers showed "6 of 7 lethal errors non-European"; the locked dataset shows DPYD lethal A3 errors are roughly uniformly distributed across EUR/AMR/AFR (25 / 28 / 24 out of 53 / 54 / 54). The structural story is no longer "models default to European training data" (the data does not support that claim on this gene) but "RAG reduces lethal errors by \~66% but does not eliminate them; only contract execution gets to zero". Spec is uniformly safe across populations by construction. TIMING: 1.5 min.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="14">

<DeckBox class="section-label">

Tesis de cierre
{.bare}

</DeckBox>

## Cinco principios para una <DeckBox tag="span" class="green">genómica agéntica responsable</DeckBox>

<DeckBox class="s61">

<DeckBox class="s60">

<DeckBox class="s58">

01
{.bare}

</DeckBox>

<DeckBox class="s59">

La experiencia del dominio es irreducible
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

02
{.bare}

</DeckBox>

<DeckBox class="s59">

Validación proporcional a la consecuencia
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

03
{.bare}

</DeckBox>

<DeckBox class="s59">

La transparencia no es negociable
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

04
{.bare}

</DeckBox>

<DeckBox class="s59">

Skills testables por diseño
{.bare}

</DeckBox>

</DeckBox>

<DeckBox class="s60">

<DeckBox class="s58">

05
{.bare}

</DeckBox>

<DeckBox class="s59">

La equidad hay que diseñarla
{.bare}

</DeckBox>

</DeckBox>

</DeckBox>

<DeckBox class="s64">

<DeckBox class="s62">

TESIS CENTRAL
{.bare}

</DeckBox>

La genómica agéntica desplaza el cuello de botella de <DeckBox tag="span" class="muted">construir pipelines</DeckBox> a <DeckBox tag="span" class="green">validar</DeckBox>. Una especificación de skill en texto plano cumple dos de los tres requisitos de calidad clínica; <DeckBox tag="span" class="green">la validación externa multicentro es el trabajo pendiente</DeckBox>.
{.s63}

</DeckBox>

Corpas, Fatumo, Guio. _Cell Genomics_ (en revisión), 2026 · Corpas, Iacoangeli, Fatumo, Guio. _Briefings in Bioinformatics_, en envío 2026.
{.small .muted .s65}

<DeckBox class="notes">

Close on the central thesis, not on a pitch. Read the principles, then the closing line. The question is no longer whether agentic genomics will be adopted; it is whether the field will establish the standards required to make it trustworthy before it becomes ubiquitous. TIMING: 2 min, leaving 5 to 7 min Q&amp;A within the 30-min recorded slot.
{.bare}

</DeckBox>

</DeckSlide>

</SlideDeck>
