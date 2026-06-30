# HAND CONTROL

Controla tu PC con gestos de mano. Sin tocar el mouse ni el teclado.

---

## ¿Qué hace?

Abre la cámara de tu computador y detecta tu mano en tiempo real. Según qué dedos tengas levantados, el programa ejecuta una acción diferente:

| Gesto | Acción |
|---|---|
| ☝ Solo el índice | Mueve el cursor |
| ✌ Índice + medio (juntar puntas) | Hace clic |
| 👌 Pulgar + índice | Sube o baja el volumen |
| 🤙 Índice + meñique | Cambia de ventana (Alt + Tab) |
| ✊ Puño cerrado 2 segundos | Muestra el escritorio |

Además lleva un conteo de todos los clics que haces y lo muestra en la pantalla de control.

---

## ¿Cómo se usa?

1. Abre una terminal en la carpeta del proyecto y ejecuta:
   ```
   python server.py
   ```
2. Abre tu navegador y entra a:
   ```
   http://localhost:5000
   ```
3. Presiona **ENCENDER** — se abrirá la ventana de la cámara y ya puedes usar los gestos.
4. Cuando termines, presiona **APAGAR**.

---

## ¿Cómo está construido?

El proyecto tiene tres archivos principales que trabajan juntos:

```
hand_ai.py       ← el cerebro: detecta la mano y controla el PC
server.py        ← el puente: conecta la página web con hand_ai.py
index.html       ← la pantalla de control que ves en el navegador
```

**`hand_ai.py`**
Es el programa principal. Usa la cámara, analiza tu mano cuadro por cuadro y ejecuta las acciones (mover mouse, hacer clic, cambiar volumen, etc.). Guarda el conteo de clics en un archivo `clicks.json` para que no se pierda al cerrar.

**`server.py`**
Es un servidor pequeño que corre en tu computador. Recibe las órdenes de la página web ("encender", "apagar") y las ejecuta. También le dice a la página cuántos clics llevas leyendo el `clicks.json`.

**`index.html`**
Es la pantalla de control que abres en el navegador. Tiene los botones de encender y apagar, muestra si el programa está activo o no, y actualiza el contador de clics cada segundo en tiempo real.

---

## Librerías que usa el proyecto

**Para detectar la mano:**
- **MediaPipe** (de Google) — analiza la imagen de la cámara y encuentra los 21 puntos de la mano (nudillos, falanges, puntas de dedos)
- **OpenCV** — abre la cámara, lee cada fotograma y dibuja el esqueleto de la mano en pantalla

**Para controlar el PC:**
- **PyAutoGUI** — mueve el mouse y simula clics y combinaciones de teclas (Alt+Tab, Win+D)
- **pycaw** — controla el volumen del sistema en Windows
- **comtypes** — librería interna que necesita pycaw para comunicarse con Windows

**Para los cálculos:**
- **NumPy** — hace los cálculos matemáticos: convierte la posición del dedo en coordenadas del cursor y mapea la distancia entre dedos al nivel de volumen

**Para el servidor:**
- **http.server** — módulo que ya viene con Python, no hay que instalar nada extra. Lo usamos para crear el servidor local que conecta la página web con el programa

**El frontend no usa ninguna librería** — `index.html` está hecho con HTML, CSS y JavaScript puro.

---

## Requisitos

- Windows
- Python 3.10 o superior → https://www.python.org/downloads/
- Una cámara web
- El archivo `hand_landmarker.task` en la misma carpeta (modelo de detección de manos de Google MediaPipe → https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker)

Instala las dependencias con:
```
pip install opencv-python mediapipe numpy pyautogui pycaw comtypes
```
