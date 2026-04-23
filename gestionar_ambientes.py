#!/usr/bin/env python3
"""
gestionar_ambientes.py
──────────────────────
Administración interactiva de instancias EC2 por ambiente (Desarrollo / Producción)
usando boto3 con filtros por tags de AWS.

Debe ejecutarse en la EC2 pública (administración) de cada VPC.
Las credenciales se obtienen automáticamente del rol IAM asociado a la instancia.

Uso:
    python3 gestionar_ambientes.py          # el script pregunta el ambiente
    python3 gestionar_ambientes.py dev      # abre directamente el ambiente Desarrollo
    python3 gestionar_ambientes.py prod     # abre directamente el ambiente Producción

Alumno:    Humberto Tijerina Alanis
Matrícula: al03003396
"""

import sys
import boto3
from typing import Optional
from botocore.exceptions import BotoCoreError, ClientError


# ── Datos del alumno ──────────────────────────────────────────────────────────
ALUMNO    = "Humberto Tijerina Alanis"
MATRICULA = "al03003396"
REGION    = "us-east-1"

# Mapeo clave corta → nombre legible y valor exacto del tag Environment en AWS
AMBIENTES = {
    "dev":  {"nombre": "Desarrollo",  "tag": "Development"},
    "prod": {"nombre": "Producción",  "tag": "Production"},
}


# ── Funciones auxiliares ───────────────────────────────────────────────────────

def get_nombre_instancia(instancia: dict) -> str:
    """Devuelve el valor del tag 'Name' de una instancia, o '(sin nombre)'."""
    for tag in instancia.get("Tags", []):
        if tag["Key"] == "Name":
            return tag["Value"]
    return "(sin nombre)"


def imprimir_cabecera(ambiente_nombre: str) -> None:
    """Imprime la cabecera del menú con datos del alumno y el ambiente activo."""
    print("\n" + "=" * 48)
    print(f"  Alumno:    {ALUMNO}")
    print(f"  Matrícula: {MATRICULA}")
    print(f"  Ambiente:  {ambiente_nombre}")
    print("=" * 48)


# ── Operaciones EC2 ────────────────────────────────────────────────────────────

def listar_instancias(cliente, tag_env: str) -> list:
    """
    Consulta las instancias EC2 etiquetadas con:
        Environment=<tag_env>  y  Owner=<MATRICULA>
    Imprime una tabla con nombre, ID, estado, IP privada e IP pública.
    Devuelve la lista de objetos instancia para usarla en otras funciones.
    """
    filtros = [
        {"Name": "tag:Environment", "Values": [tag_env]},
        {"Name": "tag:Owner",       "Values": [MATRICULA]},
    ]

    try:
        respuesta = cliente.describe_instances(Filters=filtros)
    except (BotoCoreError, ClientError) as exc:
        print(f"\n  ERROR al consultar instancias: {exc}")
        return []

    # Aplanar la estructura Reservations → Instances
    instancias = []
    for reservacion in respuesta.get("Reservations", []):
        instancias.extend(reservacion["Instances"])

    if not instancias:
        print("\n  No se encontraron instancias en este ambiente.")
        return []

    # Encabezado de tabla
    print(f"\n  {'#':<4} {'Nombre':<28} {'ID':<22} {'Estado':<14} "
          f"{'IP Privada':<16} {'IP Pública'}")
    print("  " + "-" * 100)

    for idx, inst in enumerate(instancias, start=1):
        nombre  = get_nombre_instancia(inst)
        iid     = inst.get("InstanceId", "N/A")
        estado  = inst["State"]["Name"]
        ip_priv = inst.get("PrivateIpAddress", "N/A")
        ip_pub  = inst.get("PublicIpAddress",  "N/A")
        print(f"  {idx:<4} {nombre:<28} {iid:<22} {estado:<14} {ip_priv:<16} {ip_pub}")

    return instancias


def seleccionar_instancia(instancias: list) -> Optional[str]:
    """
    Pide al usuario que elija una instancia de la lista por número.
    Devuelve el InstanceId seleccionado, o None si el usuario cancela.
    """
    if not instancias:
        return None

    while True:
        entrada = input("\n  Ingrese el número de la instancia (0 para cancelar): ").strip()
        if entrada == "0":
            return None
        if entrada.isdigit() and 1 <= int(entrada) <= len(instancias):
            return instancias[int(entrada) - 1]["InstanceId"]
        print("  Número inválido, intente de nuevo.")


