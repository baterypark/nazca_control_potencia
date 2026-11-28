# NAZCA · Control de potencia

Página web y sketch de Arduino para controlar **dos motores de forma individual**, de 0 a 100 %, en la maqueta del sistema de potencia del FSAE eléctrico de NAZCA.

**Abrir el panel:** https://baterypark.github.io/nazca_control_potencia/ (en Chrome o Edge)

![Panel de control](docs/panel.png)

## Contenido

| Archivo | Qué es |
|---|---|
| `arduino/controlDigitalMotorNAZCA1-2/controlDigitalMotorNAZCA1-2.ino` | Sketch: PWM por porcentaje en los pines 6 y 9, con apagado automático |
| `index.html` | Panel web (Web Serial): una barra por motor, confirmación del estado y botón de apagado |
| `control_motores.py` | La misma interfaz como app de escritorio en Python, por si no hay Chrome/Edge |

## Uso

1. Sube el sketch al Arduino desde el Arduino IDE (solo la primera vez).
2. Cierra el Monitor Serie del Arduino IDE.
3. Abre el link en **Chrome o Edge** en la laptop. Firefox y Safari no permiten usar el puerto USB desde una página.
4. Pulsa **Conectar**, elige el Arduino en la ventana del navegador y pulsa **Conectar** otra vez. Ambos motores arrancan en 0 %.

Alternativa sin navegador (Windows): `py -m pip install pyserial` y luego `py control_motores.py`.

## Protocolo serie (9600 baud, una línea por comando)

| Comando | Acción |
|---|---|
| `A<n>` | Motor 1 (pin 6) al `n` % · ej. `A45` |
| `B<n>` | Motor 2 (pin 9) al `n` % · ej. `B80` |
| `S` | Apaga ambos motores |
| `?` | Pide el estado |
| `P` | Latido del panel (activa el apagado automático) |

Arduino responde a cada comando válido con `M1:<n>|M2:<n>`.

El ciclo de trabajo PWM se calcula como $\text{PWM} = \text{round}\left(\frac{n \cdot 255}{100}\right)$.

## Seguridad

- El panel envía un latido cada 0,5 s. Si Arduino pasa **1,5 s** sin recibir comandos, apaga ambos motores por su cuenta, por ejemplo si se cuelga la PC o se desconecta el USB.
- Desde el Monitor Serie no se envía latido, así que el apagado automático no se activa y se puede probar a mano (fin de línea: "Nueva línea").
- Si se pierde la conexión y los motores siguen girando, corta su alimentación.

## Nota sobre los pines

En un Arduino Uno, el pin 6 genera PWM a $f \approx 980\ \text{Hz}$ y el pin 9 a $f \approx 490\ \text{Hz}$. Con el mismo porcentaje, los motores pueden responder un poco distinto. Para frecuencias iguales usa los pines 9 y 10.

## Paleta

`#003328` `#004f47` `#c9a34e` `#b8ab7c` · `#2c2c2c` `#f7faf7`
