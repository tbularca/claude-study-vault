# Network design checklist

Used by `network-designer` (while building) and `network-reviewer` (item by item). Each item names the `network_notes/` note it comes from. **Auto** = `net_check.py` enforces it; the agent still confirms the check ran clean. **Manual** = only a reader catches it.

## Requirements and topology

- Manual: every requirement in the note's `## Requirements` maps to something in the network spec (a VLAN, a link, a service). Nothing in the network spec lacks a reason.
- Manual: roles match the tiers. Access connects endpoints (PoE, port security, DHCP snooping); distribution aggregates access and does inter-VLAN routing, FHRP, ACLs, STP root; a core only in large multi-building campuses; two-tier (collapsed core) otherwise [[campus-hierarchy]].
- Manual: single points of failure. With redundancy required: every access switch dual-homed to two distribution switches, two gateways per VLAN with an FHRP [[campus-hierarchy]], [[fhrp]]. Without it: say in the note that it is a single-path design.
- Manual: parallel links between the same two switches go in an EtherChannel; members match in speed, duplex, mode, VLANs and native VLAN [[etherchannel]]. The network spec schema has no EtherChannel yet: report it as a gap, do not fake it.

## Addressing

- Auto: no duplicate IPs, no network/broadcast address on an interface, one subnet per segment, no overlaps, gateway inside the host subnet [[address-planning]], [[ipv4-addressing]].
- Auto: with `hosts:` set on a VLAN, the subnet fits it with 20% growth, the DHCP pool leases enough addresses and the switches have enough access ports [[vlsm]]. Manual: every VLAN with a stated host count in the requirements has `hosts:` in the network spec.
- Manual: /30 (or /31) on router-to-router links, /32 loopbacks [[vlsm]], [[address-planning#3. VLANs and subnets in practice]].
- Manual: one convention for the gateway (`.1`) and VLAN ID in the third octet; each site a contiguous block that summarizes [[address-planning]].
- Manual: every subnet has a static range (gateways, servers, switch SVIs) and a DHCP range, at opposite ends [[address-planning#2. Static and DHCP ranges]].

## VLANs, trunks, STP

- Auto: VLAN IDs valid and defined; 1002-1005 never used [[vlan-config]].
- Auto: trunk on both ends, same native VLAN (a router-on-a-stick port matches it with a `native: true` subinterface), the VLANs each side needs are allowed; no VLAN split into islands [[trunk-config-dtp]], [[vlan-troubleshooting]], [[vlans-trunking]].
- Auto: native VLAN is not VLAN 1 and carries no subnet [[vlans-trunking]].
- Auto (by generation): static trunks with `switchport nonegotiate`, access ports with `switchport mode access`, so DTP is off everywhere [[trunk-config-dtp#3. Disabling DTP]].
- Manual: management VLAN has no users and is not VLAN 1; unused ports in a parking VLAN and shut down [[vlans-trunking]], [[address-planning#3. VLANs and subnets in practice]].
- Auto: `root_primary` for every user VLAN that spans two or more switches, never on an access switch; one primary per VLAN [[stp-modes-config]], [[campus-hierarchy]].
- Auto: STP root of a VLAN = its HSRP active router [[campus-hierarchy]].
- Auto: PortFast + BPDU Guard (`edge: true`) on every endpoint port, never toward a switch or router [[portfast-bpdu-guard]].
- Manual: Rapid PVST+ unless there is a reason not to [[stp-modes-config]].
- Manual: IP phones get a voice VLAN on the access port [[voice-vlan]] (schema gap: no `voice` key yet).

## Gateways and routing

- Auto: every host's gateway is a router, SVI or HSRP VIP in its segment; with HSRP, hosts and DHCP use the VIP [[fhrp]], [[hsrp]].
- Auto: HSRP group has one VIP, two routers, distinct priorities, preempt on the highest [[hsrp]].
- Manual: inter-VLAN routing method fits the size: ROAS for one small router, SVIs on an L3 switch otherwise [[inter-vlan-routing]], [[svi-routing]]. L3 switch uplinks to routers are routed ports [[routed-ports]].
- Auto: unique OSPF router IDs, set explicitly; OSPF interfaces exist and have addresses; host-only segments passive [[ospf-router-id]], [[ospf-passive-default]].
- Manual: single-area OSPF (area 0) unless the network is large [[ospf-areas-lsas]].
- Auto: static next hops are in a connected subnet; every routing device has a route to every host subnet (connected, OSPF, static or a default) [[ipv4-static-routes]].
- Auto: `default_originate` only with a static default route. Manual: the Internet edge router has that default and advertises it [[ospf-passive-default#2. OSPF default routes]].

## Services

- Auto: every DHCP segment has a pool for its subnet; a remote server is reached by `helper` on at least one gateway of the segment; pools exclude the static addresses. Manual: with HSRP, every gateway of the segment has `helper` [[dhcp]], [[dhcp-relay]].
- Auto: PAT has `nat: inside`/`outside` interfaces and an outside interface [[nat-config]], [[nat-pat]].
- Manual: the PAT inside ACL matches only the internal ranges [[nat-pat]].

## Security (baseline in `conduct.md`, applied to every design)

- Auto: `enable_secret`, local user, SSH with a domain, `mgmt.allow` present [[device-access-security]], [[ssh]], [[acl-infrastructure]]. Auto (by generation): scrypt hashes, 2048-bit keys, `exec-timeout 10 0`, `login local` on console and vty, vty `access-class`, CDP off on edge ports and toward the ISP [[ios-password-hashing]], [[cli-lab-settings]], [[cdp-lldp]].
- Manual: `mgmt.allow` is as narrow as the design allows (an admin host or the management subnet), and the build section shows a test from an allowed source and a refused one.
- Auto: every edge port has port security; every access switch with DHCP clients runs snooping + DAI on their VLANs; no static host on an untrusted port in a DAI VLAN; no untrusted port toward a DHCP server or relay [[port-security]], [[dhcp-snooping]], [[dynamic-arp-inspection]].
- Auto: every switch has `vtp: transparent` (`off` only on the owner's request) [[vtp]]. Auto (by generation): SSH key generation is the last block of each config, so a paste cannot lose lines behind it [[ssh]].
- Manual: no enabled port left unused in a user VLAN; Root Guard where a distribution tier exists [[root-loop-guard]].
- Auto: applied ACLs exist, defined ACLs are applied. Manual: extended ACLs near the source, standard near the destination; specific ACEs first; the implicit deny considered [[acl#3. Placement and implementation advice]], [[extended-acl]].
- Manual: every baseline item missing from the design is listed under `## Open points` with the owner's reason; otherwise it is a finding.

## Packet Tracer

- Manual: every model in the network spec, every command in `packet-tracer.md`'s tables that the configs use, and every verification command the note uses, is either confirmed in `packet-tracer.md` or named under `## Open points` as unverified. While nothing is confirmed, one Open points bullet listing them is enough.
