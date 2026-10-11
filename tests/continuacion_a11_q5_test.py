"""Project entrypoint keeps references and closes the pilot's new source dependencies."""
import copy
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import gtwind

class ContinuationTests(unittest.TestCase):
    def active(self):
        active=gtwind.read(ROOT/'data/proyecto-activo.json')
        active['estudio_orientacion_trazas']={'configuracion':'data/orientacion-trazas-a11.json'}
        active['control_coordinado_candidato']={'configuracion':'data/control-coordinado-q5.json'}
        return active

    def test_pilot_package_includes_each_new_candidate_input(self):
        active=self.active();names=gtwind.candidate_inputs(active)
        for key in ('estudio_orientacion_trazas','control_coordinado_candidato'):
            name=active[key]['configuracion'];self.assertIn(name,names)
            for e in gtwind.read(ROOT/name)['fuentes']:self.assertIn(e['ruta'],names)

    def test_status_adds_independent_candidates_without_replacing_references(self):
        original_read=gtwind.read;active=self.active()
        def read(p):return active if Path(p)==ROOT/'data/proyecto-activo.json' else original_read(p)
        with patch.object(gtwind,'read',side_effect=read):result=gtwind.current_status()
        self.assertEqual(result['mecanica'],'C3-M12');self.assertEqual(result['electronica'],'C3-E1')
        self.assertFalse(result['control_coordinado_candidato']['wdi_habilitado'])
        self.assertTrue(result['estudio_orientacion_trazas']['cinco_boquillas_simultaneas'])

    def test_status_rejects_candidate_permissions_and_source_drift(self):
        original_read=gtwind.read;active=self.active()
        for name,key,value in [
            ('data/control-coordinado-q5.json','habilitar_banco_seco',True),
            ('data/control-coordinado-q5.json','niebla_habilitada',True),
            ('data/orientacion-trazas-a11.json','sustituye_montaje',True),
            ('data/orientacion-trazas-a11.json','fabricacion_liberada',True),
            ('data/orientacion-trazas-a11.json','mecanica_referencia','C3-M6')]:
            c=copy.deepcopy(original_read(ROOT/name));c[key]=value
            def read(p):
                if Path(p)==ROOT/'data/proyecto-activo.json':return active
                if Path(p)==ROOT/name:return c
                return original_read(p)
            with patch.object(gtwind,'read',side_effect=read),self.assertRaises(ValueError):gtwind.current_status()
        c=copy.deepcopy(original_read(ROOT/'data/control-coordinado-q5.json'));c['fuentes'][0]['sha256']='0'*64
        def read(p):
            if Path(p)==ROOT/'data/proyecto-activo.json':return active
            if Path(p)==ROOT/'data/control-coordinado-q5.json':return c
            return original_read(p)
        with patch.object(gtwind,'read',side_effect=read),self.assertRaises(ValueError):gtwind.current_status()

if __name__=='__main__':unittest.main()
