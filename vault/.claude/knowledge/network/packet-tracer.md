# Packet Tracer facts

The target platform is Packet Tracer. No source in the vault documents what Packet Tracer supports, so every entry starts **unverified** and moves to **confirmed** only when the owner has seen it work in Packet Tracer (with the date and his PT version). Agents never mark an entry confirmed themselves; they list unverified items a design depends on under the note's `## Open points`.

Packet Tracer version: not recorded yet (Help > About).

## Device models used by the specs

| Model (network spec `model:`) | Role | Interface names assumed | Status |
|---|---|---|---|
| ISR4331 | router | G0/0/0 - G0/0/2 | unverified |
| 2911 | router | G0/0 - G0/2 | unverified |
| 2960-24TT | switch | Fa0/1 - Fa0/24, G0/1 - G0/2 | unverified |
| 3650-24PS | l3switch | G1/0/1 - G1/0/24, G1/1/1 - G1/1/4 | unverified; may need a power supply added in the Physical tab |
| PC, Server | host, server | Fa0 (FastEthernet0) | unverified |

## Generated commands whose Packet Tracer support is in doubt

| Command (net_config.py) | Source | Status in PT |
|---|---|---|
| `ip domain-name` (older form; newer IOS also takes `ip domain name`) | [[ssh]] | unverified |
| `crypto key generate rsa modulus 2048` (the note shows 1024; 2048 is the baseline); emitted last because lines pasted while it runs may be lost | [[ssh]] | unverified |
| `vtp mode transparent` on the 2960 | [[vtp]] | unverified |
| `enable algorithm-type scrypt secret`, `username ... algorithm-type scrypt secret` (if rejected, the plain `secret` line before it stays) | [[ios-password-hashing]] | unverified |
| `exec-timeout 10 0`, `access-class VTY_ACCESS in` on vty | [[cli-lab-settings]], [[acl-infrastructure]] | unverified |
| `no cdp enable` on interfaces | [[cdp-lldp]] | unverified |
| `switchport port-security` (maximum, violation) on the 2960 | [[port-security]] | unverified |
| `ip dhcp snooping`, `ip arp inspection` and their `trust` on the 2960 | [[dhcp-snooping]], [[dynamic-arp-inspection]] | unverified |
| `standby version 2` on 3650 SVIs and ISR4331 | [[hsrp]] | unverified |
| `switchport trunk encapsulation dot1q` (only with `trunk_encap: true`) | [[trunk-config-dtp]] | unverified which PT switches need it |
| `switchport nonegotiate` on 2960 and 3650 trunks | [[trunk-config-dtp]] | unverified |
| `spanning-tree mode rapid-pvst` on the 2960 | [[stp-modes-config]] | unverified |
| `spanning-tree guard root` on distribution ports | [[root-loop-guard]] | unverified |
| `no ip dhcp snooping information option` on the 2960 | [[dhcp-snooping]] | unverified |
| `encapsulation dot1q <vlan> native` on ISR4331 subinterfaces | [[inter-vlan-routing]] | unverified |
| `ip nat inside source list 1 interface ... overload` | [[nat-config]] | unverified |

## Verification commands and end devices

| Item | Source | Status in PT |
|---|---|---|
| `show vlans` on the ISR4331 | [[inter-vlan-routing#3. Verifying ROAS]] | unverified |
| `show port-security [interface <if>]`, `show ip dhcp snooping [binding]`, `show ip arp inspection` on the 2960 | [[port-security]], [[dhcp-snooping]], [[dynamic-arp-inspection]] | unverified |
| PC Command Prompt: `ipconfig /all`, `ssh -l <user> <ip>`, `telnet <ip>` | [[host-ip-settings]], [[ssh]] | unverified |
| PC Desktop > Web Browser | none in the vault | unverified |
| Server Services: DNS needs an A record added by hand; HTTP on by default | none in the vault | unverified |
| Loading a config file: CLI paste of `configs/<device>.txt` after `configure terminal` works on any IOS; a "load file" button in the device's Config tab | none in the vault | paste: standard IOS; load button: unverified |

## How to confirm

The owner builds the design in PT, pastes the configs and runs the note's verification commands. An entry is confirmed when the command is accepted and the verification shows the expected result. Record it here as `confirmed YYYY-MM-DD, PT x.y`; a rejected command goes here too, with the error text and the working alternative.
