import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from serve_data import page_records

class ApiTests(unittest.TestCase):
 def test_exact_identity(self):
  rows=[{'id':'A'},{'id':'AA'}]
  self.assertEqual(page_records(rows,'chosen','elements',0,10,{'id':'A'})['records'],[rows[0]])
 def test_explicit_subject(self):
  rows=[{'source_id':'A','target_id':'B'},{'source_id':'AA','target_id':'C'}]
  self.assertEqual(page_records(rows,'chosen','relations',0,10,{'subject':'A'})['records'],[rows[0]])
 def test_search_kind_and_pagination(self):
  rows=[{'id':str(i),'kind':'task','name':'Besluit'} for i in range(10)]
  result=page_records(rows,'chosen','elements',3,2,{'q':'besluit','kind':'task'})
  self.assertEqual(result['stand_id'],'chosen')
  self.assertEqual(result['total'],10)
  self.assertEqual([r['id'] for r in result['records']],['3','4'])
class DomainSelectionTests(unittest.TestCase):
 def test_no_activity_reclassification(self):
  rows=[{'kind':'process','basis':'ontwerpkeuze'},{'kind':'activity','basis':'expliciet'},{'kind':'capability','basis':'impliciet'}]
  self.assertEqual(page_records(rows,'chosen','elements',0,10,{'kinds':'process,capability'})['records'],[rows[0],rows[2]])
 def test_summary_retains_basis(self):
  rows=[{'kind':'process','basis':'ontwerpkeuze'},{'kind':'activity','basis':'expliciet'}]
  result=page_records(rows,'chosen','elements',0,1,{'_summary':True,'basis':'expliciet'})
  self.assertEqual(result['total'],1)
  self.assertEqual(result['kinds'],{'activity':1})
  self.assertEqual(result['bases'],{'expliciet':1})

if __name__=='__main__':unittest.main()
