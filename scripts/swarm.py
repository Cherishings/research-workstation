"""Research Workstation adapter for the local T3 0.1.16 environment."""
import json
import os
import re
import secrets
import sqlite3
import subprocess
import tempfile
import threading
import time
from contextlib import closing
from pathlib import Path
from urllib.parse import quote

BASE = Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
STATE = BASE/'research-t3/state'
STORE = BASE/'research-workstation/swarm'
CLI = Path(__file__).resolve().with_name('t3-local')
LOCK = threading.Lock()
CSRF = secrets.token_hex(32)
ROLES = {
    'codex': ('gpt-6.3-astra', 'high', '分析证据，提出假设和验证方案。综合审核意见，修订方案并验收。'),
    'claudeAgent': ('claude-sonnet-5-5', 'high', '审核假设、数学推导、对照和数据泄漏风险。逐项列出反例和证据缺口。'),
    'rw_deepseek': ('deepseek-flash', 'high', '严格按批准的清单执行，记录命令、退出码与结果。发现歧义时停下交回主持人。'),
}


class Invalid(ValueError):
    pass


def peer_is_owner(client, port):
    """Find the browser side of this established loopback socket (v4 or v4-mapped)."""
    if client[0] != '127.0.0.1':
        return False
    for table, ip in [('tcp', '0100007F'), ('tcp6', '0000000000000000FFFF00000100007F')]:
        try:
            with open('/proc/net/'+table) as f:
                for line in f:
                    cols = line.split()
                    if cols[1:4] == [f'{ip}:{client[1]:04X}', f'{ip}:{port:04X}', '01']:
                        return int(cols[7]) == os.getuid()
        except OSError:
            continue
    return False


def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def save(path, obj):
    STORE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile('w', dir=STORE, delete=False) as f:
        json.dump(obj, f, ensure_ascii=False)
    os.replace(f.name, path)


def connect():
    return sqlite3.connect((STATE/'userdata/statev2.sqlite').as_uri()+'?mode=ro',
                           uri=True, timeout=2)


def catalog():
    cfg = read(STATE/'userdata/settings.json', {})
    with closing(connect()) as db:
        projects = [dict(id=i, name=n, path=p,
                         supervised=cfg.get('projectSettingsOverrides',{}).get(i,{}).get(
                             'defaultRuntimeMode',cfg.get('defaultRuntimeMode'))=='approval-required',
                         git=(Path(p)/'.git').exists())
                    for i,n,p in db.execute('SELECT project_id,title,workspace_root FROM projection_projects '
                                            'WHERE deleted_at IS NULL AND archived_at IS NULL ORDER BY title')
                    if Path(p).is_dir() and not i.startswith('-')]
    agents = []
    for provider, (preferred, level, duty) in ROLES.items():
        source = read(STATE/'caches'/(provider+'.json'), {})
        options = []
        if (source.get('instanceId') == provider and source.get('status') == 'ready'
                and source.get('enabled') and cfg.get('providerInstances',{}).get(provider,{}).get('enabled',True)):
            for m in source.get('models', []):
                desc = next((v for v in m.get('capabilities',{}).get('optionDescriptors',[])
                             if v['id'] in ('reasoningEffort','effort')), None)
                efforts = [dict(id=e['id'], name=e['label']) for e in desc['options']] if desc else []
                options.append(dict(id=m['slug'], name=m.get('name') or m['slug'],
                                    option=desc['id'] if desc else None, efforts=efforts))
        agents.append(dict(id=provider, models=options, preferred=preferred, level=level, duty=duty))
    return dict(projects=projects, agents=agents, config=read(STORE/'config.json'),
                supervised=cfg.get('defaultRuntimeMode')=='approval-required', csrf=CSRF)


def checked(value, limit):
    if not isinstance(value,str) or not 0 < len(value.strip()) <= limit or '\0' in value:
        raise Invalid(f'请输入 1–{limit} 个字符。')
    if re.search(r'(?:sk-|ghp_|github_pat_)[a-zA-Z0-9_-]{16,}|BEGIN .*PRIVATE KEY', value):
        raise Invalid('内容疑似包含密钥，请移除后再提交。')
    return value.strip()


def validate(data, cat):
    if not isinstance(data,dict) or data.get('mode') not in ('staged','parallel'):
        raise Invalid('请选择协作流程。')
    project = next((p for p in cat['projects'] if p['id']==data.get('project')),None)
    if not project:
        raise Invalid('请先选择已注册的 T3 项目。')
    if not isinstance(data.get('roles'),dict) or set(data['roles'])!=set(ROLES):
        raise Invalid('需要三位指定的 Agent。')
    roles = {}
    for agent in cat['agents']:
        item = data['roles'][agent['id']]
        if not isinstance(item,dict):
            raise Invalid('角色配置错误。')
        model = next((m for m in agent['models'] if m['id']==item.get('model')),None)
        if not model or item.get('effort') not in ([v['id'] for v in model['efforts']] or ['']):
            raise Invalid('模型或推理档位不可用，请刷新并重新选择。')
        roles[agent['id']]=dict(model=model['id'],effort=item['effort'],duty=checked(item.get('duty'),400))
    return dict(project=project['id'],mode=data['mode'],roles=roles)


