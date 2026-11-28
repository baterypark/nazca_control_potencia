# NAZCA · Control de potencia

Panel de escritorio (Python + tkinter) y sketch de Arduino para controlar **dos motores de forma individual**, de 0 a 100 %, en la maqueta del sistema de potencia del FSAE eléctrico de NAZCA.

![Panel de control](docs/panel.png)

## Contenido

| Archivo | Qué es |
|---|---|
| `arduino/controlDigitalMotorNAZCA1-2/controlDigitalMotorNAZCA1-2.ino` | Sketch: PWM por porcentaje en los pines 6 y 9, con apagado automático |
| `control_motores.py` | Panel con una barra por motor, confirmación del estado y botón de apagado |

## Uso

1. Sube el sketch al Arduino desde el Arduino IDE.
2. Cierra el Monitor Serie.
3. En Windows:
   ```
   py -m pip install pyserial
   py control_motores.py
   ```
4. Elige el puerto y pulsa **Conectar**. Al conectar, ambos motores arrancan en 0 %.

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
- Si el panel pierde la conexión y los motores siguen girando, corta su alimentación.

## Nota sobre los pines

En un Arduino Uno, el pin 6 genera PWM a $f \approx 980\ \text{Hz}$ y el pin 9 a $f \approx 490\ \text{Hz}$. Con el mismo porcentaje, los motores pueden responder un poco distinto. Para frecuencias iguales usa los pines 9 y 10.

## Paleta

`#003328` `#004f47` `#c9a34e` `#b8ab7c` · `#2c2c2c` `#f7faf7`
