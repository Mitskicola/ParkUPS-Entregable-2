# PARKUPS – Entregable 2
## Comunicación entre procesos mediante sockets TCP y UDP

**Universidad Politécnica Salesiana**  
**Carrera:** Computación  
**Asignatura:** Sistemas Distribuidos  
**Estudiante:** Darío Xavier Espín Coque  
**Periodo:** 2026–2027  

---

## 1. Descripción del proyecto

ParkUPS es un sistema de gestión de estacionamientos que permite registrar entradas y salidas de vehículos, controlar la ocupación de diferentes zonas y administrar el funcionamiento de las garitas.

El sistema utiliza sockets TCP y UDP para establecer la comunicación entre sus componentes.

## 2. Tecnologías utilizadas

- Python 3.10 o superior.
- Sockets TCP y UDP.
- Biblioteca estándar de Python.
- JSON para el intercambio de mensajes.
- Threading para atender conexiones concurrentes.
- Wireshark para analizar el tráfico de red.
- Git y GitHub para el control de versiones.

## 3. Estructura del proyecto

```text
ParkUPS_E2/
│
├── central/
│   └── servidor.py
│
├── garita/
│   └── garita.py
│
├── panel/
│   └── panel.py
│
├── admin/
│   └── admin.py
│
├── comun/
│   └── protocolo.py
│
└── README.md
```

## 4. Protocolos de comunicación

El sistema utiliza los siguientes protocolos:

| Comunicación | Protocolo | Puerto predeterminado |
|---|---|---|
| Garita → Servidor central | TCP | 5005 |
| Administrador → Servidor central | TCP | 5005 |
| Garita → Servidor central (latidos) | UDP | 5006 |
| Servidor central → Panel | UDP | 5006 |

Los mensajes se intercambian utilizando el formato JSON.

Para TCP se utiliza una cabecera de cuatro bytes que indica la longitud del mensaje. Para UDP se envían datagramas directamente.

## 5. Componentes del sistema

- **Servidor central:** recibe eventos, valida las entradas y salidas, controla la ocupación y atiende las solicitudes administrativas.
- **Garitas:** simulan el registro de vehículos y envían mensajes de latido mediante UDP.
- **Panel de ocupación:** recibe actualizaciones de las zonas y muestra el estado de las garitas.
- **Cliente administrativo:** permite consultar ocupación, modificar capacidades, bloquear zonas y consultar el historial.
- **Módulo común:** contiene las funciones para enviar y recibir mensajes TCP y UDP.

## 6. Requisitos de ejecución

- Tener Python 3.10 o superior instalado.
- Tener Git instalado.
- Ejecutar los comandos desde la carpeta principal del proyecto.

No se requieren bibliotecas externas de Python.

## 7. Instrucciones de ejecución

Abrir una terminal en la carpeta principal `ParkUPS_E2`.

### 7.1. Iniciar el servidor central

```bash
python -m central.servidor
```

El servidor escucha por defecto en los puertos TCP 5005 y UDP 5006.

Para simular pérdida de paquetes UDP:

```bash
python -m central.servidor --perdida 0.1
```

### 7.2. Iniciar las garitas

Abrir una terminal independiente para cada garita.

Garita G1:

```bash
python -m garita.garita --garita G1 --zona A --tasa 5
```

Garita G2:

```bash
python -m garita.garita --garita G2 --zona B --tasa 5
```

Garita G3:

```bash
python -m garita.garita --garita G3 --zona C --tasa 5
```

### 7.3. Iniciar el panel de ocupación

En otra terminal ejecutar:

```bash
python -m panel.panel
```

Se pueden ejecutar varios paneles simultáneamente.

### 7.4. Iniciar el cliente administrativo

En otra terminal ejecutar:

```bash
python -m admin.admin
```

El cliente permite realizar las siguientes operaciones:

1. Consultar ocupación.
2. Cambiar capacidad de una zona.
3. Bloquear una zona.
4. Desbloquear una zona.
5. Consultar el historial de eventos.
0. Salir.

## 8. Configuración de red

Los programas permiten configurar las direcciones IP y los puertos mediante argumentos de línea de comandos.

Por ejemplo, para ejecutar una garita indicando la dirección del servidor:

```bash
python -m garita.garita --host 192.168.1.100 --garita G1 --zona A
```

El servidor utiliza `0.0.0.0` como dirección de escucha predeterminada.

Para utilizar el sistema en diferentes equipos, los clientes deben indicar la dirección IP del equipo donde se ejecuta el servidor central y permitir la comunicación por los puertos correspondientes.

## 9. Pruebas realizadas

Durante las pruebas del sistema se verificaron las siguientes funcionalidades:

- Comunicación entre garitas y servidor central mediante TCP.
- Comunicación administrativa mediante TCP.
- Actualización de ocupación mediante UDP.
- Funcionamiento simultáneo de tres garitas.
- Conexión simultánea de dos paneles.
- Rechazo de entradas cuando una zona alcanza su capacidad máxima.
- Detección de garitas inactivas mediante mensajes de latido.
- Comportamiento de las garitas ante la caída del servidor central.
- Simulación de pérdida de paquetes UDP del 10 % y 30 %.
- Análisis de paquetes TCP y UDP mediante Wireshark.

## 10. Ejecución de pruebas de sintaxis

Para comprobar que los módulos no contienen errores de sintaxis, ejecutar:

```bash
python -m compileall central garita panel admin comun
```

## 11. Autor

**Darío Xavier Espín Coque**  
Universidad Politécnica Salesiana  
Carrera de Computación  
Asignatura: Sistemas Distribuidos