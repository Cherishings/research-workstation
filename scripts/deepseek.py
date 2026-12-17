"""Isolated DeepSeek instance for T3 Code. Never copy API keys into T3 settings."""
import getpass,json,os,re,shutil,sys,tempfile,urllib.request,urllib.error
from pathlib import Path
os.umask(0o077)
base=Path(os.environ.get('XDG_DATA_HOME') or Path.home()/'.local/share')
home=base/'rw-deepseek'
key=Path.home()/'.config/rw-deepseek/api-key'
settings=base/'research-t3/state/userdata/settings.json'
ident='rw_deepseek'
models=Path(__file__).with_name('deepseek-models.json')

def write(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as f:
        f.write(data.encode())
    os.replace(f.name,path)

def check(token):
    if not re.fullmatch(r'sk-[\w-]{16,}',token,re.ASCII):
        sys.exit('需要 DeepSeek API Key。请运行 rw deepseek key')
    req=urllib.request.Request('https://api.deepseek.com/models',headers={'Authorization':'Bearer '+token})
    try:
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args):return None
        op=urllib.request.build_opener(NoRedirect())
        with op.open(req,timeout=15) as res:
            ids={m['id'] for m in json.load(res)['data']}
    except urllib.error.HTTPError as e:
        sys.exit('DeepSeek /models HTTP '+str(e.code))
    except (OSError,ValueError,KeyError):
        sys.exit('无法验证 DeepSeek 模型列表，请检查网络')
    available=ids & {'deepseek-flash','deepseek-v4-pro'}
    if not available: sys.exit('该账号未返回预期模型')
    print('DeepSeek API OK:',', '.join(sorted(available)))

def configure(remove=False,prepare=False):
    if not settings.exists():sys.exit('请先安装 T3 Code（rw install）')
    raw=settings.read_text()
    data=json.loads(raw)
    instances=data.setdefault('providerInstances',{})
    old=instances.get(ident)
    if old and old.get('config',{}).get('homePath')!=str(home):
        sys.exit('同名实例已存在，已取消')
    if remove:
        if not old:return
        del instances[ident]
    else:
        binary=shutil.which('codex')
        if not binary:sys.exit('未找到 Codex CLI')
        write(home/'models.json',models.read_text())
        write(home/'config.toml',f"""model = "deepseek-flash"
model_provider = "deepseek"
model_catalog_json = {json.dumps(str(home/'models.json'))}
approval_policy = "on-request"
sandbox_mode = "workspace-write"
[model_providers.deepseek]
name = "DeepSeek"
base_url = "https://api.deepseek.com/"
wire_api = "responses"
env_key = "DEEPSEEK_API_KEY"
""")
        launcher=home/'codex-deepseek'
        import shlex
        write(launcher,'#!/bin/bash\nset -eu\nunset OPENAI_API_KEY CODEX_API_KEY\nexport CODEX_HOME='+shlex.quote(str(home))+'\nDEEPSEEK_API_KEY="$(cat '+shlex.quote(str(key))+')"\nexport DEEPSEEK_API_KEY\nexec '+shlex.quote(binary)+' "$@"\n')
        launcher.chmod(0o700)
        entry=old or {'driver':'codex','displayName':'DeepSeek','config':{}}
        entry['config'].update(setupMode='existing',homePath=str(home),binaryPath=str(launcher))
        entry['enabled']=bool(old and old.get('enabled',True)) if prepare else True
        instances[ident]=entry
    if data!=json.loads(raw):
        if settings.read_text()!=raw:sys.exit('T3 设置已变化，请重试')
        import time
        write(home/('settings-%d.bak'%time.time_ns()),raw)
        write(settings,json.dumps(data,ensure_ascii=False,indent=2)+'\n')
    if prepare: return
    print('已移除 T3 DeepSeek 实例，保留凭据' if remove else 'T3 → 新建会话 → DeepSeek → Flash / V4 Pro')

if __name__=='__main__':
    action=sys.argv[1] if len(sys.argv)>1 else 'setup'
    if action=='prepare':configure(prepare=True)
    elif action=='remove':configure(True)
    elif action in ('setup','key','check'):
        if action=='key' or (action=='setup' and not key.is_file()):
            if not sys.stdin.isatty():sys.exit('请在本机终端运行 rw deepseek key')
            token=getpass.getpass('DeepSeek API Key（隐藏输入）: ').strip()
            check(token)
            write(key,token+'\n')
        elif key.is_file():check(key.read_text().strip())
        else:sys.exit('请先运行 rw deepseek key')
        if action!='check':configure()
    else:sys.exit('rw deepseek [setup|key|check|remove]')
