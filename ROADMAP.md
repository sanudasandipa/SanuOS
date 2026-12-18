# Roadmap

## Phase 0 — Research and architecture (implemented; environment verification incomplete)

Document Debian/live-build architecture and verify package compatibility; record host limitations and decisions. Completion requires environment facts and an available Linux build target to be confirmed.

## Phase 1 — First bootable operating system (in progress)

Debian 13 amd64 live image with KDE Plasma 6, SanuOS identity, working launcher entries, Project Pulse, system information, developer tools, reproducible build, and VM instructions.

**Acceptance:** automated checks pass; build emits an ISO and checksum; the image boots in a disposable VM; Plasma opens; original apps launch; read-only system data is real; Linux quota is measured and validated. The phase is not complete until these checks run on Linux.

## Phase 2 — Desktop design (not started)

Theme and wallpaper refinement, launcher configuration, login/boot branding, accessibility and design-system documentation.

## Phase 3 — Original system applications (in progress only for initial app slice)

Develop Resource Manager and Project Pulse history/reporting; document actual system settings integrations.

## Phases 4–10 — Developer ecosystem, AI, MCP, ML, security/recovery, installer and production (not started)

Follow the requirements in the original project brief. Start each feature only with a concrete interface, tests, and an explicit permission model. Do not claim verification before testing on its target OS.
