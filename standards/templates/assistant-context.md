# AI-assistant context template (AGENTS.md)

Every asset folder has an `AGENTS.md` at its root, written for the coding assistants people build with: Claude Code, GitHub Copilot, Cursor, Codex and VIA, usually connected to the Vantiq MCP server. It tells an assistant what the asset is for, what it may call, how to configure and adapt it, and what goes wrong. It is part of the Development exit gate (standards §12.1).

The file name follows the cross-tool `AGENTS.md` convention, which Vantiq's `vantiq-extension-sources` repository already uses. Claude Code reads `CLAUDE.md`, so Claude Code users add the line `@AGENTS.md` to theirs.

## Rules for the writer

- Cover only this asset. The Vantiq MCP server already serves the platform guidance as VIA resources (`vantiq://via/...`): VAIL, resource formats, assemblies, catalogs, GenAI flows, agents. Link to those; don't restate them. Platform behaviour goes in only when VIA doesn't describe it, or describes it wrongly, and it affects this asset; cite the FINDINGS id.
- Keep it under about 120 lines. An assistant reads all of it on every task, so every line should change what the assistant does.
- Copy every name and signature from the files on disk: the service's `interface`, the project's `visibleResources` and `configurationProperties`, the type files. Never from the README or from memory.
- List only the public interface. Hidden procedures, flows and types can change in any release, and an assistant that finds them will call them.
- Cite FINDINGS ids in brackets: `B<n>` for platform bugs, the asset's own ids (`I`, `G`, `C`, `N`, `E`, `TA`, `A`) for behaviour its build found. A reader without the repository still gets the rule.
- Mark anything planned to change with "(may change in x.y.z)". Update the file in the same release as any change to the interface, the settings or the pitfalls.
- Write plain imperative sentences. No marketing, no build history, nothing internal to the program: lock directories, author and consumer namespace names and session names stay out.
- Call the third asset class Playbooks.

## Template

Copy from here. Drop a section only by writing "None".

```markdown
# <Field title> (`<assembly name>`) <x.y.z>

Context for AI assistants that build with or adapt this asset. The full guide is the README document `<com/vantiq/accel/<domain>/<Asset>/README.md>`. For platform rules (VAIL, resource formats, assemblies, catalogs) use the VIA resources the Vantiq MCP server lists; this file covers only this asset. Checked against the <x.y.z> files on <date>.

## What it does

<Two to four sentences: the job, what it adds over native Vantiq, and the assets it depends on.>

It doesn't:
- <something a reader might expect it to do, and what to use instead>

## Interface

Call only what's listed here. Everything else installs hidden and can change in any release.

Service `<service name>`:
- `<proc>(<param>: <Type>, <optional>?: <Type>): <ReturnType>`: <what it does, and how it refuses: what it throws, or what it returns instead>.
- `healthCheck(): Object`: returns `{healthy, ...}`. Run it after install and after any configuration change.

Events (subscribe to `/services/<service name>/<Event>`):
- `<Event>`: <when it fires>. Payload `{<fields>}`. <Not reliable: how to reconcile after downtime.>

Types: `<type name>`: <what one row is, who writes it, how long it's kept>.

Other visible resources: <documents, LLMs, components>.

## Configuration

Set these in the `configuration` object at install. To change them later, update the namespace's `system.assemblyconfigs` record by `name` (the assembly name), with the `assembly` property included; updating by `_id` creates a second record (B23).

| Setting | Type | Default | Effect |
|---|---|---|---|
| `<setting>` | <Type> | <default, or "required"> | <what it changes> |

Secrets the person creates before installing: <name and what it holds, or "None">.
Dependencies: <declared `dependentAssemblies`, and assets it calls by name only>.

## Adapting it safely

- Installed resources are read-only (`io.vantiq.installed.resource.update`), and a reinstall replaces them. Change behaviour through the settings, or call the interface from a service of your own.
- <Extension points: events to subscribe to, procedures you can plug in by name, schemas or prompts passed as arguments.>
- <What to keep when copying code out of it, for example an approval check or a screening step.>

## Known pitfalls

- <Behaviour that surprises callers, and what to do about it> (<id>).
- <Platform bug that affects this asset, and its workaround> (B<n>).

## Don't

- Don't write credential values anywhere, Secrets included. The person sets Secret values in the IDE; code and configuration name the Secret only.
- Don't run `Subscriber.uninstallAssembly` in a shared namespace. It also removes the dependencies nothing else uses, with their rows and configuration (A17). Reinstall with `Subscriber.installAssembly` instead.
- <Asset-specific rules, for example a check that must not be bypassed, or a side effect that must not be triggered in a test.>

## See also

- README document `<name>`, and `NOTES.md` (build log and security review) in the asset's source folder. FINDINGS ids refer to `docs/FINDINGS-1.45.md` in the accelerator repository.
- VIA: <the two to four `vantiq://via/...` resources an assistant needs most with this asset>.
```
