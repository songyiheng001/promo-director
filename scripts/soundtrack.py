"""新短样与旧片换声共用的混音入口。"""
import json
from mixer import mixdown
from spot import plan

def mix(dest,recipe,edits,audio,quiet=False,*,marks=None,folder=None,prior=None):
    folder=folder or dest
    cues=plan(recipe,edits,folder,folder/'media',prior,marks)
    key=json.dumps([recipe['name'],[(s['file'],s['at'],s.get('start')) for s in edits],cues],ensure_ascii=False,sort_keys=True)
    mixdown(dest,cues,sum(s['frames'] for s in edits)/24,audio,key)

