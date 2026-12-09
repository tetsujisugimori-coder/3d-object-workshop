from pathlib import PurePosixPath
# Canonical URL spelling only: no case-fold alias, archive browsing or raw test data.
PAGES={'/','/index.html','/portal.css','/README.md','/device-test.html','/device-test.js',
'/art/','/art/index.html','/art/viewer.mjs','/art/catalog.json','/art/sources.md',
'/ground/','/ground/index.html','/ground/view.js','/ground/placement-data.json',
'/gpu/','/gpu/index.html','/gpu/bench.js','/gpu/DEVICE-TEST.md',
'/phase3/','/phase3/index.html','/phase3/scene.js','/phase3/household-data.json',
'/phase3/placement-phase3.json','/phase3/heritage.html','/phase3/IPHONE-TEST.md',
'/phase3/flags/results-phase3.json','/phase3/flags/asset.glb'}
ASSETS={'/art/models/':{'.glb'},'/art/vendor/':{'.js','.mjs'},
'/art/images/':{'.png','.jpg'},'/phase3/assets/':{'.glb'},
'/phase3/vendor/':{'.js','.mjs'}}
def visible(path):
    if not path.startswith('/') or any(seg in ('.','..') or '\\' in seg for seg in path.strip('/').split('/')):
        return False
    if path in PAGES:return True
    return any(path.startswith(prefix) and PurePosixPath(path).suffix in exts for prefix,exts in ASSETS.items())
