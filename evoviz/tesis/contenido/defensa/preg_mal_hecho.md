---
id: preg_mal_hecho
tipo: pregunta
orden: 14
titulo: ¿No estará mal programado el AOS sin estado?
corto: Si está mal programado
respuesta: Se revisó, y nada de lo que se encontró explica sus resultados. Sigue la regla de {{ref.thierens2005}}, sus corridas se repiten idénticas, y el mismo programa sube al doble péndulo de {{p10.idp.mala}} a {{p10.idp.ap}}. Tiene un defecto conocido, y corregirlo no lo hizo rendir más.
estado: listo
figura: ap_peores10
seccion: 26, 35.2
etiquetas: AP, programa, defecto, revisión
relacionados: ap, ap_mejorar, ap_peores10, reproducir
a_mano: 100, 10
---
## Si preguntan más
- El defecto: a veces pide borrar una neurona cuando no queda ninguna, y el hijo nace sin cambio. Les pasa a {{op.idp.ap.ninguno|v}} de cada 100 hijos en el doble péndulo, {{op.hopper.ap.ninguno|v}} en Hopper y {{op.walker.ap.ninguno|v}} en Walker2d.
- Sin ese defecto da {{def.h5.idp|vic}} veces lo que daba en el doble péndulo, {{def.h5.hopper|vic}} en Hopper y {{def.h5.walker|vic}} en Walker2d. No mejora en ninguno.
- Cada método se probó antes en un problema artificial con respuesta conocida. También se comprobó que, con una mezcla fija, cada operador sale con la frecuencia pedida.

## No se puede escribir
- Que no tiene fallas.
- Que el defecto da lo mismo. Con 10 semillas sólo se vería una diferencia grande.
