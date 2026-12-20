---
title: 'Hackathon ClawBio Madrid | Agentes de IA para Salud y Genómica | 20 mayo 2026'
description: 'Slides: Hackathon ClawBio Madrid | Agentes de IA para Salud y Genómica | 20 mayo 2026.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/hackathon-madrid-mayo-2026.css'
</script>

<SlideDeck :total="20" class="cb-deck--hackathon-madrid-mayo-2026" lang="es">

<DeckSlide :n="0" class="title-slide center">

<DeckBox class="title-badge">

![ClawBio logo](/docs/assets/clawbio-logo.jpeg)Hackathon ClawBio Madrid
{.bare}

</DeckBox>

# Genómica _Agéntica_

Agentes de IA para Salud y Genómica
{.big}

Dr. Manuel Corpas, University of Westminster, 20 de mayo de 2026, Madrid

</DeckSlide>

<DeckSlide :n="1">

## Ingeniería agéntica: la nueva frontera

La biología se ha convertido en una ciencia saturada de datos. Las herramientas para analizarlos no han seguido el ritmo.
{.big .bright}

Un solo genoma humano produce tres mil millones de pares de bases. La interpretación clínica requiere alineamiento, llamada de variantes, anotación funcional, cruce con la literatura y síntesis en informes accionables. Cada paso depende de software especializado con sus propias dependencias, historiales de versión y requisitos de configuración.

Los gestores de flujos de trabajo (Nextflow, Snakemake, Galaxy) surgieron porque la orquestación manual es insostenible. Aun así, un biólogo que quiera analizar sus propios datos de secuenciación debe aprender a programar, contratar a alguien que sepa, o depender de interfaces gráficas que pueden no soportar el análisis que necesita.

</DeckSlide>

<DeckSlide :n="2">

## Los modelos ya son suficientemente buenos. El arnés, no.

Los LLM modernos pueden escribir, depurar y ejecutar código. Pueden planificar operaciones de varios pasos, adaptarse en función de resultados intermedios y coordinar decenas de herramientas.

Pero un LLM de propósito general generando código de bioinformática desde cero es poco fiable. La salida varía entre sesiones. Carece de la especificidad que los expertos del dominio incorporan a los flujos de trabajo durante años. Alucina asociaciones gen-fármaco e inventa clasificaciones de variantes.

<DeckBox class="callout danger">

**El problema no es el modelo.** El problema es el arnés: qué restringe al modelo, qué herramientas puede invocar, qué barreras evitan errores silenciosos. La ingeniería agéntica es la disciplina de construir ese arnés.

</DeckBox>

</DeckSlide>

<DeckSlide :n="3">

## ¿Qué es la IA agéntica?

La primera ola de LLM en ciencias de la vida fue **recuperación de información**: resumir artículos, responder preguntas sobre rutas metabólicas, extraer datos estructurados de texto. Útil, pero incremental.

La segunda ola es cualitativamente distinta. Cuando se conectan a sistemas de archivos, bases de datos y herramientas de línea de comandos, los LLM se convierten en **agentes autónomos** que planifican operaciones de varios pasos, las ejecutan y se adaptan en función de resultados intermedios.

<DeckBox class="callout">

**El cambio:** de una IA que _te cuenta cosas_ a una IA que _hace cosas_. El papel del investigador pasa de construir el análisis a evaluarlo.

</DeckBox>

</DeckSlide>

<DeckSlide :n="4">

## ¿Qué es un agente?

> La genómica agéntica es el uso de agentes de IA autónomos, impulsados por grandes modelos de lenguaje y operando dentro de bibliotecas de skills restringidas al dominio, para descubrir, planificar, ejecutar y refinar de forma iterativa análisis genómicos de varios pasos, en los que el agente decide en tiempo de ejecución sobre la selección de herramientas, la parametrización, el manejo de errores y la evaluación de resultados.

Corpas, Fatumo, Guio. "Agentic Genomics: From Pipeline Automation to Autonomous Validation."
{.s1}

Cuatro condiciones necesarias: **autonomía** (decisiones en tiempo de ejecución), **restricción al dominio** (bibliotecas de skills, no código ad hoc), **refinamiento iterativo** (diagnóstico y auto-reparación de errores) y **mediación en lenguaje natural** (no se requiere programar).
{.s2}

</DeckSlide>

<DeckSlide :n="5">

## ¿Cómo funciona?

<DeckBox class="compare">

<DeckBox class="compare-col old">

### Flujo tradicional {.red}

