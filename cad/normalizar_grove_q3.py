"""Run with KiCad's Python: canonical local footprints and explicit NC nets."""
from pathlib import Path
import pcbnew
import wx
app=wx.App(False)
ROOT=Path(__file__).resolve().parents[1];EDA=ROOT/'electronica/c3-q3'
b=pcbnew.LoadBoard(str(EDA/'gtwind-c3-q3.kicad_pcb'))
ids={'J1':'JMCU','J2':'JFAN','J3':'JMIST','J4':'JPOWER','J5':'JLEDPCB','J6':'JGROVESUP'}
for f in b.GetFootprints():
 if f.GetReference() in ids:f.SetValue(ids[f.GetReference()])
 for p in f.Pads():
  if p.GetPinType()=='no_connect':
   name='unconnected-('+f.GetReference()+'-Pad'+p.GetNumber()+')'
   net=pcbnew.NETINFO_ITEM(b,name);b.Add(net);p.SetNet(net)
# Replace two nearly coincident same-net vias with one connecting bridge.
vs=[t for t in b.GetTracks() if isinstance(t,pcbnew.PCB_VIA)]
for i,a in enumerate(vs):
 for z in vs[i+1:]:
  if a.GetNetCode()==z.GetNetCode() and (a.GetPosition()-z.GetPosition()).EuclideanNorm()<pcbnew.FromMM(.55):
   # Bridge both layer endpoints; leaving the former via endpoints linked
   # keeps every incoming branch connected without overlapping drilled holes.
   for layer in (pcbnew.F_Cu,pcbnew.B_Cu):
    t=pcbnew.PCB_TRACK(b);t.SetStart(a.GetPosition());t.SetEnd(z.GetPosition());t.SetWidth(pcbnew.FromMM(.18));t.SetLayer(layer);t.SetNetCode(a.GetNetCode());b.Add(t)
   b.Remove(z)
seen=set()
for f in b.GetFootprints():
 name=str(f.GetFPID().GetLibItemName())
 if name in seen:continue
 seen.add(name);local=pcbnew.Cast_to_FOOTPRINT(f.Duplicate(False));local.SetPosition(pcbnew.VECTOR2I(0,0));local.SetReference('REF**');local.SetValue(name)
 for p in local.Pads():p.SetNetCode(0)
 pcbnew.FootprintSave(str(EDA/'GTWIND_C3.pretty'),local)
pcbnew.SaveBoard(str(EDA/'gtwind-c3-q3.kicad_pcb'),b)
print('Canonical board and',len(seen),'local footprints saved')
