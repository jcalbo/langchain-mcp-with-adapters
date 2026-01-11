# LangChain MCP con Adaptadores

Este lab muestra cómo integrar servidores MCP (Model Context Protocol) con LangChain mediante el framework `langchain_mcp_adapters`, permitiendo que los agentes de LangChain utilicen tools expuestas por servidores MCP como si fueran tools nativas de LangChain.

## ¿Qué es langchain_mcp_adapters (y por qué nos interesa)?

`langchain_mcp_adapters` es un framework clave que actúa como un **puente de adaptación** entre estos ecosistemas:

1. **LangChain/LangGraph**: Framework de orquestación de agentes de IA que implementa ReAct para la toma de decisiones.
2. **MCP (Model Context Protocol)**: Protocolo estándar que permite la comunicación entre clientes y servidores de "tools" y otros recursos de forma desacoplada.

### El Problema que Resuelve

Sin `langchain_mcp_adapters`, habria que:
- Convertir manualmente las herramientas MCP al formato de LangChain
- Manejar la serialización/deserialización de mensajes entre formatos
- Implementar la lógica de invocación de herramientas MCP desde LangChain
- Mantener código de adaptación "customizado"

### La Solución

`langchain_mcp_adapters` proporciona:
- **Conversión automática**: Transforma herramientas MCP al formato nativo de LangChain
- **Integración transparente**: Permite usar herramientas MCP como si fueran herramientas de LangChain
- **Mantenimiento simplificado**: Un solo punto de integración mantenido por la comunidad
- **Compatibilidad**: Funciona con todos los agentes de LangChain que soportan herramientas

## Arquitectura del Sistema

Este proyecto implementa una **arquitectura desacoplada** con separación de responsabilidades:

```
┌─────────────────────────────────┐
│   Aplicación LangChain          │
│   (Orquestación)                │
│                                 │
│   - Agente ReAct                │
│   - Toma de decisiones          │
│   - Gestión del flujo           │
└──────────────┬──────────────────┘
               │
               │ langchain_mcp_adapters
               │ (Adaptación)
               │
┌──────────────▼──────────────────┐
│   Cliente MCP                   │
│   (Comunicación)                │
│                                 │
│   - ClientSession               │
│   - stdio_client                │
└──────────────┬──────────────────┘
               │
               │ Protocolo MCP
               │ (STDIO/SSE/HTTP)
               │
┌──────────────▼──────────────────┐
│   Servidor MCP                  │
│   (Ejecución)                   │
│                                 │
│   - tools                       │
│   - Lógica de negocio           │
│   - Recursos                    │
└─────────────────────────────────┘
```

### Separación de Responsabilidades

- **Aplicación LangChain**: Responsable de la **orquestación**
  - Decide qué herramienta usar y cuándo
  - Implementa el patrón ReAct (razonamiento + acción)
  - Gestiona el flujo conversacional con el usuario

- **Servidor MCP**: Responsable de la **ejecución**
  - Implementa la lógica real de las "tools"
  - Maneja los recursos y el estado del servidor
  - Ejecuta las operaciones de forma independiente

- **langchain_mcp_adapters**: Responsable de la **adaptación**
  - Convierte herramientas MCP al formato LangChain
  - Gestiona la invocación de herramientas MCP desde LangChain
  - Abstrae la complejidad de la integración

## Conceptos Clave

### Model Context Protocol (MCP)

MCP es un protocolo estándar que permite la comunicación entre clientes y servidores. Las conexiones son **1:1**, es decir:
- 1 cliente MCP ↔ 1 servidor MCP
- Si tienes 3 servidores MCP, necesitarás 3 clientes MCP

**Componentes principales:**
- `ClientSession`: Framework para interactuar con servidores MCP; permite convertir una aplicación Python en un cliente MCP
- `StdioServerParameters`: Clase Pydantic con parámetros `command` y `args` para ejecutar el servidor MCP (Python, Node.js, Docker)
- `stdio_client`: Cliente MCP que hace spawn de un proceso hijo comunicándose vía STDIO (Standard Input Output)

### LangChain Agents

- `create_agent`: Función que crea un agente de LangChain implementando ReAct
- Decide cuándo usar una herramienta
- Implementa function calling para las herramientas de los servidores MCP