- El investigador escribe el código
- Configura las herramientas a mano
- Ejecuta el pipeline
- Interpreta los resultados

**Cuello de botella: producir código**{.red}

</DeckBox>

<DeckBox class="compare-col new">

### Flujo agéntico {.green}

- El investigador describe la intención en lenguaje natural
- El agente descubre y ejecuta skills de una biblioteca
- El agente gestiona errores y se adapta
- El investigador valida los resultados

**Cuello de botella: validación y juicio**{.green}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="6">

## ¿Por qué resulta útil?

| Métrica                          | Dirigido por persona                            | Mediado por agente                           |
| -------------------------------- | ----------------------------------------------- | -------------------------------------------- |
| **Tiempo de puesta en marcha**   | 2 a 4 horas                                     | 5 a 15 minutos                               |
| **Supervisión requerida**        | Continua                                        | Mínima (el agente gestiona errores)          |
| **Reproducibilidad**             | Variable                                        | Alta (la especificación del skill es fija)   |
| **Recuperación ante errores**    | Depuración manual                               | Diagnóstico y reparación automáticos         |
| **Experiencia previa necesaria** | Formación en bioinformática                     | Conocimiento del dominio para validar        |
| **Modo principal de fallo**      | Errores de configuración, conflictos de versión | Errores silenciosos con apariencia plausible |

Análisis comparativo sobre flujos de exoma y scRNA-seq (Corpas, Fatumo, Guio).
{.s3}

</DeckSlide>

<DeckSlide :n="7" class="section-slide center">

# ¿Cómo se aplica esto a la _genómica_?

</DeckSlide>

<DeckSlide :n="8">

## ¿Qué es ClawBio?

Un toolkit open-source de skills para agentes de IA aplicados al análisis genómico.
{.big .bright}

Un skill es una unidad autocontenida y versionada de funcionalidad bioinformática: un contrato SKILL.md que encapsula código, configuración, referencias a datos, especificaciones de entrada y salida, y suites de tests. La IA lee el contrato; nunca lo sobrescribe.

<DeckBox class="stats s2">

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">40+</DeckBox><DeckBox tag="span" class="label">skills bioinformáticos</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">750+</DeckBox><DeckBox tag="span" class="label">estrellas en GitHub</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">200</DeckBox><DeckBox tag="span" class="label">plazas hoy en Madrid</DeckBox>
{.bare}

</DeckBox>

<DeckBox class="stat">

&#8203;<DeckBox tag="span" class="num">0</DeckBox><DeckBox tag="span" class="label">coste</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

## Tracks del hackathon de hoy

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### Desarrollo de nuevos skills

Añade un skill bioinformático a ClawBio: anotación de variantes, análisis de rutas, informes clínicos, farmacogenómica, o tu propia idea.

</DeckBox>

<DeckBox class="card">

### Flujos de trabajo con agentes

Encadena varios skills para resolver una pregunta genómica de varios pasos, de la muestra al informe.

</DeckBox>

<DeckBox class="card">

### Equidad y acceso

Usa el framework HEIM de puntuación de equidad para auditar brechas de representación en datasets genómicos.

</DeckBox>

</DeckBox>

<DeckBox class="callout s2">

**No se requiere experiencia previa en bioinformática.** Emparejamos expertos del dominio con personas que saben programar. Trae portátil y ganas de aprender.

</DeckBox>

</DeckSlide>

<DeckSlide :n="10">

## ¿Cuáles son las limitaciones?

La genómica agéntica reduce la barrera para _generar_ análisis. No reduce la barrera para _evaluarlos_.

<DeckBox class="card-grid s2">

<DeckBox class="card">

### Errores silenciosos plausibles

El modo de fallo principal: resultados que parecen correctos pero no lo son. Un skill devolvió "todo normal" en farmacogenómica para un archivo de entrada vacío.

</DeckBox>

<DeckBox class="card">

### Alucinación

Los agentes pueden citar asociaciones gen-enfermedad inexistentes, fabricar referencias o generar anotaciones que mezclan loci no relacionados.

</DeckBox>

<DeckBox class="card">

### Sesgo de equidad

Los agentes recurren por defecto a recursos de ancestría europea. El 86% de los datos GWAS son europeos. La genómica agéntica puede automatizar sesgos existentes a escala.

</DeckBox>

<DeckBox class="card">

### Brecha de validación

La experiencia del dominio que se construye en años no se atajan con IA. Un usuario novato no detectará los errores que sí vería un analista experimentado.

</DeckBox>

</DeckBox>

<DeckBox class="callout warn s2">

