# AGENTS.md — generate_system_uml

`flync generate-system-uml` draws a workspace as a PlantUML diagram: for the documentation pictures, and for users who want a clear
view of their own workspace with one short command. Graphviz sets the layout, so **render the diagram and look at it** before calling
a change done (see [Checking a change](#checking-a-change)).

## What a diagram must look like

1. **Compact ECUs, styled by type.** Components sit close together. Internal links are dashed, links between ECUs solid. Fills come
   from the palette in `common.py`.
2. **Links between ECUs stay outside other ECU boxes and off their borders.**
3. **Direct links, few crossings.** ECUs go top-down along their links; ports follow the order of what they feed.
4. **Easy CLI.** Sensible defaults, options grouped by help panel, and an option that does not apply to the view is rejected, not ignored.

## Rules the code relies on

- **Orthogonal lines only** (`skinparam linetype ortho`). It is position sensitive: it stays at `lines[1]`, and late declarations go
  in at `state.declaration_index`, after the skinparam block.
- **ECU ports are plain components inside their ECU package** (`draw_ports_uml`). A PlantUML `portin`/`portout` sits on the border,
  and the router then runs links along it.
- **Inter-ECU links run through a waypoint**, a plain `() " "` at the top level (`add_inter_ecu_uml`). The router avoids nodes but
  ignores ECU boxes, so the waypoint keeps the link outside them. A hidden edge from the upper port holds the waypoint under it, so
  both hops meet it exactly.
- **Every ECU port has a PHY** (`phy_label`, `has_external_phy`): `PHY` with an xMII, else `IntPHY`. The port's link runs through it.
  An `IntPHY` sits inside its controller; any other PHY sits in the ECU. Never put one inside a switch box, which breaks its row of ports.
- **Declaration order is layout.** Graphviz breaks ties by it. Inserting several lines at one index reverses them.
- **Hidden edges only place nodes;** they never imply a link.
- New views and options go through `render_edge`, `draw_ports_uml` and `node_line`. Do not emit edges, ports or nodes as raw strings.

## Checking a change

```bash
uv run pytest tests/cli_tests/test_generate_uml.py tests/cli_tests/test_convert_puml.py
uv run flync generate-system-uml examples/flync_example -o /tmp/eth.puml -f png    # also --view gptp, macsec
uv run flync generate-system-uml examples/can_lin_example --view can -o /tmp/can.puml -f png   # also --view lin
```

Check each PNG against the list above, and for "Some diagram description contains errors". Check every view you touched: gPTP
and MACsec share the Ethernet layout but style it differently.

## Known limits

- A link that skips an ECU level can still cross the ECU in between (`conn4` in `flync_example`). Neither a moved or chained waypoint
  nor dropping the waypoint fixed it.
- Nothing in PlantUML is smaller than the `()` circle: a `rectangle` or `label` waypoint leaves a visible break.
- An empty label (`""`) and an edge label ending in ` : ` are rejected by PlantUML.
- `ortho` can fail to route (`IllegalStateException`); `convert_puml.py` then retries with polylines. Do not make polylines the default: they draw diagonals.
- Tests pin the generated text. Update the assertions with a layout change, and keep them meaningful.
