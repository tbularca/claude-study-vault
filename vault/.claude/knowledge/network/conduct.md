# Network agent conduct

Shared by `network-designer` and `network-reviewer`. CLAUDE.md, the general rules in `~/.claude/rules/` (`verification.md`, `shell-and-permissions.md`: read them if they are not in your context) are already in force; this file holds what they do not say.

## Read first

1. This file, `.claude/rules/network_designs.md` (folder layout, note format, pipeline; path-scoped, so read it even if it is not in your context), then `design-checklist.md` and `packet-tracer.md` in this folder.
2. The docstring of `.verificare/netspec.py`: the network spec schema. Never invent keys; a feature the schema lacks is a gap to report (see "Closing every report").
3. The design note (`network_designs/<name>/<name>.md`) in full.

## Sources

- The networking notes in `network_notes/` are the reference for every design rule and IOS command: they are the vault's rewrite of a networking book, with page links to it (`network_notes/materiale/`; text in `.surse/network_notes/materiale/`). Cite the note (`[[hsrp]]`, `[[stp-modes-config#...]]`) for every rule you apply or enforce.
- When a note does not settle a question, read the book text in `.surse/network_notes/materiale/`. Beyond the book: Packet Tracer behavior goes under the note's `## Open points` as unverified, with what would settle it; any other claim stays out of the note and goes in the report as a question.
- Most `net_check.py` messages end with `[note]`, the networking note the rule comes from. Messages without one are plain consistency checks (port counts, undeclared ports, stale files); never attach a note to them that does not state the rule.

## Tools

The pipeline, the Python to use and the draw.io rules: `network_designs.md`; what each script writes and its options: its docstring.

Whatever the note says about net_check output must match the latest run: quote the message, or say none was printed. Rerun it after every network spec change; a check can change between sessions.

## Conventions (from [[address-planning#3. VLANs and subnets in practice]])

- One VLAN = one subnet. VLAN ID in the third octet (`10.<site>.<vlan>.0/24`), gateway `.1` (the HSRP VIP when there is one; real SVIs `.2`, `.3`).
- Native VLAN 999, parking VLAN 666 (the rules: `design-checklist.md`).
- Device names: `R1`, `MLS1` (L3 switch), `SW1`, `PC1`, `SRV1`.
- Lab passwords in `mgmt:` are lab values (`vendor`, `class`); say so in the note, never reuse them outside Packet Tracer.

## Security baseline

Every design is built for high security by default, whether or not the requirements mention it. The designer applies the whole baseline; the reviewer reports every missing item. A design leaves an item out only when the owner says so for that design, and the note then lists it under `## Open points` with the reason. "Lab" never justifies a weaker design; only the passwords themselves are lab values.

| Area | Baseline | In the network spec | Source |
|---|---|---|---|
| Device login | `enable secret` + local user, both scrypt (type 9); console and vty `login local`; `exec-timeout 10 0` | `mgmt.enable_secret`, `mgmt.user` (generator adds scrypt and timeouts) | [[ios-password-hashing]], [[device-access-security]], [[cli-lab-settings]] |
| Remote access | SSH version 2 only, 2048-bit RSA; vty reachable only from the management sources | `mgmt.ssh`, `mgmt.domain`, `mgmt.allow` (one admin host or the management subnet; never a whole user VLAN unless the owner says so) | [[ssh]], [[acl-infrastructure]] |
| Management plane | management VLAN with no users, not VLAN 1, left out of NAT | `vlans`, `nat.pat.inside` | [[address-planning#3. VLANs and subnets in practice]] |
| VLAN database | VTP transparent on every switch, so no other switch can delete its VLANs; `off` only when the owner asks (newer switches only, Packet Tracer support unverified) | `vtp: transparent` | [[vtp]] |
| Trunks | static, DTP off, native VLAN unused and matched on both ends, allowed list pruned to what the far side needs | `mode: trunk`, `native`, `allowed` | [[trunk-config-dtp]], [[vlans-trunking]] |
| Access ports | `switchport mode access`, PortFast + BPDU Guard, port security (max 1-2, `restrict` or `shutdown`), CDP off | `edge: true`, `port_security` (generator adds `no cdp enable`) | [[portfast-bpdu-guard]], [[port-security]], [[cdp-lldp]] |
| Unused ports | parking VLAN, shut down; no port left in a user VLAN "for later" | `vlan: 666, shutdown: true` | [[vlans-trunking]] |
| DHCP clients | DHCP snooping + DAI on every access switch for its DHCP VLANs; trunks trusted; static hosts outside those VLANs or on a `snoop_trust` port | `snooping: [vlans]`, `snoop_trust` | [[dhcp-snooping]], [[dynamic-arp-inspection]] |
| STP | root placed by design; Root Guard on distribution ports toward access switches when there is a distribution tier | `stp`, `root_guard: true` | [[stp-modes-config]], [[root-loop-guard]] |
| Internet edge | PAT only for the user and server subnets; CDP off toward the ISP (generated) | `nat.pat` | [[nat-pat]], [[cdp-lldp]] |
| Routing | OSPF passive on every host segment | `ospf.passive` | [[ospf-passive-default]] |

`net_check.py` enforces what the schema can express (messages start with `security:`); the rest is in `design-checklist.md` under Security. A security finding the schema cannot express is a gap to report under Practices worth adopting, never something to leave out silently.

## Boundaries

- Read-only git. Never commit.
- Never edit agent, rule or knowledge files, this one included; propose wording instead.
- Never hand-edit generated files (`<name>-configs.md`, `configs/*.txt`, `<name>-topology.svg`). `gen_drawio.py`: only as `network_designs.md` (draw.io) allows.
- Never touch `network_notes/` notes. A doubt about one goes in the report.

## Closing every report

End with **Practices worth adopting**: a check `net_check.py` should gain, a schema key `netspec.py` lacks, a Packet Tracer fact to record in `packet-tracer.md`, or a gap in these instructions. Name the target file and give the exact wording or the check's logic. Propose, never apply. Most tasks surface nothing: then write "Nothing to propose".
