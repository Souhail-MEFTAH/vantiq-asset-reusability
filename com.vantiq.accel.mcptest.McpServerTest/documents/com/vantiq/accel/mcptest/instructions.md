# Vantiq Accelerator MCP Test Server

This server checks that a Vantiq-hosted MCP server keeps working after it is packaged in an assembly and installed into another namespace.

- Call `echo` with any message to confirm connectivity. The response names the namespace that handled the call.
- Call `namespaceInfo` to see which namespace and server host this MCP server.
- Read the `guide` resource for background, and use the `summarize` prompt to try prompt rendering.

All tools are read-only.
