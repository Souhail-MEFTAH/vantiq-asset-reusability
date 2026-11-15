# MCP Test Guide

The com.vantiq.accel MCP Server Kit turns any Vantiq service into an MCP server that Claude, Copilot or Cursor can call.

- Tools come from a service's public procedures. The procedure description becomes the tool description.
- Resources come from Vantiq documents like this one.
- Prompts come from template documents, and their substitution variables become the prompt arguments.

The endpoint is `<vantiq server>/mcp/<mcp server resource id>`. It needs a token with at least the user profile in the namespace.
