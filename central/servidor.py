
import argparse
import json
import socket
import threading
import time
import random

from comun.protocolo import enviar_tcp, recibir_tcp, enviar_udp


ocupacion = {"A": 0, "B": 0, "C": 0}
capacidad = {"A": 10, "B": 20, "C": 10}

bloqueadas = set()
vehiculos = {}
historial = []

clientes_panel = set()
garitas = {}

secuencia = 0
lock = threading.Lock()

udp_servidor = None
PERDIDA = 0.0
INTERVALO_INACTIVIDAD = 6


def procesar_evento(mensaje):
    placa = mensaje.get("placa")
    tipo = mensaje.get("evento")
    zona = mensaje.get("zona")

    if not placa or zona not in ocupacion:
        return {"tipo": "NACK", "motivo": "Datos inválidos"}

    with lock:
        if tipo == "ENTRADA":

            if zona in bloqueadas:
                return {"tipo": "NACK", "motivo": "Zona bloqueada"}

            if ocupacion[zona] >= capacidad[zona]:
                return {"tipo": "NACK", "motivo": "Zona llena"}

            if placa in vehiculos:
                return {"tipo": "NACK", "motivo": "Vehículo ya registrado"}

            vehiculos[placa] = zona
            ocupacion[zona] += 1

        elif tipo == "SALIDA":

            if placa not in vehiculos:
                return {"tipo": "NACK", "motivo": "No existe entrada previa"}

            if vehiculos[placa] != zona:
                return {"tipo": "NACK", "motivo": "Zona incorrecta para la salida"}

            ocupacion[zona] -= 1
            del vehiculos[placa]

        else:
            return {"tipo": "ERROR", "motivo": "Evento desconocido"}

        historial.append({
            "placa": placa,
            "tipo": tipo,
            "zona": zona,
            "fecha": time.strftime("%Y-%m-%d %H:%M:%S")
        })

    publicar_estado()

    return {
        "tipo": "ACK",
        "mensaje": "Evento aceptado"
    }


def obtener_estado():
    with lock:
        return {
            "tipo": "ESTADO",
            "ocupacion": ocupacion.copy(),
            "capacidad": capacidad.copy(),
            "bloqueadas": list(bloqueadas),
            "garitas": {
                nombre: datos["estado"]
                for nombre, datos in garitas.items()
            }
        }


def publicar_estado():
    global secuencia

    estado = obtener_estado()

    with lock:
        secuencia += 1
        estado["secuencia"] = secuencia
        destinatarios = list(clientes_panel)

    datos = json.dumps(estado).encode("utf-8")

    for destino in destinatarios:
        if random.random() >= PERDIDA:
            try:
                udp_servidor.sendto(datos, destino)
            except OSError:
                pass


