---
paths:
  - "network_designs/**"
---

# Network designs (`network_designs/`)

Scope: `network_designs/` only. Does not apply to any other folder.

Designs built by the `network-designer` agent and reviewed by `network-reviewer`. Target platform: Packet Tracer. The agents' working rules are in `.claude/knowledge/network/`.

## Place, names, language

- One subfolder per design: `network_designs/<name>/`, `<name>` kebab-case. English only. Creating it (with `<name>/configs/` and `<name>/img/`) is part of an approved design task: no separate OK. Frontmatter: tag `network-design` only.
- The H1 is the design's real title, from the network spec's `title:` key ("Small Office with Router-on-a-Stick"), never the file name; the configs note's H1 is `<title>: Device Configs`.
- Files in the design folder:
  - `<name>.md`: the design note, holds the network spec. Written by the designer.
  - `<name>-configs.md`: every device's commands in explained blocks. Generated.
  - `configs/<device>.txt`: the same commands, one file per device, to paste or load. Generated.
  - `img/<name>-topology.svg`: the figure embedded in the note. Generated.
  - `<name>-topology.drawio.svg`: the editable diagram, only when the owner asks; plus its hidden snapshot `.<name>-topology.drawio.base.xml`. The drawio file stays out of `img/` because it is a working file the owner edits, not a generated figure.

## The network spec is the source of truth

- The ```yaml block under `## Spec`, the network spec, describes the whole network (schema: docstring of `.verificare/netspec.py`). Never edit generated files by hand.
- Pipeline: `.verificare/net_check.py <name>` (0 errors; it also flags stale configs) → `.verificare/net_config.py <name>` → `.figuri/gen_net.py <name>` → preview (`python3 .figuri/preview.py`). Python: `~/.local/share/vault-verify/bin/python` (needs PyYAML).
- draw.io: `.figuri/gen_drawio.py <name>` only on the owner's command. Before any change to a design that has a drawio file, run `gen_drawio.py <name> --check`: it lists the owner's manual edits (moved devices, new labels or shapes, new cables). Edits that change the network (a renamed device, a new cable) go into the network spec, after the owner confirms. To refresh the diagram afterwards: `--keep-layout` keeps his positions and his own shapes; `--force` discards them (only when he says so). The Vendor icons render in the plugin.

## The design note: short, scannable

The note is a working document: lists and one-line decisions, no long paragraphs.

1. `**In short:**` two or three sentences: what the network is, its size, the main choices.
2. `## Requirements`: what the owner asked for, as a list.
3. `## Topology`: `![[<name>-topology.svg]]` plus the one-line italic caption.
4. `## Design`: one bullet per decision, at most about ten: `**Area:** the choice, the reason in a few words ([[networking note]])`. Areas as needed: addressing, VLANs, trunks, STP, gateways, routing, DHCP, NAT, management, redundancy.
5. `## Spec`: the network spec, a YAML block.
6. `## Build and test in Packet Tracer`: numbered steps (place, cable, load configs from [[<name>-configs]], end devices), then a table: check, device, expected result.
7. `## Open points`: unverified Packet Tracer items and decisions waiting for the owner, one bullet each. Omit when empty.

## MOC

None for now. Do not create one without asking.