**La democratización es real, pero parcial.** Amplía la capacidad de producir; no amplía la capacidad de juzgar.

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

## Democratizando la genómica

La barrera de infraestructura ya no existe.
{.big .bright}

<DeckBox class="card-grid">

<DeckBox class="card">

### Sin HPC

Todo corre en tu propio portátil o en Google Colab gratuito.

</DeckBox>

<DeckBox class="card">

### Sin acuerdos de acceso a datos

Las estadísticas resumen son públicas. Sin solicitudes, sin esperas.

</DeckBox>

<DeckBox class="card">

### Sin equipo de bioinformática

ClawBio envuelve el pipeline completo. Un comando por análisis.

</DeckBox>

<DeckBox class="card">

### Sin coste

Licencia MIT. Bases de datos públicas. Cero gasto en infraestructura.

</DeckBox>

</DeckBox>

<DeckBox class="callout">

**Un investigador en Lima, Kampala o Madrid puede correr los mismos análisis que uno en el Broad Institute. Hoy.**

</DeckBox>

</DeckSlide>

<DeckSlide :n="12">

## Pensado con el Sur Global en mente

Este hackathon se apoya en investigación desarrollada con **Prof. Segun Fatumo** (Queen Mary University of London, PHURI) y la red LatinOMICS, en torno a eliminar las barreras que mantienen la genómica concentrada en instituciones ricas:

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### Infraestructura HPC

Reemplazada por portátil o Google Colab. Cero setup, cero coste, funciona en cualquier sitio con navegador.

</DeckBox>

<DeckBox class="card">

### Acceso a datos

Las estadísticas resumen públicas cubren la mayoría de análisis comunes. Sin filtros institucionales.

</DeckBox>

<DeckBox class="card">

### Formación

Talleres abiertos, materiales abiertos, código abierto. Cualquier investigador puede correr análisis con calidad publicable.

</DeckBox>

</DeckBox>

<DeckBox class="callout">

**Mañana y pasado, en esta misma sede, el III Congreso Español de Medicina Genómica incluye la sesión LatinOMICS 2 completa y la Declaración de Medellín.**

</DeckBox>

</DeckSlide>

<DeckSlide :n="13" class="section-slide center">

Manos a la obra
{.big .s4}

# ¿Cómo _empiezo_?

Instala ClawBio y entra en el grupo de WhatsApp
{.big}

</DeckSlide>

<DeckSlide :n="14">

## Programa de hoy

| Hora      | Qué pasa                                       |
| --------- | ---------------------------------------------- |
| **12:00** | Llegada y registro                             |
| **12:30** | Introducción a ClawBio y briefing de los retos |
| **13:00** | Formación de equipos y comienza el hackathon   |
| **15:00** | Pausa café                                     |
| **15:15** | Continúa el hackathon                          |
| **16:30** | Demos y evaluación                             |
| **17:30** | Premios y networking                           |
| **18:00** | Cierre                                         |

<DeckBox class="callout">

**Premios:** mejor nuevo skill, mejor flujo de trabajo con agentes y mejor hack de equidad. Detalles a las 16:30.

</DeckBox>

</DeckSlide>

<DeckSlide :n="15">

## Cómo empezar ahora mismo

Tres enlaces, abre cada uno en una pestaña nueva:
{.big .bright}

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### Introducción a ClawBio

Presentación técnica en castellano sobre genómica agéntica, validación y el benchmark de farmacogenómica.

