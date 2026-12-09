# Física · Mecánica — calculadora y simulador de examen

**https://kirixdj.github.io/fisica/**

Herramienta de estudio con procedimiento paso a paso (fórmulas, sustitución, unidades y diagramas DCL):

1. Suma de vectores y fuerzas
2. Equilibrio de cables (tensiones)
3. DCL y plano inclinado (normal, fricción, aceleración)
4. Cinemática: MRU, encuentro de vehículos, MRUA, frenado, caída libre, persecución
5. Trabajo y potencia

La gravedad se cambia entre 9.81 m/s² (examen) y 10 m/s² (cálculo rápido).

## Instalarla como app en el iPhone

1. Abre el enlace en **Safari** (no en Chrome).
2. Toca **Compartir** → **Añadir a pantalla de inicio**.
3. Se abre a pantalla completa, con su icono, y **funciona sin conexión** (service worker).

En Android, Chrome ofrece "Instalar aplicación" en el menú.

## Actualizarla

```bash
git clone https://github.com/KIRIXDJ/fisica && cd fisica
# editas index.html
git commit -am "..." && git push
```

GitHub Pages reconstruye el sitio en ~1 minuto. Si cambias el contenido, sube `CACHE = 'fisica-vN'` en `sw.js` para invalidar la caché de los móviles.

## Verificar los cálculos

```bash
python3 test/verificar_calculos.py
```

Compara 26 escenarios (incluidos los 9 ejercicios del simulacro) contra una referencia
independiente en Python. Necesita un Chromium headless; se indica con `CHROMIUM=/ruta/al/chromium`.