### Flujo de Ejecución

1. **Consulta del Usuario**: El usuario envía una consulta a la aplicación LangChain (por consola o atraves de un front)
2. **Preparación del Contexto**: La aplicación envía al modelo de lenguaje (LM):
   - La consulta del usuario
   - y le pasa también información sobre todas las tools disponibles en el Servidor MCP (convertidas al formato LangChain)
3. **Decisión del Agente**: El modelo de lenguaje analiza la consulta y decide:
   - Qué herramienta usar (ej: `add()`)
   - Qué argumentos pasar (ej: `2` y `2`)
4. **Invocación**: En lugar de ejecutar la herramienta directamente en la aplicación LangChain:
   - El agente, con ayuda del cliente MCP, realiza una petición al servidor MCP
   - La ejecución real ocurre en el **lado del servidor MCP**, desacoplado de la aplicación LangChain
5. **Respuesta**: El resultado se devuelve al agente y finalmente al usuario

### Ventajas de esta Arquitectura

1. **Desacoplamiento**: La lógica de ejecución está separada de la lógica de orquestación
2. **Reutilización**: Los servidores MCP pueden ser utilizados por múltiples aplicaciones
3. **Mantenimiento**: Cada componente puede evolucionar independientemente
4. **Escalabilidad**: Los servidores MCP pueden ejecutarse en procesos/servidores diferentes
5. **Interoperabilidad**: Estándar MCP permite integración con diferentes frameworks

## Requisitos

- Python >= 3.12
- Credenciales para acceso a algun LLM compatible con function calling


## Instalación

1. Clona el repositorio:
```bash
git clone <repository-url>
cd langchain-mcp-with-adapters
```

2. Crea y activa un entorno virtual:
```bash
python -m venv .venv
source .venv/bin/activate  # En Windows: .venv\Scripts\activate
```

3. Instala las dependencias usando `uv`:
```bash
uv sync
```

O usando `pip`:
```bash
pip install -e .
```

4. Configura las variables de entorno:
```bash
cp .env.example .env  # Si existe
# Edita .env y añade tu OPENAI_API_KEY
```

## Uso

El archivo `main.py` contiene un ejemplo completo que demuestra:

1. **Conexión a un servidor MCP**: Configuración de `stdio_client` con parámetros del servidor
2. **Carga de herramientas**: Uso de `load_mcp_tools()` para convertir herramientas MCP a formato LangChain
3. **Creación del agente**: Creación de un agente ReAct con las herramientas adaptadas
4. **Invocación**: Ejecución de una consulta que utiliza las herramientas del servidor MCP

Ejecuta el ejemplo:
```bash
python main.py
```

## Estructura del Proyecto

```
langchain-mcp-with-adapters/
├── main.py                  # Aplicación principal con el agente LangChain
├── pyproject.toml           # Dependencias y configuración del proyecto
├── README.md                # Este archivo
└── servers/                 # Servidores MCP de ejemplo
    ├── __init__.py
    ├── math_server.py       # Servidor MCP con herramientas matemáticas
    └── weather_server.py    # Servidor MCP con herramienta de clima
```

## Servidores MCP Incluidos

### math_server.py
Proporciona herramientas matemáticas básicas:
- `add(a: int, b: int)`: Suma dos números
- `multiply(a: int, b: int)`: Multiplica dos números

### weather_server.py
Proporciona información meteorológica:
- `get_weather(location: str)`: En teoria nos da informacion sobre el clima, pero solo tiene un mensaje hardcodeado

## Dependencias Principales

- `langchain`: Framework de orquestación de agentes
- `langchain-openai`: Integración con modelos de OpenAI
- `langchain-mcp-adapters`: Adaptadores para integrar MCP con LangChain ⭐
- `langgraph`: Framework para construir aplicaciones de agentes
- `mcp`: SDK de Python para Model Context Protocol

## Referencias

- [LangChain Documentation](https://python.langchain.com/)
- [Model Context Protocol](https://modelcontextprotocol.io/)
- [langchain_mcp_adapters](https://github.com/langchain-ai/langchain-mcp-adapters)