def atender_cliente(conn, direccion):
    print("Cliente TCP conectado:", direccion)

    try:
        while True:
            mensaje = recibir_tcp(conn)

            if mensaje is None:
                break

            tipo = mensaje.get("tipo")

            if tipo == "EVENTO":
                respuesta = procesar_evento(mensaje)

            elif tipo == "CONSULTAR":
                estado = obtener_estado()
                zona = mensaje.get("zona")

                if zona:
                    if zona not in ocupacion:
                        respuesta = {
                            "tipo": "ERROR",
                            "motivo": "Zona inválida"
                        }
                    else:
                        respuesta = {
                            "tipo": "ESTADO",
                            "zona": zona,
                            "ocupacion": estado["ocupacion"][zona],
                            "capacidad": estado["capacidad"][zona]
                        }
                else:
                    respuesta = estado

            elif tipo == "CAPACIDAD":
                zona = mensaje.get("zona")
                nueva = mensaje.get("capacidad")

                with lock:
                    if (
                        zona not in capacidad
                        or not isinstance(nueva, int)
                        or isinstance(nueva, bool)
                        or nueva < ocupacion.get(zona, 0)
                    ):
                        respuesta = {
                            "tipo": "ERROR",
                            "motivo": "Capacidad inválida"
                        }
                    else:
                        capacidad[zona] = nueva
                        respuesta = {
                            "tipo": "ACK",
                            "mensaje": "Capacidad actualizada"
                        }

                if respuesta["tipo"] == "ACK":
                    publicar_estado()

            elif tipo in ("BLOQUEAR", "DESBLOQUEAR"):
                zona = mensaje.get("zona")

                with lock:
                    if zona not in ocupacion:
                        respuesta = {
                            "tipo": "ERROR",
                            "motivo": "Zona inválida"
                        }
                    else:
                        if tipo == "BLOQUEAR":
                            bloqueadas.add(zona)
                        else:
                            bloqueadas.discard(zona)

                        respuesta = {
                            "tipo": "ACK",
                            "mensaje": "Operación realizada"
                        }

                if respuesta["tipo"] == "ACK":
                    publicar_estado()

            elif tipo == "HISTORIAL":
                cantidad = mensaje.get("cantidad", 10)

                if not isinstance(cantidad, int) or isinstance(cantidad, bool) or cantidad < 0:
                    respuesta = {
                        "tipo": "ERROR",
                        "motivo": "Cantidad inválida"
                    }
                else:
                    with lock:
                        respuesta = {
                            "tipo": "HISTORIAL",
                            "registros": historial[-cantidad:] if cantidad else []
                        }

            else:
                respuesta = {
                    "tipo": "ERROR",
                    "motivo": "Comando desconocido"
                }

            enviar_tcp(conn, respuesta)

    except (ConnectionError, OSError, ValueError, json.JSONDecodeError) as error:
        print("Conexión finalizada:", error)

    finally:
        conn.close()
        print("Cliente desconectado:", direccion)


def atender_udp():
    while True:
        try:
            datos, direccion = udp_servidor.recvfrom(65535)
            mensaje = json.loads(datos.decode("utf-8"))

            if mensaje.get("tipo") == "LATIDO":
                nombre = mensaje.get("garita")

                if nombre:
                    with lock:
                        garitas[nombre] = {
                            "estado": "ACTIVA",
                            "ultimo_latido": time.time()
                        }

            elif mensaje.get("tipo") == "SUSCRIBIR":
                with lock:
                    clientes_panel.add(direccion)

                estado = obtener_estado()
                enviar_udp(udp_servidor, estado, direccion)

        except (OSError, ValueError, json.JSONDecodeError):
            continue


def verificar_garitas():
    while True:
        time.sleep(1)
        ahora = time.time()
        cambio = False

        with lock:
            for datos in garitas.values():
                if ahora - datos["ultimo_latido"] > INTERVALO_INACTIVIDAD:
                    if datos["estado"] != "INACTIVA":
                        datos["estado"] = "INACTIVA"
                        cambio = True

        if cambio:
            publicar_estado()


def iniciar_servidor(host, port_tcp, port_udp, perdida):
    global udp_servidor, PERDIDA

    if not 0 <= perdida <= 1:
        raise ValueError("La pérdida UDP debe estar entre 0 y 1.")

    PERDIDA = perdida

    servidor = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    servidor.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    servidor.bind((host, port_tcp))
    servidor.listen()

    udp_servidor = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    udp_servidor.bind((host, port_udp))

    print("================================")
    print("     SERVIDOR CENTRAL PARKUPS")
    print("================================")
    print("TCP:", host, port_tcp)
    print("UDP:", host, port_udp)
    print("Pérdida UDP:", PERDIDA)

    threading.Thread(target=atender_udp, daemon=True).start()
    threading.Thread(target=verificar_garitas, daemon=True).start()

    try:
        while True:
            conn, direccion = servidor.accept()

            hilo = threading.Thread(
                target=atender_cliente,
                args=(conn, direccion),
                daemon=True
            )
            hilo.start()

    except KeyboardInterrupt:
        print("\nServidor detenido.")

    finally:
        servidor.close()
        udp_servidor.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Servidor central ParkUPS"
    )

    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port-tcp", type=int, default=5005)
    parser.add_argument("--port-udp", type=int, default=5006)
    parser.add_argument("--perdida", type=float, default=0.0)

    args = parser.parse_args()

    iniciar_servidor(
        args.host,
        args.port_tcp,
        args.port_udp,
        args.perdida
    )
