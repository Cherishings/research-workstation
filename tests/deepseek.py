"""Offline regression tests. No real credentials or external network."""
import json,os,subprocess,tempfile,runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as tmp:
    os.environ.update(HOME=tmp,XDG_DATA_HOME=tmp)
    d=runpy.run_path(str(root/'scripts/deepseek.py'))
    settings=d['settings']
    settings.parent.mkdir(parents=True)
    original={'defaultRuntimeMode':'approval-required','providerInstances':{'other':{'driver':'codex'}}}
    settings.write_text(json.dumps(original))
    d['configure'](prepare=True)
    assert not json.loads(settings.read_text())['providerInstances']['rw_deepseek']['enabled']
    d['configure']()
    result=json.loads(settings.read_text())
    assert result['providerInstances']['other']==original['providerInstances']['other']
    assert result['providerInstances']['rw_deepseek']['enabled']
    assert not d['key'].exists()
    assert d['home'].stat().st_mode & 0o077==0
    assert subprocess.run([d['home']/'codex-deepseek','--version'],capture_output=True).returncode!=0
    d['configure'](remove=True)
    assert json.loads(settings.read_text())==original
    subprocess.run([root/'rw','dsh','install'],stdin=subprocess.DEVNULL,check=True)
    assert not (Path(tmp)/'.local/share/dsh-standalone').exists()
print('PASS: independent T3 instance, fail closed, removal, noninteractive skip')
