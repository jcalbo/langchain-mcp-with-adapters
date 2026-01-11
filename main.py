import asyncio
from pydoc import doc
from dotenv import load_dotenv
import os

from mcp import ClientSession, StdioServerParameters
# ClientSession es una clase o framework para interactuar con MCP servers; convierte una aplicación Python en un cliente MCP
# Tiene un metodo "initialize" que se encarga de inicializar la conexión con el server MCP, 
# la cual sirve para acordar entre cliente y servidor como van a comunicarse, y como van a intercambiar información.
# Es importante tener en cuenta que las conexiones entre un cliente MCP y un server MCP son 1:1
# es decir que si tenemos 3 servidores MCP, necesitaremos 3 clientes MCP para interactuar con ellos
# StdioServerParameters es una clase de Pydantic que tiene los parametros "command" y "args" que representan 
# el comando y los argumentos para ejecutar el servidor MCP (python, node o con Dockers)

from mcp.client.stdio import stdio_client
# stdio_client es un cliente MCP que hara un spawn de un proceso hijo que se comunicará a traves del transporte STDIO (Standard Input Output)

from langchain_openai import ChatOpenAI  # aqui podriamos usar cualquier LLM que soporte "function calling", por ejemplo, Claude, GPT-4o, etc.
from langchain_mcp_adapters.tools import load_mcp_tools # esta libreria carga los adapters de Langchain que permiten usar los tools de los servers MCP como si fueran tools de Langchain

from langchain_core.messages import HumanMessage
# HumanMessage es un mensaje de tipo humano, es decir que es el mensaje que el usuario ha enviado al agente.

from langchain.agents import create_agent
# create_agent es una funcion que crea un agente de Langchain y qe implementa ReAct y que es quien decide cuando usar una tool
# e implementa las function calling de los tools de los servers MCP.

load_dotenv()
print(os.getenv("OPENAI_API_KEY"))


llm = ChatOpenAI(model="gpt-4o-mini", temperature=0)

stdio_server_params = StdioServerParameters(
    command="python", 
    args=["/home/jorge/Desktop/eden_mcp_servers/langchain-mcp-with-adapters/servers/math_server.py"]
    )


async def main():
    print("Hello from langchain-mcp-with-adapters!")
    async with stdio_client(stdio_server_params) as (read,write):
        async with ClientSession(read_stream=read,write_stream=write) as session:   # session es el cliente MCP que se comunica con el server MCP
            await session.initialize()
            print("Session initialized")
            tools = await session.list_tools()  # esto es correcto pero nos lo devuelve en el formato del MCP Server, por lo que tenemos que convertirlo a la forma de Langchain.
            tools = await load_mcp_tools(session)  # esta funcion carga las tools de los servers MCP y las convierte a la forma de Langchain.
            print("Tools:", tools)

            agent = create_agent(llm, tools)  # creamos un agente ReAct de Langchain que se encargara de decidir cuando usar una tool y como usarla.
            # este agente necesita unas tools en el formato de Langchain, por lo que usamos la funcion load_mcp_tools para cargar las tools de los servers MCP.

            result = await agent.ainvoke({"messages":[HumanMessage(content="Cuanto 2 + 2?")]})  
            print("Result:", result["messages"][-1].content)

            result = await agent.ainvoke({"messages":[HumanMessage(content="Cuanto 5 + 8 x 3?")]})  
            print("Result:", result["messages"][-1].content)

if __name__ == "__main__":
    asyncio.run(main())
