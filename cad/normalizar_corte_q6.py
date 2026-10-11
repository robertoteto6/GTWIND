"""Run with KiCad's Python: canonical local footprints, port values and explicit NC nets for Q6."""
import json
from pathlib import Path
import pcbnew
import wx
app=wx.App(False)
ROOT=Path(__file__).resolve().parents[1];EDA=ROOT/'electronica/c3-q6'
b=pcbnew.LoadBoard(str(EDA/'gtwind-c3-q6.kicad_pcb'))
ids={p['ref']:name for name,p in json.loads((EDA/'colocacion.json').read_text())['puertos'].items()}
for f in b.GetFootprints():
 if f.GetReference() in ids:f.SetValue(ids[f.GetReference()])
 for p in f.Pads():
  if p.GetPinType()=='no_connect':
   name='unconnected-('+f.GetReference()+'-Pad'+p.GetNumber()+')'
   net=pcbnew.NETINFO_ITEM(b,name);b.Add(net);p.SetNet(net)
seen=set()
for f in b.GetFootprints():
 name=str(f.GetFPID().GetLibItemName())
 if name in seen:continue
 seen.add(name);local=pcbnew.Cast_to_FOOTPRINT(f.Duplicate(False));local.SetPosition(pcbnew.VECTOR2I(0,0));local.SetReference('REF**');local.SetValue(name)
 for p in local.Pads():p.SetNetCode(0)
 pcbnew.FootprintSave(str(EDA/'GTWIND_C3.pretty'),local)
pcbnew.SaveBoard(str(EDA/'gtwind-c3-q6.kicad_pcb'),b)
print('Canonical four-layer board and',len(seen),'local footprints saved')
