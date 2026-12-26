from locust import HttpUser,task,between
from itertools import count
from pathlib import Path
import os
import time
users=count(1)
class Tester(HttpUser):
 wait_time=between(.4,.8)
 def on_start(self):
  self.user='load'+str(next(users)+3)
  self.client.post('/api/auth/login',json={'username':self.user,'password':os.environ['JIT_LOAD_PASSWORD']}).raise_for_status()
  self.model=self.client.post('/api/predict/import-model',files={'file':('fixed.pkl',Path(os.environ['JIT_LOAD_MODEL']).read_bytes())},data={'line':'expert'},name='model setup').json()['data']['model_ref']
 @task
 def load(self):
  src=self.client.post('/api/predict/import',files={'file':('expert.csv',(Path(__file__).resolve().parents[3] / 'acceptance_test/execution_records/regression/2026-12-26-616b497/expert-60.csv').read_bytes())},name='upload').json()['data']['file_id']
  j=self.client.post('/api/predict/run',json={'source':{'kind':'file','id':src},'model':{'kind':'uploaded','model_ref':self.model,'line':'expert'},'threshold':.5},name='predict submit').json()['data']['job_id']
  for _ in range(60):
   with self.client.get('/api/jobs/'+j,name='poll',catch_response=True) as res:
    status=res.json()['data']['status']
    if status=='success':break
    if status in ('failed','cancelled'):res.failure(status);return
   time.sleep(.1)
  else:raise RuntimeError('timeout')
  with self.client.get('/api/predict/results/'+j+'/rows',name='result',catch_response=True) as res:
   if res.json()['data']['total']!=60:res.failure('row count')
