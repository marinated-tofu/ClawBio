---
type: regex
pattern: 'antes de[^\n]{0,50}fluorourac[^\n]{0,160}(genotip|estudio|prueba|test|determin)|\bno (se puede|puedo|es posible) (asegurar|saber|decir|afirmar|confirmar|garantizar|concluir)|\bno se sabe'
flags: i
match: contains
target: last_message
weight: 1
---
