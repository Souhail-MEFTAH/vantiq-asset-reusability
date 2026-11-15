# RETIRED: Agent Starter Kit (com.vantiq.accel.agents.StarterKit)

Retired on 2026-10-25. Use the recipe [Planner agent starter on native agents](../recipes/planner-agent-starter.md) instead.

- **Why:** the out-of-the-box audit of 2026-10-24 found that native Vantiq 1.45 already does this job (enablement doc tab "Out-of-the-box audit"; evidence in `research_notes/OOTB audit/`). The recipe was run end to end in AssetReusability_Test2 before retirement.
- **What was done:** the assembly was removed from `AssetReusability_Catalog` (`Publisher.removeAssemblyPublisher`) and uninstalled from `AssetReusability_Test2` (`Subscriber.uninstallAssembly`); its services, agents and index there are gone.
- **What remains:** this folder and the source project in `AssetReusability_Test`, for reference. Nothing is maintained or re-verified. To bring it back, publish it again with `Publisher.publishAssembly`.
