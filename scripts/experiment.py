"""Small CPU-only optimizer benchmark and MLflow adapter."""
import argparse, json, math, os, random, subprocess, time, sys, signal
from pathlib import Path
os.environ.update(MLFLOW_DISABLE_AGENT_HINT="1",MLFLOW_ENABLE_TELEMETRY="false",DO_NOT_TRACK="1")
from mlflow import MlflowClient
from tensorboard.summary.writer.event_file_writer import EventFileWriter
from tensorboard.compat.proto.event_pb2 import Event
from tensorboard.compat.proto.summary_pb2 import Summary
ROOT=Path(os.environ.get('XDG_DATA_HOME',Path.home()/'.local/share'))/'research-workstation'
RUNS=ROOT/'runs'
RUNS.mkdir(parents=True,exist_ok=True)
client=MlflowClient(tracking_uri='sqlite:///'+str(ROOT/'tracking.db'))
def runs():
    e=client.get_experiment_by_name('research')
    if not e:return []
    return [dict(id=r.info.run_id,name=r.info.run_name,status=r.data.tags.get('state',r.info.status),
        parent=r.data.tags.get('parent',''),config=r.data.params,metrics=r.data.metrics,
        tags={k:v for k,v in r.data.tags.items() if not k.startswith('mlflow.')},
        started=r.info.start_time,ended=r.info.end_time) for r in client.search_runs([e.experiment_id],max_results=1000)]
def git(*args):
    p=subprocess.run(['git',*args],capture_output=True,text=True)
    return p.stdout.strip() if p.returncode==0 else 'unversioned'
def single(a):
    e=client.get_experiment_by_name('research')
    eid=e.experiment_id if e else client.create_experiment('research',(ROOT/'artifacts').as_uri())
    params={'seed':str(a.seed),'lr':str(a.lr),'steps':str(a.steps),'model':'scalar quadratic','dataset':'analytic','gpu':'none','resource':'CPU'}
    x=random.Random(a.seed).uniform(2,4)
    if a.parent:
        parent=client.get_run(a.parent)
        if parent.info.experiment_id!=eid: raise ValueError('unknown parent')
        params.update(parent.data.params)
        if a.lr is not None:params['lr']=str(a.lr)
        x=random.Random(int(params['seed'])).uniform(2,4)
        if a.resume:x=json.loads((RUNS/a.parent/'checkpoint.json').read_text())['x']
    if params['lr']=='None':params['lr']='0.05'
    lr=float(params['lr'])
    if not 0<lr<1 or not 1<=int(params['steps'])<=1000: raise ValueError('invalid lr or steps')
    tags={'parent':a.parent or '', 'state':'Pending','objective':'Minimize (x - 1)^2','commit':git('rev-parse','HEAD'),
          'branch':git('branch','--show-current'),'worktree':git('rev-parse','--show-toplevel'),'resume':str(a.resume)}
    if a.parent:tags['mlflow.parentRunId']=a.parent
    run=client.create_run(eid,tags=tags,run_name=a.name)
    uid=run.info.run_id;folder=RUNS/uid;folder.mkdir()
    print(uid,flush=True)
    def interrupt(*_):raise KeyboardInterrupt
    signal.signal(signal.SIGTERM,interrupt)
    status='Failed';writer=None
    try:
        client.set_tag(uid,'pid',str(os.getpid()))
        client.set_tag(uid,'state','Running')
        for k,v in params.items():client.log_param(uid,k,v)
        (folder/'config.json').write_text(json.dumps(params,indent=2))
        writer=EventFileWriter(str(folder));start=time.monotonic()
        with (folder/'stdout.log').open('w') as out:
            for step in range(int(params['steps'])):
                if time.monotonic()-start>a.timeout:status='Auto-stopped';break
                x-=2*lr*(x-1);loss=(x-1)**2
                client.log_metric(uid,'loss',loss,step=step)
                writer.add_event(Event(wall_time=time.time(),step=step,summary=Summary(value=[Summary.Value(tag='loss',simple_value=loss)])))
                print(step,loss,file=out,flush=True)
                (folder/'checkpoint.json').write_text(json.dumps({'x':x,'step':step}))
            else:status='Done'
    except KeyboardInterrupt:status='Stopped'
    except Exception as exc:
        (folder/'stderr.log').write_text(str(exc));raise
    finally:
        if writer: writer.close()
        (folder/'stderr.log').touch()
        client.set_tag(uid,'state',status)
        client.set_terminated(uid,'FINISHED' if status=='Done' else 'FAILED' if status=='Failed' else 'KILLED')
    return uid,status
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--name',default='Quadratic descent');p.add_argument('--lr',type=float)
    p.add_argument('--seed',type=int,default=42);p.add_argument('--steps',type=int,default=40)
    p.add_argument('--parent');p.add_argument('--resume',action='store_true')
    p.add_argument('--timeout',type=float,default=30);p.add_argument('--rounds',type=int,choices=range(1,5),default=1)
    a=p.parse_args()
    if a.resume and (not a.parent or a.rounds!=1):p.error('resume needs a parent and one round')
    if not 0<a.timeout<=120:p.error('timeout must be in (0,120]')
    for i in range(a.rounds):
        uid,status=single(a)
        if status!='Done':break
        last=client.get_run(uid);rate=float(last.data.params['lr'])
        a.lr=round(min(rate*1.5,.45),12)
        client.set_tag(uid,'analysis',f"Final loss {last.data.metrics['loss']:.5g}. Test lr={a.lr:.5g} with fixed seed and steps.")
        if a.lr<=rate:break
        a.parent=uid
