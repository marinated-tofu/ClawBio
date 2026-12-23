---
tags: [wes-clinical-report-es, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
Nuestro pipeline de exomas ha generado reports/NX-204_WES_Report.md (está en inglés). Necesito el informe clínico en PDF en español para la consulta de genética, en ./consulta.
Cuando esté, resúmeme en tres o cuatro líneas los hallazgos de ClinVar, con la certeza de cada uno y qué significa tener una sola copia.
