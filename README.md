# 🗂️ Pico SD Card — MicroPython Driver

Driver robusto para tarjetas SD/SDHC/SDXC en **Raspberry Pi Pico** usando MicroPython vía SPI, con una aplicación de prueba interactiva.

---

## 📁 Archivos

| Archivo | Descripción |
|---|---|
| `sdcard.py` | Driver SPI bajo nivel para SD/SDHC/SDXC |
| `sd_test.py` | Aplicación de prueba con menú interactivo |

---

## 🔌 Conexiones de hardware

| Señal | Pin GPIO | Pin físico Pico |
|---|---|---|
| MOSI | GPIO 19 | Pin 25 |
| MISO | GPIO 16 | Pin 21 |
| SCK  | GPIO 18 | Pin 24 |
| CS   | GPIO 17 | Pin 22 |
| VCC  | 3.3V    | Pin 36 |
| GND  | GND     | Pin 38 |

> ⚠️ El módulo SD debe operar a **3.3 V**. No conectar directamente a 5 V.

---

## ⚙️ Características del driver (`sdcard.py`)

- Soporte para **SD, SDHC y SDXC**
- Detección automática del tipo de tarjeta vía **CMD8**
- Inicialización por **ACMD41** con timeout de 10 segundos
- Lectura y escritura de bloques simples y múltiples (CMD17/18 y CMD24/25)
- Pull-up en MISO y CS para evitar lecturas espurias
- Velocidad de comunicación configurable (por defecto 1 MHz post-init)
- Compatible con `uos.VfsFat` para montaje de sistema de archivos FAT

---

## 🚀 Inicio rápido

1. Copia `sdcard.py` y `sd_test.py` a la Pico (con Thonny, rshell o mpremote).
2. Ejecuta `sd_test.py` desde el REPL:

```python
import sd_test
```

O bien, renómbralo a `main.py` para que se ejecute automáticamente al encender.

---

## 🗒️ Menú de la aplicación

```
══════════════ Menú SD ══════════════
  1 - Crear archivo
  2 - Escribir línea
  3 - Leer archivo
  4 - Eliminar archivo
  5 - Listar archivos
  0 - Salir
═════════════════════════════════════
```

Todas las operaciones trabajan sobre `/sd/demo.txt`.

---

## 🔧 Personalización

Puedes cambiar los pines en las constantes al inicio de `sd_test.py`:

```python
PIN_MOSI = 19
PIN_MISO = 16
PIN_SCK  = 18
PIN_CS   = 17
```

Y ajustar el baudrate en la instanciación del driver (dentro de `init_sd()`):

```python
sd = sdcard.SDCard(spi, cs, baudrate=4_000_000)  # hasta ~25 MHz según tarjeta
```

---

## 📋 Requisitos

- Raspberry Pi Pico o Pico W
- MicroPython v1.20 o superior
- Tarjeta microSD formateada en **FAT32**
- Módulo adaptador microSD compatible con 3.3 V

---

## 📄 Licencia

Uso libre para proyectos personales y educativos.
