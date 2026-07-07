# Architecture

erpmind is an AI-native ERP: three business modules (inventory, orders,
finance) exposed over a REST API, plus an AI agent that answers natural-language
questions by calling those modules as tools and grounding policy answers in a
retrieval layer.

The codebase follows a layered / Clean Architecture split so business rules stay
independent of the web framework and the AI stack:

```
api  ->  services (business rules)  ->  models (persistence)
                  ^
                  |
   ai (agent, tools, RAG) --- calls the same services as tools
```

## C4 - System context

```mermaid
graph TD
    user["Business / technical user"]
    erpmind["erpmind\n(AI-native ERP)"]
    openai["OpenAI\n(LLM + embeddings)"]
    langfuse["Langfuse\n(LLM observability)"]

    user -->|REST / natural language| erpmind
    erpmind -->|tool calling, embeddings\n(optional)| openai
    erpmind -->|traces, cost, latency\n(optional)| langfuse
```

## C4 - Containers

```mermaid
graph TD
    subgraph erpmind
        api["FastAPI app\n(REST + /ai/ask)"]
        services["Service layer\n(orders, inventory, finance)"]
        agent["AI agent\n(LangGraph ReAct / deterministic router)"]
        rag["RAG retriever\n(pgvector / lexical fallback)"]
    end
    db[("PostgreSQL + pgvector")]

    api --> services
    api --> agent
    agent --> services
    agent --> rag
    services --> db
    rag --> db
```

## Agent request flow

```mermaid
sequenceDiagram
    participant U as User
    participant API as /ai/ask
    participant AG as Agent
    participant T as ERP tools
    participant R as RAG

    U->>API: "Which products need reordering?"
    API->>AG: ask(question)
    alt LLM configured
        AG->>AG: LangGraph ReAct reasoning
        AG->>T: low_stock(threshold=10)
        AG->>R: retrieve_policy(...)
    else offline (deterministic)
        AG->>AG: intent routing
        AG->>T: low_stock()
        AG->>R: retrieve(question)
    end
    T-->>AG: matching products
    R-->>AG: reorder policy
    AG-->>U: grounded answer + audited actions
```

Every tool invocation is recorded in the response `actions[]`, so an operator
can audit exactly which ERP calls the agent made - important for trust when AI
acts on business data.