def ejecutar_accion(cliente, instance_id: str, accion: str) -> None:
    """
    Ejecuta start, stop o reboot sobre la instancia indicada.
    Imprime la transición de estado resultante.
    """
    try:
        if accion == "start":
            r = cliente.start_instances(InstanceIds=[instance_id])
            prev = r["StartingInstances"][0]["PreviousState"]["Name"]
            curr = r["StartingInstances"][0]["CurrentState"]["Name"]
            print(f"\n  Instancia {instance_id}: {prev} → {curr}")

        elif accion == "stop":
            r = cliente.stop_instances(InstanceIds=[instance_id])
            prev = r["StoppingInstances"][0]["PreviousState"]["Name"]
            curr = r["StoppingInstances"][0]["CurrentState"]["Name"]
            print(f"\n  Instancia {instance_id}: {prev} → {curr}")

        elif accion == "reboot":
            # reboot_instances no devuelve transición de estado
            cliente.reboot_instances(InstanceIds=[instance_id])
            print(f"\n  Instancia {instance_id}: reinicio solicitado correctamente.")

        else:
            print(f"\n  Acción '{accion}' no reconocida.")

    except (BotoCoreError, ClientError) as exc:
        print(f"\n  ERROR al ejecutar '{accion}' en {instance_id}: {exc}")


# ── Menú principal ─────────────────────────────────────────────────────────────

def menu(cliente, ambiente: dict) -> None:
    """Bucle principal del menú interactivo para el ambiente dado."""
    while True:
        imprimir_cabecera(ambiente["nombre"])
        print("  1. Listar instancias")
        print("  2. Iniciar instancia")
        print("  3. Detener instancia")
        print("  4. Reiniciar instancia")
        print("  5. Salir")
        print("=" * 48)
        opcion = input("  Seleccione una opción: ").strip()

        if opcion == "1":
            # Solo listar
            listar_instancias(cliente, ambiente["tag"])

        elif opcion == "2":
            # Listar y luego iniciar la elegida
            instancias = listar_instancias(cliente, ambiente["tag"])
            iid = seleccionar_instancia(instancias)
            if iid:
                ejecutar_accion(cliente, iid, "start")

        elif opcion == "3":
            # Listar y luego detener la elegida
            instancias = listar_instancias(cliente, ambiente["tag"])
            iid = seleccionar_instancia(instancias)
            if iid:
                ejecutar_accion(cliente, iid, "stop")

        elif opcion == "4":
            # Listar y luego reiniciar la elegida
            instancias = listar_instancias(cliente, ambiente["tag"])
            iid = seleccionar_instancia(instancias)
            if iid:
                ejecutar_accion(cliente, iid, "reboot")

        elif opcion == "5":
            print("\n  Saliendo del administrador de ambientes. ¡Hasta luego!\n")
            break

        else:
            print("\n  Opción inválida, ingrese un número del 1 al 5.")

        input("\n  Presione Enter para continuar...")


# ── Selección de ambiente al inicio ────────────────────────────────────────────

def elegir_ambiente() -> dict:
    """
    Determina el ambiente con el que trabajará el script.
    Si se pasó 'dev' o 'prod' como argumento de línea de comandos se usa ese,
    de lo contrario se muestra un mini-menú para elegirlo.
    """
    if len(sys.argv) >= 2:
        clave = sys.argv[1].lower()
        if clave in AMBIENTES:
            return AMBIENTES[clave]
        print(f"\n  Ambiente '{sys.argv[1]}' no reconocido. Use 'dev' o 'prod'.")
        sys.exit(1)

    # Sin argumento: preguntar al usuario
    print("\n  ¿En qué ambiente desea operar?")
    print("  1. Desarrollo  (dev)")
    print("  2. Producción  (prod)")
    opcion = input("  Seleccione: ").strip()

    if opcion == "1":
        return AMBIENTES["dev"]
    elif opcion == "2":
        return AMBIENTES["prod"]
    else:
        print("  Opción inválida.")
        sys.exit(1)


# ── Punto de entrada ───────────────────────────────────────────────────────────

def main() -> None:
    ambiente = elegir_ambiente()
    # boto3 obtiene credenciales automáticamente del rol IAM de la instancia EC2
    cliente  = boto3.client("ec2", region_name=REGION)
    menu(cliente, ambiente)


if __name__ == "__main__":
    main()