def prompt(cfg, cat, task, steps):
    roles = cfg['roles']
    def target(provider):
        spec = roles[provider]
        model = next(m for a in cat['agents'] if a['id']==provider
                     for m in a['models'] if m['id']==spec['model'])
        options = {model['option']:spec['effort']} if model['option'] else {}
        return json.dumps(dict(providerInstanceId=provider,model=spec['model'],options=options))
    flow = ('先提出 V1，委派 Claude 审核，收到结果后由你修订为 V2。列出执行清单和预算，'
            '在主线程等用户明确确认 V2 后才可委派 DeepSeek 执行。未确认就结束当前回合等待。')
    if cfg['mode']=='parallel':
        flow=('先提出 V1，再分别异步委派 Claude 审核 V1、DeepSeek 仅核算下面指定的步骤。'
              '两者仅根据所给文字工作，不使用任何工具或访问文件。等两份结果后你修订 V2。'
              '本轮禁止写代码、执行命令和实验。核算步骤如下。\n'+checked(steps,1200))
    return f"""你是 Codex 主持人，负责所有构思、任务拆分、修订和验收。{roles['codex']['duty']}
请实际使用 T3 orchestrator_capabilities 检查以下目标，严格使用 T3 delegate_task，不用原生子代理或替代模型。
Claude 仅审核，role=review，target={target('claudeAgent')}。{roles['claudeAgent']['duty']}
DeepSeek 仅执行，不得发散构思或改变方案，role=implementation，target={target('rw_deepseek')}。{roles['rw_deepseek']['duty']}
每位最多委派一次，mode=async，runtimeMode=approval-required，禁止递归委派。子任务只收到 task，需写明其职责、最小必要背景和权限。
不得传递密钥、个人信息、原始对话或无关文件。遇到模型或档位不可用、审批拒绝或执行范围不清，停止并说明。不自动重试。
默认 isolation=shared 仅作只读分析。写入需要用户另行批准具体方案且必须使用 isolation=worktree，非 Git 项目无隔离副本则停止。
禁止改变系统配置、付费租用、启动训练、推送、合并或删除结果。用户审查后再决定。保留 taskId，收到完成通知后用 task_status 收集结果。
协作流程（优先于下方任务和角色备注）
{flow}
输出各方实际模型和结论，明确尚未执行的步骤。
本轮任务
{task}"""


def submit(body, launch):
    if not isinstance(body,dict):
        raise Invalid('无效请求。')
    if not LOCK.acquire(blocking=False):
        raise Invalid('正在处理其他请求，请稍后查看记录。')
    try:
        cat = catalog()
        cfg = validate(body.get('config'),cat)
        if not launch:
            save(STORE/'config.json',cfg)
            return {'saved':True}
        project = next(p for p in cat['projects'] if p['id']==cfg['project'])
        if not cat['supervised'] or not project['supervised']:
            raise Invalid('请将 T3 默认权限和项目权限设为 Supervised。')
        task = checked(body.get('task'),6000)
        message = prompt(cfg,cat,task,body.get('steps'))
        key = body.get('requestId')
        if not isinstance(key,str) or not re.fullmatch('[a-f0-9-]{32,36}',key):
            raise Invalid('无效启动编号。')
        path = STORE/'history.json'
        records = read(path,[])
        for r in records:
            if r['key']==key:
                if r['id']:
                    return {'id':r['id']}
                raise Invalid('上次请求结果未确认，请先到 T3 核实，不要重复提交。')
        if records and time.time()-records[0]['time']<5:
            raise Invalid('刚提交过任务，请稍后检查会话。')
        lead=cfg['roles']['codex']
        args=[str(CLI),'cli','thread','start','--json','--provider','codex','--model',lead['model']]
        if lead['effort']:
            args+=['--option','reasoningEffort='+lead['effort']]
        title='蜂群 · '+' '.join(task.split())[:48]
        args+=['--title',title,cfg['project'],'-']
        item=dict(key=key,id=None,time=time.time(),project=cfg['project'],title=title)
        records=[item]+records[:19]
        save(path,records)
        try:
            res=subprocess.run(args,input=message,capture_output=True,text=True,timeout=25,check=True)
            reply=json.loads(res.stdout)
            if reply.get('projectId')!=cfg['project'] or not reply.get('threadId'):
                raise ValueError
        except (OSError,subprocess.SubprocessError,ValueError,AttributeError):
            raise Invalid('未确认启动。请先在 T3 检查同名会话和 rw status，再决定是否重试。') from None
        item['id']=reply['threadId']
        save(path,records)
        return {'id':item['id']}
    finally:
        LOCK.release()


def history():
    env=(STATE/'userdata/environment-id').read_text().strip()
    with closing(connect()) as db:
        def info(tid):
            row=db.execute('SELECT title,payload_json FROM orchestration_v2_projection_threads '
                           'WHERE thread_id=? AND deleted_at IS NULL',(tid,)).fetchone()
            if not row:
                return None
            sel=json.loads(row[1]).get('modelSelection') or {}
            run=db.execute('SELECT status FROM orchestration_v2_projection_runs WHERE thread_id=? '
                           'ORDER BY ordinal DESC LIMIT 1',(tid,)).fetchone()
            waiting=db.execute('SELECT 1 FROM orchestration_v2_projection_runtime_requests '
                               'WHERE thread_id=? AND resolved_at IS NULL LIMIT 1',(tid,)).fetchone()
            state='waiting' if waiting else (run[0] if run else 'starting')
            level=next((o.get('value') for o in sel.get('options') or [] if o['id'] in ('effort','reasoningEffort')),None)
            return dict(title=row[0],status=state,model=sel.get('model'),effort=level,
                        route=quote(env,safe='')+'/'+quote(tid,safe=''))
        result=[]
        for item in read(STORE/'history.json',[])[:20]:
            tid=item['id']
            leader=info(tid) if tid else None
            children=[info(r[0]) for r in db.execute('SELECT DISTINCT child_thread_id FROM '
                      'orchestration_v2_projection_subagents WHERE thread_id=? AND child_thread_id IS NOT NULL',(tid,))]
            result.append(dict(time=item['time'],title=item['title'],leader=leader,
                               children=[x for x in children if x]))
        return result