[presentations/genomica-agentica-es](https://docs.clawbio.ai/presentations/genomica-agentica-es/){.s4}
{.s5}

</DeckBox>

<DeckBox class="card">

### Taller práctico

Anota un genoma humano real en Google Colab. Sin instalación. En castellano.

[tutorials/variant-interpretation-workshop-es](https://docs.clawbio.ai/tutorials/variant-interpretation-workshop-es/){.s4}
{.s5}

</DeckBox>

<DeckBox class="card">

### Repositorio de ClawBio

El código que vais a extender hoy. Pon estrella, clona, instala.

[github\.com/ClawBio/ClawBio](https://github.com/ClawBio/ClawBio){.s4}
{.s5}

</DeckBox>

</DeckBox>

<DeckBox class="callout s2">

**Grupo de WhatsApp del hackathon:** [chat.whatsapp.com/FInuUxJa00G7Ql3T28kW4I](https://chat.whatsapp.com/FInuUxJa00G7Ql3T28kW4I){.s4}. Comparte ahí cualquier duda y los enlaces a tu repo.

</DeckBox>

</DeckSlide>

<DeckSlide :n="16">

## Mensajes para llevarte a casa

1. **La IA acelera los pasos mecánicos**, pero la experiencia del dominio en biología molecular, genética y contexto clínico sigue siendo imprescindible.
2. **La farmacogenómica salva vidas hoy.** Interacciones como warfarina/CYP2C9/VKORC1 ya están implementadas en hospitales.
3. **"Aún no lo sabemos" es una respuesta válida.** Más de la mitad de las variantes son de significado incierto. La incertidumbre honesta es una fortaleza.
4. **El análisis transancestral no es opcional.** Comprueba siempre si los hallazgos se transfieren entre poblaciones.
5. **La infraestructura ya no es la barrera.** ClawBio en tu portátil más Google Colab dan análisis de calidad publicable, gratis, en cualquier sitio.

</DeckSlide>

<DeckSlide :n="17">

## Únete a la comunidad

<DeckBox class="card-grid three s2">

<DeckBox class="card">

### WhatsApp

Únete al grupo para dudas, actualizaciones y futuros eventos.

[Grupo de WhatsApp](https://chat.whatsapp.com/FInuUxJa00G7Ql3T28kW4I){.s4}
{.s5}

</DeckBox>

<DeckBox class="card">

### Discord

Habla con RoboTerri, comparte resultados y colabora con otros usuarios.

[Servidor de Discord](https://discord.gg/DHpmptyv){.s4}
{.s5}

</DeckBox>

<DeckBox class="card">

### GitHub

Pon estrella al repo, abre issues, contribuye skills. Todo bajo licencia MIT.

[ClawBio/ClawBio](https://github.com/ClawBio/ClawBio){.s4}
{.s5}

</DeckBox>

</DeckBox>

</DeckSlide>

<DeckSlide :n="18">

## Mañana y pasado, en esta misma sede

III Congreso Español de Medicina Genómica, 21 y 22 de mayo.
{.big .bright}

Si ya estás en Madrid, dos días más cubren tres tracks: medicina genómica clínica, LatinOMICS y IA con infraestructuras europeas.

<DeckBox class="card-grid s2">

<DeckBox class="card">

### Ponentes destacados

Ángel Carracedo (USC), Alfonso Valencia (BSC), Khalid Fakhro (Sidra Medicine, Qatar), Carmen Ayuso (Fundación Jiménez Díaz), Pablo Lapunzina (La Paz), Alfredo Iacoangeli (KCL), Silvia Alvarez (Regeneron).

</DeckBox>

<DeckBox class="card">

### Precios reducidos

Presencial 95 EUR, online 60 EUR. Precio único, sin categorías.

</DeckBox>

</DeckBox>

<DeckBox class="callout s2">

**Inscripción:** [congresogenomica.com/inscripcion](https://congresogenomica.com/inscripcion/){.s4} \| **Programa:** [congresogenomica.com/programa\_congreso](https://congresogenomica.com/programa_congreso/){.s4}

</DeckBox>

</DeckSlide>

<DeckSlide :n="19" class="center">

## Recursos

| Recurso                                 | Enlace                                                                                                                     |
| --------------------------------------- | -------------------------------------------------------------------------------------------------------------------------- |
| Esta presentación (hackathon)           | [presentations/hackathon-madrid-mayo-2026](https://docs.clawbio.ai/presentations/hackathon-madrid-mayo-2026/){.s4}         |
| Introducción a ClawBio (charla técnica) | [presentations/genomica-agentica-es](https://docs.clawbio.ai/presentations/genomica-agentica-es/){.s4}                     |
| Taller práctico (Colab + código)        | [tutorials/variant-interpretation-workshop-es](https://docs.clawbio.ai/tutorials/variant-interpretation-workshop-es/){.s4} |
| ClawBio en GitHub                       | [github\.com/ClawBio/ClawBio](https://github.com/ClawBio/ClawBio){.s4}                                                     |
| Corpasome (Zenodo)                      | [doi:10.5281/zenodo.19297389](https://doi.org/10.5281/zenodo.19297389){.s4}                                                |
| Grupo de WhatsApp                       | [WhatsApp](https://chat.whatsapp.com/FInuUxJa00G7Ql3T28kW4I){.s4}                                                          |
| Congreso Genómica 2026                  | [congresogenomica.com](https://congresogenomica.com/inscripcion/){.s4}                                                     |

**github\.com/ClawBio/ClawBio**{.green .s6}
{.s7}

</DeckSlide>

</SlideDeck>
