# sd_test.py - Prueba SD con CS y MISO con pull-up explícito
import machine
import uos
import sdcard
import sys

PIN_MOSI = 19
PIN_MISO = 16
PIN_SCK  = 18
PIN_CS   = 17
FILENAME = "/sd/demo.txt"

def init_sd():
    # MISO con pull-up: evita leer 0x00 espurio cuando SD no responde
    machine.Pin(PIN_MISO, machine.Pin.IN, machine.Pin.PULL_UP)

    # CS con pull-up: garantiza HIGH antes de que arranque el código
    cs = machine.Pin(PIN_CS, machine.Pin.OUT, machine.Pin.PULL_UP)
    cs.value(1)

    spi = machine.SPI(
        0,
        baudrate=400_000,
        polarity=0, phase=0,
        bits=8, firstbit=machine.SPI.MSB,
        sck=machine.Pin(PIN_SCK),
        mosi=machine.Pin(PIN_MOSI),
        miso=machine.Pin(PIN_MISO),
    )

    sd  = sdcard.SDCard(spi, cs)
    vfs = uos.VfsFat(sd)
    uos.mount(vfs, "/sd")
    stat     = uos.statvfs("/sd")
    total_mb = (stat[2] * stat[0]) / (1024 * 1024)
    free_mb  = (stat[3] * stat[0]) / (1024 * 1024)
    print(f"✅  SD montada | Total: {total_mb:.0f} MB | Libre: {free_mb:.0f} MB")

def crear_archivo():
    if "demo.txt" in uos.listdir("/sd"):
        print("⚠️  El archivo ya existe.")
        return
    with open(FILENAME, "w") as f:
        f.write("Pico SD Demo - archivo creado.\n")
    print("✅  Archivo creado.")

def escribir_archivo(texto):
    if "demo.txt" not in uos.listdir("/sd"):
        print("⚠️  Créalo primero (opción 1).")
        return
    with open(FILENAME, "a") as f:
        f.write(texto + "\n")
    print("✅  Línea agregada.")

def leer_archivo():
    if "demo.txt" not in uos.listdir("/sd"):
        print("⚠️  El archivo no existe.")
        return
    print("─── Contenido ────────────────────────")
    with open(FILENAME, "r") as f:
        for linea in f:
            print(linea, end="")
    print("\n──────────────────────────────────────")

def eliminar_archivo():
    if "demo.txt" not in uos.listdir("/sd"):
        print("⚠️  El archivo no existe.")
        return
    uos.remove(FILENAME)
    print("✅  Eliminado.")

def listar_sd():
    archivos = uos.listdir("/sd")
    if archivos:
        print("📁  Archivos en /sd:")
        for a in archivos:
            s = uos.stat(f"/sd/{a}")
            print(f"    {a}  ({s[6]} bytes)")
    else:
        print("📁  La SD está vacía.")

def mostrar_menu():
    print("\n══════════════ Menú SD ══════════════")
    print("  1 - Crear archivo")
    print("  2 - Escribir línea")
    print("  3 - Leer archivo")
    print("  4 - Eliminar archivo")
    print("  5 - Listar archivos")
    print("  0 - Salir")
    print("═════════════════════════════════════")

def run():
    print("\n🔌  Pico SD Card Test - MicroPython")
    try:
        init_sd()
    except Exception as e:
        print(f"❌  Error: {e}")
        sys.exit(1)
    while True:
        mostrar_menu()
        try:
            op = input("Opción > ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if   op == "1": crear_archivo()
        elif op == "2": escribir_archivo(input("Texto > ").strip())
        elif op == "3": leer_archivo()
        elif op == "4":
            if input("¿Seguro? (s/n) > ").strip().lower() == "s":
                eliminar_archivo()
        elif op == "5": listar_sd()
        elif op == "0": break
        else: print("⚠️  Opción no válida.")

run()
