import json, sys, os, copy
sys.path.insert(0, os.path.dirname(__file__))
import design as D, gen_sch as G
# template: the VELION project settings if given, else the current project file
ref = json.load(open(os.environ.get("PRO_TEMPLATE", os.path.join(sys.argv[1], D.PROJECT + ".kicad_pro")), encoding="utf-8"))
d = copy.deepcopy(ref)
d["meta"]["filename"] = D.PROJECT + ".kicad_pro"
d["sheets"] = [[G.ROOT_UUID, "Root"]] + [[G.SHEET_UUID[n], n] for n, _, _ in D.SHEETS]
d["text_variables"] = {}
d["boards"] = []
for k in ("drc_exclusions",):
    d["board"]["design_settings"][k] = []
ds = d["board"]["design_settings"]
ds["rules"].update({"min_clearance": 0.15, "min_track_width": 0.15, "min_via_diameter": 0.5, "min_through_hole_diameter": 0.3,
                    "min_via_annular_width": 0.1, "min_copper_edge_clearance": 0.3, "min_hole_clearance": 0.25, "min_hole_to_hole": 0.25,
                    "min_silk_clearance": 0.0, "min_text_height": 0.8, "min_text_thickness": 0.12})
ds["rule_severities"] = {k: ("warning" if v == "ignore" else v) for k, v in ds["rule_severities"].items()}  # nothing ignored
erc = d["erc"]["rule_severities"]
for k in list(erc):
    if erc[k] == "ignore":
        erc[k] = "warning"
ds["track_widths"] = [0.0, 0.2, 0.3, 0.5, 0.8]
ds["via_dimensions"] = [{"diameter": 0.0, "drill": 0.0}, {"diameter": 0.5, "drill": 0.3}]
base = [c for c in ref["net_settings"]["classes"] if c["name"] == "Default"][0]
default = dict(base, clearance=0.15, track_width=0.2, via_diameter=0.5, via_drill=0.3)
power = dict(base, name="Power", clearance=0.15, track_width=0.8, via_diameter=0.5, via_drill=0.3, priority=0,
             pcb_color="rgba(230, 90, 40, 0.800)")
d["net_settings"]["classes"] = [default, power]
d["net_settings"]["netclass_assignments"] = None
d["net_settings"]["netclass_patterns"] = [{"netclass": "Power", "pattern": p} for p in
    ["GND", "+5V", "+3V3", "VBUS", "+5V_SENS", "/Drivers/GND_DRV*", "5V_DRV*", "/*/GND_DRV*",
     "*DRV1_BAT", "*DRV2_BAT", "*DISP_BAT", "*DRV1_KEY", "*DRV2_KEY", "*DISP_KEY"]]
d["net_settings"]["net_colors"] = None
d["schematic"]["bom_export_filename"] = "${PROJECTNAME}.csv"
d["schematic"]["top_level_sheets"] = [{"filename": D.PROJECT + ".kicad_sch", "name": "Root", "uuid": G.ROOT_UUID}] if "top_level_sheets" in d["schematic"] else None
d["schematic"]["used_designators"] = ""
d["schematic"]["variants"] = [] if isinstance(d["schematic"].get("variants"), list) else d["schematic"].get("variants")
d["libraries"] = {"pinned_footprint_libs": [], "pinned_symbol_libs": []}
d["board"]["layer_presets"] = []
d["board"]["viewports"] = []
d["board"]["3dviewports"] = []
json.dump(d, open(os.path.join(sys.argv[1], D.PROJECT + ".kicad_pro"), "w", encoding="utf-8", newline="\n"), indent=2)
print(json.dumps(ref["schematic"].get("top_level_sheets"))[:300], ref["schematic"].get("variants"))
